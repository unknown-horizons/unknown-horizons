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

# =============================================================================
# Tool: check_glossary.py
#
# Audits and maintains the glossary in po/terminology/. It compares every
# language file with the terminology template, verifies that each term still
# occurs in a translation template, and can prune unused terms and refresh the
# template. --check is the CI gate; --prune is the maintenance mode.
#
# Steps:
#   1. Locate the glossary template and language files.
#   2. Read the terms of each glossary file.
#   3. Collect the msgids of every translation template.
#   4. Report terms that no template uses.
#   5. Validate template/language consistency and headers.
#   6. Prune unused terms and refresh the template.
# =============================================================================

import argparse
import glob
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import polib

TERMINOLOGY_TEMPLATE = 'terminology.pot'
TRANSLATION_TEMPLATES = (
	'uh/unknown-horizons.pot',
	'uh-server/unknown-horizons-server.pot',
	'voices/unknown-horizons-voices.pot',
	'scenarios/templates/*.pot',
)
GENERATOR = 'Unknown Horizons glossary tooling'


# [1] Locate the glossary template and language files.
def terminology_dir(po_root):
	return Path(po_root) / 'terminology'


def terminology_template(po_root):
	return terminology_dir(po_root) / TERMINOLOGY_TEMPLATE


def terminology_files(po_root):
	return sorted(terminology_dir(po_root).glob('*.po'))


def translation_templates(po_root):
	"""All translation templates (.pot) used to decide whether a term is used."""
	files = []
	for pattern in TRANSLATION_TEMPLATES:
		files.extend(sorted(glob.glob(str(Path(po_root) / pattern))))
	return files


def display_path(path, po_root):
	"""Path relative to the directory that contains the PO root, for messages."""
	path = Path(path)
	try:
		return path.relative_to(Path(po_root).parent).as_posix()
	except ValueError:
		return path.as_posix()


# [2] Read the terms of each glossary file.
def read_terms(path):
	"""Return ``{msgid: msgstr}`` for the live entries of a PO/POT file."""
	return {
		entry.msgid: entry.msgstr
		for entry in polib.pofile(str(path))
		if entry.msgid and not entry.obsolete
	}


# [3] Collect the msgids of every translation template.
def template_texts(po_root):
	"""Return ``{path: text}`` with all msgids of every translation template."""
	return {
		path: '\n'.join(read_terms(path))
		for path in translation_templates(po_root)
	}


def term_matches(term, text):
	"""Match like Weblate's glossary hints: case-insensitive, at a word start."""
	return re.search(r'(?<!\w)' + re.escape(term), text, re.IGNORECASE) is not None


# [4] Report terms that no template uses.
def unused_terms(terms, texts):
	return sorted(
		term for term in terms
		if not any(term_matches(term, text) for text in texts.values())
	)


# [5] Validate template/language consistency and headers.
def check(po_root):
	"""Return a list of problems with the glossary, empty if everything is fine."""
	template = terminology_template(po_root)
	if not template.is_file():
		return [f'missing glossary template: {display_path(template, po_root)}']

	terms = read_terms(template)
	errors = []
	if not terms:
		errors.append(f'{display_path(template, po_root)}: no glossary terms')

	texts = template_texts(po_root)
	if not texts:
		errors.append('no translation templates found')
	for term in unused_terms(terms, texts):
		errors.append(f"unused glossary term: '{term}'")

	for path in terminology_files(po_root):
		name = display_path(path, po_root)
		try:
			po = polib.pofile(str(path))
		except Exception as error:  # polib raises several different types
			errors.append(f'{name}: cannot parse: {error}')
			continue
		if not po.metadata.get('Language'):
			errors.append(f'{name}: missing Language header')
		file_terms = {entry.msgid for entry in po if entry.msgid and not entry.obsolete}
		for term in sorted(set(terms) - file_terms):
			errors.append(f"{name}: missing term '{term}'")
		for term in sorted(file_terms - set(terms)):
			errors.append(f"{name}: term not in template '{term}'")
	return errors


def clean_metadata(po):
	"""Drop Pootle-era metadata from a glossary PO file."""
	po.metadata.pop('X-POOTLE-MTIME', None)
	if 'Pootle' in po.metadata.get('X-Generator', ''):
		po.metadata.pop('X-Generator', None)
	if 'Pootle' in po.metadata.get('Last-Translator', ''):
		po.metadata['Last-Translator'] = ''
	if po.metadata.get('Project-Id-Version') == 'PACKAGE VERSION':
		po.metadata['Project-Id-Version'] = 'Unknown Horizons'


def write_template(path, terms, creation_date=None):
	"""Rewrite the terminology template with a clean header and sorted terms."""
	if creation_date is None:
		creation_date = datetime.now(UTC).strftime('%Y-%m-%d %H:%M+0000')
	po = polib.POFile()
	po.metadata = {
		'Project-Id-Version': 'Unknown Horizons',
		'Report-Msgid-Bugs-To': 'team@unknown-horizons.org',
		'POT-Creation-Date': creation_date,
		'PO-Revision-Date': 'YEAR-MO-DA HO:MI+ZONE',
		'Last-Translator': 'FULL NAME <EMAIL@ADDRESS>',
		'Language-Team': 'LANGUAGE <LL@li.org>',
		'MIME-Version': '1.0',
		'Content-Type': 'text/plain; charset=UTF-8',
		'Content-Transfer-Encoding': '8bit',
		'X-Generator': GENERATOR,
	}
	for term in sorted(terms):
		po.append(polib.POEntry(msgid=term, msgstr=''))
	po.save(str(path))


# [6] Prune unused terms and refresh the template.
def prune(po_root):
	"""Drop unused terms from the template and every language file."""
	template = terminology_template(po_root)
	terms = read_terms(template)
	unused = set(unused_terms(terms, template_texts(po_root)))
	kept = {term: value for term, value in terms.items() if term not in unused}

	for path in terminology_files(po_root):
		po = polib.pofile(str(path))
		for entry in list(po):
			if entry.msgid in unused:
				po.remove(entry)
		clean_metadata(po)
		po.save(str(path))

	write_template(template, kept)
	return sorted(unused)


def report(po_root):
	template = terminology_template(po_root)
	if not template.is_file():
		print(f'missing glossary template: {display_path(template, po_root)}')
		return

	terms = read_terms(template)
	texts = template_texts(po_root)
	unused = unused_terms(terms, texts)
	print(f'glossary terms: {len(terms)}')
	print(f'translation templates: {len(texts)}')
	print(f'used terms: {len(terms) - len(unused)}')
	print(f'unused terms: {len(unused)}')
	for term in unused:
		print(f"  unused: '{term}'")

	files = terminology_files(po_root)
	if files:
		counts = [len(read_terms(path)) for path in files]
		print(f'terminology files: {len(files)} (terms per file: {min(counts)}..{max(counts)})')


def main(argv=None):
	parser = argparse.ArgumentParser(description='Audit and maintain the po/terminology glossary.')
	parser.add_argument('--po-root', default='po', help='translation directory (default: po)')
	group = parser.add_mutually_exclusive_group()
	group.add_argument('--check', action='store_true',
	                   help='exit non-zero if the glossary is inconsistent')
	group.add_argument('--prune', action='store_true',
	                   help='drop unused terms, refresh the template and clean Pootle metadata')
	args = parser.parse_args(argv)

	if args.prune:
		removed = prune(args.po_root)
		print(f'removed {len(removed)} unused term(s) and refreshed the template')
		for term in removed:
			print(f"  removed: '{term}'")
		return 0

	if args.check:
		errors = check(args.po_root)
		for error in errors:
			print(error, file=sys.stderr)
		return 1 if errors else 0

	report(args.po_root)
	return 0


if __name__ == '__main__':
	raise SystemExit(main())
