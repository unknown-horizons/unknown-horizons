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

from unittest import mock

from tests.gui import gui_test


def show_tooltip(text):
	from fife.extensions.pychan.widgets import Label

	widget = Label(name='test_label')
	widget.helptext = text
	widget.cooldown = 0
	widget.show_tooltip()
	return widget


@gui_test(use_dev_map=True, timeout=60)
def test_tooltip_background_relayout(gui):
	from horizons.gui.widgets.icongroup import TooltipBG

	bg = TooltipBG()
	slices = TooltipBG.slice_sizes()
	bg.width_tiles = 3
	bg.height_tiles = 2
	bg.relayout()
	bg.adaptLayout()

	# top row + 2 middle rows + bottom row
	assert len(bg.children) == 4
	for row in bg.children:
		# left cap + 3 center tiles + right cap
		assert len(row.children) == 5

	expected_width = slices['left'] + 3 * slices['center_width'] + slices['right']
	expected_height = slices['top'] + 2 * slices['center_height'] + slices['bottom']
	assert bg.size == (expected_width, expected_height)


@gui_test(use_dev_map=True, timeout=60)
def test_tooltip_text_sizing(gui):
	from horizons.gui.widgets import tooltip as tooltip_module

	# short text: exactly one center tile, background covers the label
	tooltip = show_tooltip('Hi')
	one_line_height = tooltip.label.height
	assert tooltip.bg.width_tiles == 1, (
		tooltip.label.width, tooltip.label.height, tooltip.bg.width_tiles, tooltip.bg.size)
	assert tooltip.bg.size[0] >= tooltip.label.position[0] + tooltip.label.width

	# long text: wraps to several lines and stays within the screen
	tooltip = show_tooltip('word ' * 100)
	assert tooltip.label.height > one_line_height
	assert tooltip.bg.size[0] <= tooltip_module._get_screen_width()

	# unbreakable token: no crash, background still on screen
	tooltip = show_tooltip('x' * 500)
	assert tooltip.bg.size[0] <= tooltip_module._get_screen_width()

	# explicit [br] becomes a real line break
	tooltip = show_tooltip('first[br]second')
	assert '[br]' not in tooltip.label.text
	assert '\n' in tooltip.label.text

	# literal backslash-n stays inline
	tooltip = show_tooltip(r'first\nsecond')
	assert r'\n' not in tooltip.label.text
	assert 'first second' in tooltip.label.text

	# narrow screen: the background never exceeds the screen
	with mock.patch('horizons.gui.widgets.tooltip._get_screen_width', return_value=320):
		tooltip = show_tooltip('word ' * 100)
	assert tooltip.bg.size[0] <= 320
	assert tooltip.bg.width_tiles >= 1

	# degenerate helptext still renders a non-zero tooltip
	tooltip = show_tooltip('[br]')
	assert tooltip.bg.size[0] > 0
	assert tooltip.bg.size[1] > 0

	# whitespace-only helptext renders a non-zero tooltip too
	tooltip = show_tooltip('   ')
	assert tooltip.bg.size[0] > 0
	assert tooltip.bg.size[1] > 0


@gui_test(use_dev_map=True, timeout=60)
def test_tooltip_icons(gui):
	# two resources -> two icons and two amount labels
	tooltip = show_tooltip('[[Buildmenu 1:250 4:2]]')
	assert len(tooltip.iconbox.children) == 4

	# background covers the icon row even though the text is short
	assert tooltip.bg.size[0] >= tooltip.iconbox.position[0] + tooltip.iconbox.width

	# repeated shows reuse the icon row instead of accumulating widgets
	gui_children = len(tooltip.gui.children)
	for _ in range(3):
		tooltip.hide_tooltip()
		tooltip.cooldown = 0
		tooltip.show_tooltip()
	assert len(tooltip.gui.children) == gui_children
	assert len(tooltip.iconbox.children) == 4


@gui_test(use_dev_map=True, timeout=60)
def test_tooltip_probe_is_reused(gui):
	from fife.extensions import pychan

	tooltip = show_tooltip('Hi')
	# Snapshot after the first show: all one-time widgets exist by now.
	widget_count = len(pychan.manager.allWidgets)
	for _ in range(3):
		tooltip.hide_tooltip()
		tooltip.cooldown = 0
		tooltip.show_tooltip()
	assert len(pychan.manager.allWidgets) == widget_count


@gui_test(use_dev_map=True, timeout=60)
def test_tooltip_position_respects_screen_width(gui):
	from horizons.gui.widgets import tooltip as tooltip_module

	tooltip = show_tooltip('Hi')
	tooltip.position = (790, 300)
	with mock.patch('horizons.gui.widgets.tooltip._get_screen_width', return_value=800):
		tooltip.position_tooltip((0, 0))
	assert tooltip.gui.x == 800 - tooltip.gui.size[0] - tooltip_module.SCREEN_MARGIN


@gui_test(use_dev_map=True, timeout=60)
def test_slice_probes_are_not_leaked(gui):
	from fife.extensions import pychan

	from horizons.gui.widgets.icongroup import TooltipBG

	before = len(pychan.manager.allWidgets)
	TooltipBG.slice_sizes()
	assert len(pychan.manager.allWidgets) == before
