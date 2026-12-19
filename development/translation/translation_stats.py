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
# Tool: translation_stats.py
#
# Builds the translation coverage statistics written to content/lang/stats.json.
# It scans every gettext domain (interface, multiplayer server, voices and
# scenarios), counts translated, fuzzy and missing entries per language,
# aggregates the counts per domain and combines the domains into weighted
# percentages. setup.py runs it at build time and the game reads the JSON.
#
# Steps:
#   1. Discover the PO files of every gettext domain.
#   2. Count translated, fuzzy and missing entries in each PO file.
#   3. Aggregate the counts per language and domain.
#   4. Combine the domains into weighted percentages.
#   5. Write the stats document as UTF-8 JSON.
# =============================================================================

import glob
import json
import os
from collections.abc import Mapping, Sequence

from horizons.ext import polib

SCHEMA_VERSION = 2

# [1] gettext domains and the glob (relative to the po root) that holds them.
DOMAIN_PATTERNS = {
	'uh': os.path.join('uh', '*.po'),
	'uh-server': os.path.join('uh-server', '*.po'),
	'voices': os.path.join('voices', '*.po'),
	'scenarios': os.path.join('scenarios', '*', '*.po'),
}


def _empty_counts():
	return {'translated': 0, 'fuzzy': 0, 'missing': 0, 'total': 0}


def _percent(counts):
	total = counts['total']
	if not total:
		return 0.0
	return round(100.0 * counts['translated'] / total, 1)


def _language_for(path, domain):
	if domain == 'scenarios':
		return os.path.basename(os.path.dirname(path))
	return os.path.splitext(os.path.basename(path))[0]


# [2] Count one PO file: header and obsolete entries excluded, fuzzy kept apart.
def po_counts(path):
	"""Return translated/fuzzy/missing/total counts for one PO file.

	The header and obsolete entries are ignored. Fuzzy entries are reported
	separately and excluded from ``translated``.
	"""
	po = polib.pofile(str(path))
	entries = [entry for entry in po if not entry.obsolete and entry.msgid]
	translated = sum(1 for entry in entries if entry.translated())
	fuzzy = sum(1 for entry in entries if entry.fuzzy)
	return {
		'translated': translated,
		'fuzzy': fuzzy,
		'missing': len(entries) - translated - fuzzy,
		'total': len(entries),
	}


# [3] Aggregate every file of a domain per language.
def collect_domain(po_root, domain):
	"""Collect per-language counts for one domain, aggregating multiple files."""
	pattern = os.path.join(str(po_root), DOMAIN_PATTERNS[domain])
	per_language = {}
	for path in sorted(glob.glob(pattern)):
		language = _language_for(path, domain)
		counts = per_language.setdefault(language, _empty_counts())
		file_counts = po_counts(path)
		for key in counts:
			counts[key] += file_counts[key]

	return {
		language: {**counts, 'percent': _percent(counts)}
		for language, counts in sorted(per_language.items())
	}


# [4] Weighted percentage per language, not an average of percentages.
def combine(domains: Mapping[str, Mapping[str, Mapping[str, int]]],
            selected: Sequence[str]):
	"""Combine domains into one percentage per language.

	The result is weighted by the number of entries, not an average of the
	per-domain percentages. Languages missing a domain are only measured
	against the domains they have.
	"""
	languages = sorted({language for domain in selected
	                    for language in domains.get(domain, {})})
	combined = {}
	for language in languages:
		translated = sum(domains.get(domain, {}).get(language, {}).get('translated', 0)
		                 for domain in selected)
		total = sum(domains.get(domain, {}).get(language, {}).get('total', 0)
		            for domain in selected)
		combined[language] = round(100.0 * translated / total, 1) if total else 0.0
	return combined


def build_stats(po_root='po'):
	"""Build the complete stats document from the PO files below ``po_root``."""
	domains = {domain: collect_domain(po_root, domain) for domain in DOMAIN_PATTERNS}
	return {
		'schema': SCHEMA_VERSION,
		'domains': domains,
		'combined': {
			'interface': combine(domains, ['uh']),
			'content': combine(domains, ['voices', 'scenarios']),
			'overall': combine(domains, ['uh', 'uh-server', 'voices', 'scenarios']),
		},
	}


# [5] Write the JSON document, creating parent directories.
def write_stats(path, stats):
	"""Write the stats document as UTF-8 JSON, creating parent directories."""
	directory = os.path.dirname(str(path))
	if directory:
		os.makedirs(directory, exist_ok=True)
	with open(path, 'w', encoding='utf-8') as stats_file:
		json.dump(stats, stats_file, ensure_ascii=False, indent=2, sort_keys=True)
		stats_file.write('\n')
