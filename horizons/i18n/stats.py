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

"""
Runtime access to the translation coverage statistics.

The document is generated at build time by
``development.translation_stats`` and written to ``content/lang/stats.json``.
"""


def get_overall(stats, language):
	"""Return the rounded overall percentage for a language, or None.

	Also accepts the legacy flat ``{language: percentage}`` format.
	"""
	if 'combined' in stats:
		try:
			value = stats['combined']['overall'][language]
		except (KeyError, TypeError):
			return None
	else:
		value = stats.get(language)
	if value is None:
		return None
	return int(round(value))


def get_domain_percentages(stats, language):
	"""Return ``{domain: percent}`` for a language from a stats document."""
	result = {}
	for domain, languages in (stats.get('domains') or {}).items():
		try:
			result[domain] = languages[language]['percent']
		except (KeyError, TypeError):
			continue
	return result
