import math

import horizons.globals
from horizons.command.unit import Act
from horizons.world.units.movingobject import _update_visual_units
from tests.gui import gui_test
from tests.gui.helper import get_player_ship


@gui_test(use_dev_map=True, timeout=120)
def test_unit_sprite_stays_on_model_step(gui):
	ship = get_player_ship(gui.session)
	target = gui.session.world.get_random_possible_ship_position()
	Act(ship, target.x, target.y)(gui.session.world.player)

	violations = []

	def check():
		for unit in gui.session.world.ships + gui.session.world.ground_units:
			if not unit.is_moving():
				continue
			dx = unit._next_target.x - unit.position.x
			dy = unit._next_target.y - unit.position.y
			if dx == 0 and dy == 0:
				continue
			emc = unit.fife_instance.getLocationRef().getExactLayerCoordinates()
			length = math.hypot(dx, dy)
			# sprite must lie on the segment [position, next_target]
			proj = ((emc.x - unit.position.x) * dx + (emc.y - unit.position.y) * dy) / length
			# never behind the model: leading is allowed when a step was
			# cancelled while the previous visual step was still finishing
			if proj < -0.05:
				violations.append((unit.worldid, proj, emc.x, emc.y))

	# the updater must run before the checker, otherwise the checker compares
	# the previous frame's sprite with the current model step
	if _update_visual_units not in horizons.globals.fife.pump:
		horizons.globals.fife.pump.append(_update_visual_units)
	horizons.globals.fife.pump.append(check)
	try:
		gui.run(seconds=8)
	finally:
		horizons.globals.fife.pump.remove(check)

	assert not violations, violations[:10]


def _angle_diff(a, b):
	d = abs(a - b) % 360
	return min(d, 360 - d)


@gui_test(use_dev_map=True, timeout=120)
def test_unit_facing_matches_model_step(gui):
	ship = get_player_ship(gui.session)
	target = gui.session.world.get_random_possible_ship_position()
	Act(ship, target.x, target.y)(gui.session.world.player)

	violations = []

	def check():
		for unit in gui.session.world.ships + gui.session.world.ground_units:
			if not unit.is_moving():
				continue
			dx = unit._next_target.x - unit.position.x
			dy = unit._next_target.y - unit.position.y
			if dx == 0 and dy == 0:
				continue
			expected = math.degrees(math.atan2(-dy, dx)) % 360
			actual = unit.fife_instance.getRotation()
			if _angle_diff(actual, expected) > 45:
				violations.append((unit.worldid, actual, expected))

	horizons.globals.fife.pump.append(check)
	try:
		gui.run(seconds=8)
	finally:
		horizons.globals.fife.pump.remove(check)

	assert not violations, violations[:10]
