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

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DESKTOP_TEMPLATE = ROOT / "content" / "packages" / "unknown-horizons.desktop.in"
GAME_COMMENT = "A 2D real time strategy simulation with an emphasis on economy and city building"

pytestmark = pytest.mark.skipif(
	not (shutil.which("xgettext") and shutil.which("msgfmt")),
	reason="gettext tools are required",
)


def test_desktop_entry_strings_are_extractable():
	"""The desktop entry must use gettext-compatible keys, so translators see them."""
	result = subprocess.run(
		["xgettext", "--language=Desktop", "--no-wrap", "--output=-", str(DESKTOP_TEMPLATE)],
		check=True, capture_output=True, text=True)

	assert f'msgid "{GAME_COMMENT}"' in result.stdout
	assert 'msgid "Unknown Horizons"' in result.stdout


def test_desktop_entry_translations_are_merged(tmp_path):
	"""msgfmt --desktop replaces the template keys with the translations."""
	po_dir = tmp_path / "po"
	po_dir.mkdir()
	(po_dir / "LINGUAS").write_text("de\n")
	(po_dir / "de.po").write_text(
		'msgid ""\n'
		'msgstr "Content-Type: text/plain; charset=UTF-8\\n"\n'
		'\n'
		'msgid "Unknown Horizons"\n'
		'msgstr "Unbekannte Horizonte"\n'
		'\n'
		f'msgid "{GAME_COMMENT}"\n'
		'msgstr "Eine 2D-Echtzeit-Strategiesimulation mit Schwerpunkt auf Wirtschaft und Städtebau"\n')

	output = tmp_path / "unknown-horizons.desktop"
	subprocess.run(
		["msgfmt", "--desktop", f"--template={DESKTOP_TEMPLATE}", "-d", str(po_dir), "-o", str(output)],
		check=True)

	content = output.read_text()
	assert "Name[de]=Unbekannte Horizonte" in content
	assert "Comment[de]=Eine 2D-Echtzeit-Strategiesimulation" in content
