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

import polib

from development.translation import check_glossary


def write_po(path, entries, metadata=None):
	path.parent.mkdir(parents=True, exist_ok=True)
	po = polib.POFile()
	po.metadata = metadata or {
		'Content-Type': 'text/plain; charset=utf-8',
		'Language': 'de',
	}
	for msgid, msgstr in entries:
		po.append(polib.POEntry(msgid=msgid, msgstr=msgstr))
	po.save(path)
	return path


def make_tree(tmp_path, terms=(('game', ''), ('ship', ''), ('unused', '')),
              language_terms=None, language_metadata=None):
	po_root = tmp_path / 'po'
	write_po(po_root / 'terminology' / 'terminology.pot', terms)
	write_po(
		po_root / 'terminology' / 'de.po',
		language_terms if language_terms is not None else terms,
		language_metadata,
	)
	write_po(po_root / 'uh' / 'unknown-horizons.pot', [('The game starts', '')])
	write_po(po_root / 'voices' / 'unknown-horizons-voices.pot', [('A ship', '')])
	return po_root


def test_term_matches_is_case_insensitive_and_word_aware():
	assert check_glossary.term_matches('ship', 'A Ship arrives')
	assert check_glossary.term_matches('ship', 'shipyard')
	assert not check_glossary.term_matches('ship', 'warship')


def test_unused_terms_checks_every_translation_template(tmp_path):
	po_root = make_tree(tmp_path)
	terms = check_glossary.read_terms(po_root / 'terminology' / 'terminology.pot')

	assert check_glossary.unused_terms(terms, check_glossary.template_texts(po_root)) == ['unused']


def test_check_reports_unused_terms(tmp_path):
	po_root = make_tree(tmp_path)
	assert check_glossary.check(po_root) == ["unused glossary term: 'unused'"]


def test_check_reports_missing_and_extra_language_terms(tmp_path):
	po_root = make_tree(
		tmp_path,
		language_terms=(('game', 'Spiel'), ('extra', 'Extra')),
	)
	errors = check_glossary.check(po_root)
	assert "po/terminology/de.po: missing term 'ship'" in errors
	assert "po/terminology/de.po: missing term 'unused'" in errors
	assert "po/terminology/de.po: term not in template 'extra'" in errors


def test_check_reports_missing_language_header(tmp_path):
	po_root = make_tree(tmp_path, language_metadata={'Content-Type': 'text/plain; charset=utf-8'})
	assert any('missing Language header' in error for error in check_glossary.check(po_root))


def test_check_reports_missing_template(tmp_path):
	assert check_glossary.check(tmp_path / 'po') == [
		'missing glossary template: po/terminology/terminology.pot']


def test_prune_removes_unused_terms_and_pootle_metadata(tmp_path):
	po_root = make_tree(
		tmp_path,
		language_metadata={
			'Content-Type': 'text/plain; charset=utf-8',
			'Language': 'de',
			'Project-Id-Version': 'PACKAGE VERSION',
			'X-Generator': 'Pootle 2.5.0',
			'X-POOTLE-MTIME': '1356883229.0',
			'Last-Translator': 'Anonymous Pootle User',
		},
	)

	check_glossary.prune(po_root)

	template = polib.pofile(str(po_root / 'terminology' / 'terminology.pot'))
	language = polib.pofile(str(po_root / 'terminology' / 'de.po'))
	assert [entry.msgid for entry in template] == ['game', 'ship']
	assert [entry.msgid for entry in language] == ['game', 'ship']
	assert 'Pootle' not in template.metadata.get('X-Generator', '')
	assert template.metadata['Project-Id-Version'] == 'Unknown Horizons'
	assert 'X-POOTLE-MTIME' not in language.metadata
	assert 'X-Generator' not in language.metadata
	assert language.metadata['Last-Translator'] == ''
	assert language.metadata['Project-Id-Version'] == 'Unknown Horizons'
	assert check_glossary.check(po_root) == []
