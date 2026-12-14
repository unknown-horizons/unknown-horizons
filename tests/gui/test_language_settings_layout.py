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

"""Regression tests: the language section layout and its progress label."""

from tests.gui import gui_test


def _absolute_rect(widget):
	x, y = widget.real_widget.getAbsolutePosition()
	width, height = widget.size
	return x, y, x + width, y + height


def _select(gui, display_name):
	listbox = gui.find('settings_window/uni_language')
	listbox.selected = list(listbox.items).index(display_name)
	listbox.event_mapper.callbacks['default']['action']()


@gui_test(timeout=60)
def test_language_section_is_fully_visible(gui):
	gui.trigger('menu/settings_button')
	gui.trigger('settings_window/game_settings_right')

	left_pane = gui.find('settings_window/game_left')
	scroll_area = gui.find('settings_window/uni_language').parent
	status_label = gui.find('settings_window/language_translation_status')

	_, _, _, pane_bottom = _absolute_rect(left_pane)
	_, _, _, scroll_bottom = _absolute_rect(scroll_area)
	_, label_top, _, label_bottom = _absolute_rect(status_label)

	assert label_bottom <= pane_bottom, (
		f"status label ends at {label_bottom}, pane ends at {pane_bottom}")
	assert scroll_bottom < label_top, (
		f"scroll area ends at {scroll_bottom}, label starts at {label_top}")
	# A 276px-wide ScrollArea clips the right 4px of its 12px scrollbar
	# (verified in a frame capture); 272px keeps the whole scrollbar visible.
	assert scroll_area.size[0] <= 272, (
		f"scroll area is {scroll_area.size[0]}px wide, clipping the scrollbar")

	gui.trigger('settings_window/cancelButton')


@gui_test(timeout=60)
def test_tooltip_resizes_when_content_grows(gui):
	gui.trigger('menu/settings_button')
	gui.trigger('settings_window/game_settings_right')
	status = gui.find('settings_window/language_translation_status')

	# First hover with the short base-language tooltip.
	_select(gui, 'System default')
	status.cooldown = 0
	status.show_tooltip()
	base_size = (status.label.size, status.bg.size, status.bg.height_tiles)
	status.hide_tooltip()

	# Then switch to a language with the longer per-domain tooltip.
	_select(gui, 'Deutsch')
	status.cooldown = 0
	status.show_tooltip()
	first_size = (status.label.size, status.bg.size, status.bg.height_tiles)
	status.hide_tooltip()

	status.cooldown = 0
	status.show_tooltip()
	second_size = (status.label.size, status.bg.size, status.bg.height_tiles)

	assert first_size != base_size, 'the longer tooltip did not grow at all'
	assert first_size == second_size, f'first hover {first_size} != second hover {second_size}'
	gui.trigger('settings_window/cancelButton')


@gui_test(timeout=60)
def test_language_status_always_shows_text_and_tooltip(gui):
	gui.trigger('menu/settings_button')
	gui.trigger('settings_window/game_settings_right')
	status_label = gui.find('settings_window/language_translation_status')

	# The base language ("System default") used to leave the label empty.
	# Its explanatory text needs two wrapped lines.
	assert status_label.text
	assert '\n' in status_label.text
	assert status_label.helptext
	assert status_label.wrap_text
	assert status_label.size[1] >= 36

	_select(gui, 'Deutsch')
	assert '100%' in status_label.text
	assert 'Overall' in status_label.helptext
	assert 'Interface' in status_label.helptext

	# No tooltip line may wrap: the label must be wide enough for the longest one.
	status_label.show_tooltip()
	probe = status_label.probe
	for line in status_label.helptext.split('\n'):
		probe.text = line
		probe.adaptLayout()
		assert probe.width <= status_label.label.width, f'{line!r} wraps in the tooltip'

	_select(gui, 'Tiếng Việt')
	assert '0%' in status_label.text
	assert status_label.helptext

	gui.trigger('settings_window/cancelButton')
