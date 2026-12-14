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

import json

import polib
import pytest

import horizons.i18n
from development import translation_stats
from horizons.i18n import stats as runtime_stats


def write_po(path, entries):
	path.parent.mkdir(parents=True, exist_ok=True)
	po = polib.POFile()
	po.metadata = {'Content-Type': 'text/plain; charset=utf-8'}
	for entry in entries:
		po.append(entry)
	po.save(path)


def make_entry(msgid, msgstr='', fuzzy=False, obsolete=False):
	entry = polib.POEntry(msgid=msgid, msgstr=msgstr)
	entry.fuzzy = fuzzy
	entry.obsolete = obsolete
	return entry


def test_po_counts_separates_fuzzy_from_translated_and_ignores_header_and_obsolete(tmp_path):
	path = tmp_path / 'de.po'
	write_po(path, [
		make_entry('translated', 'übersetzt'),
		make_entry('suggestion', 'vorschlag', fuzzy=True),
		make_entry('missing'),
		make_entry('gone', 'weg', obsolete=True),
	])

	counts = translation_stats.po_counts(path)

	assert counts == {'translated': 1, 'fuzzy': 1, 'missing': 1, 'total': 3}


def test_collect_domain_aggregates_scenario_files_per_language(tmp_path):
	po_root = tmp_path / 'po'
	write_po(po_root / 'scenarios' / 'de' / 'tutorial.po', [make_entry('a', 'A')])
	write_po(po_root / 'scenarios' / 'de' / 'The_Unknown.po',
	         [make_entry('b', 'B'), make_entry('c')])
	write_po(po_root / 'scenarios' / 'fr' / 'tutorial.po', [make_entry('a')])

	domain = translation_stats.collect_domain(po_root, 'scenarios')

	assert domain['de'] == {
		'translated': 2, 'fuzzy': 0, 'missing': 1, 'total': 3, 'percent': 66.7,
	}
	assert domain['fr'] == {
		'translated': 0, 'fuzzy': 0, 'missing': 1, 'total': 1, 'percent': 0.0,
	}


def test_combine_weights_by_string_count_instead_of_averaging_percentages():
	domains = {
		'uh': {'de': {'translated': 1, 'total': 1}},
		'voices': {'de': {'translated': 0, 'total': 99}},
	}

	assert translation_stats.combine(domains, ['uh', 'voices']) == {'de': 1.0}


def test_combine_does_not_penalize_a_locale_missing_an_optional_domain():
	domains = {
		'uh': {'de': {'translated': 2, 'total': 4}},
		'voices': {'fr': {'translated': 1, 'total': 1}},
	}

	combined = translation_stats.combine(domains, ['uh', 'voices'])

	assert combined == {'de': 50.0, 'fr': 100.0}


def test_build_stats_produces_schema_2_with_domains_and_weighted_combined_values(tmp_path):
	po_root = tmp_path / 'po'
	write_po(po_root / 'uh' / 'de.po', [
		make_entry('a', 'A'), make_entry('b', 'B', fuzzy=True), make_entry('c'),
	])
	write_po(po_root / 'uh-server' / 'de.po', [make_entry('s')])
	write_po(po_root / 'voices' / 'de.po', [make_entry('v', 'V')])
	write_po(po_root / 'scenarios' / 'de' / 'tutorial.po', [
		make_entry('x', 'X'), make_entry('y'),
	])

	stats = translation_stats.build_stats(po_root)

	assert stats['schema'] == 2
	assert set(stats['domains']) == {'uh', 'uh-server', 'voices', 'scenarios'}
	assert stats['domains']['uh']['de']['percent'] == 33.3
	assert stats['combined']['interface'] == {'de': 33.3}
	# content: 2 translated of 3 (voices 1/1 + scenarios 1/2)
	assert stats['combined']['content'] == {'de': 66.7}
	# overall: 3 translated of 7 total across all four domains
	assert stats['combined']['overall'] == {'de': 42.9}


def test_get_overall_returns_rounded_percentage_and_none_for_unknown_language():
	stats = {'combined': {'overall': {'de': 42.9}}}

	assert runtime_stats.get_overall(stats, 'de') == 43
	assert runtime_stats.get_overall(stats, 'xx') is None


def test_get_domain_percentages_returns_every_present_domain():
	stats = {'domains': {
		'uh': {'de': {'percent': 86.5}},
		'voices': {'de': {'percent': 100.0}},
		'scenarios': {'fr': {'percent': 10.0}},
	}}

	assert runtime_stats.get_domain_percentages(stats, 'de') == {'uh': 86.5, 'voices': 100.0}
	assert runtime_stats.get_domain_percentages(stats, 'xx') == {}


def test_language_translation_breakdown_reads_domains_from_stats_json(tmp_path, monkeypatch):
	lang_dir = tmp_path / 'content' / 'lang'
	lang_dir.mkdir(parents=True)
	(lang_dir / 'stats.json').write_text(json.dumps({
		'schema': 2,
		'domains': {'uh': {'de': {'percent': 86.5}}, 'voices': {'de': {'percent': 100.0}}},
		'combined': {'overall': {'de': 81.2}},
	}))
	monkeypatch.chdir(tmp_path)
	monkeypatch.setattr(horizons.i18n, 'LANGCACHE', {'de': 'irrelevant'})

	assert horizons.i18n.get_language_translation_breakdown('de') == {
		'overall': 81, 'uh': 86.5, 'voices': 100.0,
	}


def test_language_translation_stats_reads_overall_from_stats_json(tmp_path, monkeypatch):
	lang_dir = tmp_path / 'content' / 'lang'
	lang_dir.mkdir(parents=True)
	(lang_dir / 'stats.json').write_text(json.dumps({
		'schema': 2,
		'combined': {'overall': {'de': 42.9}},
	}))
	monkeypatch.chdir(tmp_path)
	monkeypatch.setattr(horizons.i18n, 'LANGCACHE', {'de': 'irrelevant'})

	assert horizons.i18n.get_language_translation_stats('de') == 43


def test_language_translation_stats_supports_legacy_flat_stats_json(tmp_path, monkeypatch):
	lang_dir = tmp_path / 'content' / 'lang'
	lang_dir.mkdir(parents=True)
	(lang_dir / 'stats.json').write_text(json.dumps({'de': 17}))
	monkeypatch.chdir(tmp_path)
	monkeypatch.setattr(horizons.i18n, 'LANGCACHE', {'de': 'irrelevant'})

	assert horizons.i18n.get_language_translation_stats('de') == 17
