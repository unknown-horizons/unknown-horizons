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

from fife.extensions.pychan import widgets

from horizons.gui.widgets.statswidget import StatsWidget


class PlayersOverview(StatsWidget):
	"""Widget that shows the scores of every player in the game."""

	widget_file_name = 'players_overview.xml'

	def __init__(self, session):
		super().__init__(session)
		# this is supposed to run on the tick after the stats update

	def refresh(self):
		super().refresh()
		for player in sorted(self.session.world.players, key=lambda player: (-player.get_latest_stats().total_score, player.worldid)):
			self._add_line_to_gui(player)
		self._gui.adaptLayout()

	def _add_line_to_gui(self, player):
		stats = player.get_latest_stats()

		emblem = widgets.Label(name=f'emblem_{player.worldid:d}', text="   ")
		emblem.background_color = player.color
		emblem.min_size = emblem.max_size = (12, 20)

		name = widgets.Label(name=f'player_{player.worldid:d}')
		name.text = player.name
		name.min_size = name.max_size = (108, 20)

		money_score = widgets.Label(name=f'money_score_{player.worldid:d}')
		money_score.text = str(stats.money_score)
		money_score.min_size = money_score.max_size = (60, 20)

		land_score = widgets.Label(name=f'land_score_{player.worldid:d}')
		land_score.text = str(stats.land_score)
		land_score.min_size = land_score.max_size = (50, 20)

		resource_score = widgets.Label(name=f'resource_score_{player.worldid:d}')
		resource_score.text = str(stats.resource_score)
		resource_score.min_size = resource_score.max_size = (90, 20)

		building_score = widgets.Label(name=f'building_score_{player.worldid:d}')
		building_score.text = str(stats.building_score)
		building_score.min_size = building_score.max_size = (70, 20)

		settler_score = widgets.Label(name=f'settler_score_{player.worldid:d}')
		settler_score.text = str(stats.settler_score)
		settler_score.min_size = settler_score.max_size = (60, 20)

		unit_score = widgets.Label(name=f'unit_score_{player.worldid:d}')
		unit_score.text = str(stats.unit_score)
		unit_score.min_size = unit_score.max_size = (50, 20)

		total_score = widgets.Label(name=f'total_score_{player.worldid:d}')
		total_score.text = str(stats.total_score)
		total_score.min_size = total_score.max_size = (70, 20)

		hbox = widgets.HBox()
		hbox.addChild(emblem)
		hbox.addChild(name)
		hbox.addChild(money_score)
		hbox.addChild(land_score)
		hbox.addChild(resource_score)
		hbox.addChild(building_score)
		hbox.addChild(settler_score)
		hbox.addChild(unit_score)
		hbox.addChild(total_score)
		self._content_vbox.addChild(hbox)
