#!/usr/bin/env python3
# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################


import glob
import json
import os
import platform
import re
import sys
import tempfile
from shutil import copytree, rmtree, which

import distro
from setuptools import Command, setup
from setuptools.command.build import build

# setuptools exec()s this file without the project root on sys.path, so the
# imports below only resolve when it is added explicitly.
sys.path.insert(0, os.path.realpath(os.path.dirname(__file__)))

import horizons
from horizons.constants import VERSION
from horizons.ext import polib

# Ensure we are in the correct directory
os.chdir(os.path.realpath(os.path.dirname(__file__)))

if distro.id() in ('debian', 'linuxmint', 'ubuntu'):
	executable_path = 'games'
else:
	executable_path = 'bin'


# this trick is for setting RELEASE_VERSION if the code is cloned from git repository
if os.path.exists('.git'):
	with open('content/packages/gitversion.txt', 'w') as f:
		f.write(VERSION.RELEASE_VERSION)

data = [
  (executable_path, ('unknown-horizons', )),
  ('share/pixmaps', ('content/packages/unknown-horizons.xpm', )),
  ('share/unknown-horizons', ('content/settings-template.xml', )),
  ('share/man/man6', ('content/packages/unknown-horizons.6', )),
]

for root, dirs, files in [x for x in os.walk('content') if len(x[2])]:
	data.append(('share/unknown-horizons/{!s}'.format(root),
		['{!s}/{!s}'.format(root, f) for f in files]))

packages = []
for root, dirs, files in os.walk('horizons'):
	packages.append(root)

# Add enet files for build platform
systemtype = platform.system().lower()
arch = platform.machine()
enetdir = "horizons/network/{!s}-x{!s}".format(systemtype, arch[-2:])
package_data = {enetdir: ['*.so']}


class _build_i18n(Command):
	"""
	Derived from https://launchpad.net/python-distutils-extra
	to avoid an additional dependency
	"""
	description = "integrate the gettext framework"
	user_options = [
		('desktop-files=', None, '.desktop.in files that should be merged'),
		('text-domains=', None, 'list of pairs of gettext domains & directory that holds the i18n files'),
		('bug-contact=', None, 'contact address for msgid bugs')
	]

	def initialize_options(self):
		self.desktop_files = []
		self.text_domains = []
		self.bug_contact = None

	def finalize_options(self):
		if not self.text_domains:
			self.text_domains = [(self.distribution.metadata.name, "po")]

	def generate_mo_files(self, domain, po_dir):
		if not os.path.isdir(po_dir):
			return []
		po_files = sorted(glob.glob("{}/*.po".format(po_dir)))
		if po_files and not which('msgfmt'):
			raise RuntimeError(
				"Can't generate language files, needs msgfmt. "
				"Only native language (English) will be available. "
				"Try installing the package 'gettext' or 'msgfmt'.")

		# If there is a po/LINGUAS file, or the LINGUAS environment variable
		# is set, only compile the languages listed there
		selected_languages = None
		linguas_file = os.path.join(po_dir, "LINGUAS")
		if os.path.isfile(linguas_file):
			with open(linguas_file) as f:
				selected_languages = f.read().split()
		if "LINGUAS" in os.environ:
			selected_languages = os.environ["LINGUAS"].split()

		translation_stats = {}
		mo_files = []
		for po_file in po_files:
			lang = os.path.basename(po_file[:-3])
			if selected_languages and lang not in selected_languages:
				continue
			mo_dir = os.path.join("content", "lang", lang, "LC_MESSAGES")
			mo_file = os.path.join(mo_dir, "{}.mo".format(domain))
			if not os.path.exists(mo_dir):
				os.makedirs(mo_dir)
			cmd = ["msgfmt", po_file, "-o", mo_file]
			po_mtime = os.path.getmtime(po_file)
			mo_mtime = os.path.exists(mo_file) and \
				os.path.getmtime(mo_file) or 0
			if po_mtime > mo_mtime:
				self.spawn(cmd)

			percent_translated = polib.pofile(po_file).percent_translated()
			translation_stats[lang] = percent_translated

			targetpath = os.path.join("share/locale", lang, "LC_MESSAGES")
			mo_files.append((targetpath, [mo_file]))

		# Write translation stats to file and have it included in package
		stats_filename = os.path.join('content', 'lang', 'stats.json')
		with open(stats_filename, 'w') as f:
			json.dump(translation_stats, f)

		self.distribution.data_files.append(
			(os.path.join('share', 'unknown-horizons', 'content', 'lang'), [stats_filename]))

		return mo_files

	def merge_desktop_file(self, template, po_dir, output):
		"""
		Merge translations into a desktop entry file using msgfmt --desktop.

		msgfmt reads the languages to merge from a LINGUAS file next to the
		.po files, so a temporary directory with symlinks to the catalogs is
		used instead of writing into the source tree.
		"""
		po_files = sorted(glob.glob(os.path.join(po_dir, "*.po")))
		if not po_files:
			self.warn("Can't generate desktop file, no .po files found in {}.".format(po_dir))
			return
		with tempfile.TemporaryDirectory() as tmp_po_dir:
			languages = []
			for po_file in po_files:
				language = os.path.splitext(os.path.basename(po_file))[0]
				os.symlink(os.path.abspath(po_file), os.path.join(tmp_po_dir, language + ".po"))
				languages.append(language)
			with open(os.path.join(tmp_po_dir, "LINGUAS"), "w") as linguas:
				linguas.write("\n".join(languages) + "\n")
			self.spawn([
				"msgfmt", "--desktop",
				"--template={}".format(template),
				"-d", tmp_po_dir,
				"-o", output])

	def generate_atlases(self, size):
		import subprocess
		horizons_path = os.path.dirname(horizons.__file__)
		args = [sys.executable, os.path.join(horizons_path, 'engine', 'generate_atlases.py'), str(size)]
		subprocess.check_call(args)

	def run(self):
		"""
		Update the language files, generate mo files and add them
		to the to be installed files

		NOTE: This code is partly broken and hack-fixed to the state where it appears to work.
		It should be removed, since nobody understands the code well enough to be able to maintain it.

		"""
		text_domains = {}
		try:
			text_domains = eval(self.text_domains)
		except:
			pass

		if self.bug_contact is not None:
			os.environ["XGETTEXT_ARGS"] = "--msgid-bugs-address={}".format(self.bug_contact)
		data_files = self.distribution.data_files
		if data_files is None:
			# in case not data_files are defined in setup.py
			self.distribution.data_files = data_files = []

		mo_files_generated = False
		for (domain, po_dir) in text_domains:
			try:
				mo_files = self.generate_mo_files(domain, po_dir)
				if mo_files:
					mo_files_generated = True
				data_files.extend(mo_files)
			except RuntimeError as e:
				print(str(e))
				return

		# merge .in with translation
		try:
			file_set = eval(self.desktop_files)
		except Exception:
			file_set = []
		for (target, po_dir, files) in file_set:
			build_target = os.path.join("build", target)
			if not os.path.exists(build_target):
				os.makedirs(build_target)
			files_merged = []
			for file in files:
				if file.endswith(".in"):
					file_merged = os.path.basename(file[:-3])
				else:
					file_merged = os.path.basename(file)
				file_merged = os.path.join(build_target, file_merged)
				mtime_merged = os.path.exists(file_merged) and \
					os.path.getmtime(file_merged) or 0
				mtime_file = os.path.getmtime(file)
				if mo_files_generated or mtime_merged < mtime_file:
					# Only build if output is older than input (.po,.in)
					self.merge_desktop_file(file, po_dir, file_merged)
				files_merged.append(file_merged)
			data_files.append((target, files_merged))

		# Since specifying a .mofile dir is not supported, we manually move build/mo/
		# to a place more appropriate in our opinion, currently content/lang/
		if os.path.exists(os.path.join("build", "mo")):
			# it appears build/mo should always magically appear,
			# but does not on some gentoo machines.
			# there, everything is placed in content/lang, so it's fine
			# on other machines, we have to move stuff around like that:
			if os.path.exists(os.path.join("content", "lang")):
				rmtree(os.path.join("content", "lang"))
			copytree(os.path.join("build", "mo"), os.path.join("content", "lang"))

		self.generate_atlases(2048)

		# data_files was collected by walking content/ when this file was
		# imported, which happened before the atlases existed. Register them
		# explicitly, or they are generated and then never installed.
		# The generated files are the ones .gitignore lists.
		share = os.path.join('share', 'unknown-horizons', 'content')
		self.distribution.data_files.append(
			(share, [os.path.join('content', name) for name in
			         ('atlas.sql', 'actionsets.json', 'tilesets.json')]))
		self.distribution.data_files.append(
			(os.path.join(share, 'gfx', 'atlas'),
			 sorted(glob.glob(os.path.join('content', 'gfx', 'atlas', '*.png')))))


build.sub_commands.append(('build_i18n', None))

cmdclass = {
	'build_i18n': _build_i18n,
}


def _get_pep440_compliant_version(git_describe_output):
	pattern = r'(20[\d]{2}\.[\d]+)(?:-([\d]+)-g[0-f]+)?'
	if '-g' in git_describe_output:
		version = re.sub(pattern, r'\1.dev\2', git_describe_output)  # git revision count since tag
	else:
		version = re.sub(pattern, r'\1', git_describe_output)  # just the tag itself, no suffix
	if not re.match(r'20[\d]{2}\.\d+', version):
		local = re.sub(r'[^0-9a-zA-Z]+', '.', git_describe_output).strip('.') or 'unknown'
		version = '0.0.0+g' + local
	return version


setup(
	# Core metadata (name, description, authors, url, requires-python, ...)
	# now lives in pyproject.toml [project]. setup.py keeps only the dynamic
	# version (git-describe, PEP 440) and the packaging extras that are not
	# [project] fields: packages, package_data, data_files and cmdclass.
	version=_get_pep440_compliant_version(VERSION.RELEASE_VERSION),
	packages=packages,
	package_data=package_data,
	data_files=data,
	cmdclass=cmdclass)

# after installation remove gitversion.txt
if os.path.exists('.git'):
	os.unlink('content/packages/gitversion.txt')
