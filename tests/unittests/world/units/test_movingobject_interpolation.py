import pytest

from horizons.world.units.movingobject import (
	_interpolate_position,
	_interpolation_fraction,
)


def test_fraction_progresses_with_time():
	# tps=10, start of the step: next tick is exactly one tick away.
	assert _interpolation_fraction(0, 10, 0, 10.1, 10.0, 10) == pytest.approx(0.0)
	# Half a tick before the next tick.
	assert _interpolation_fraction(0, 10, 0, 10.05, 10.0, 10) == pytest.approx(0.05)
	# At the next tick.
	assert _interpolation_fraction(0, 10, 0, 10.0, 10.0, 10) == pytest.approx(0.1)
	# Behind schedule: clamp at the end of the step.
	assert _interpolation_fraction(0, 1, 0, 9.9, 10.0, 10) == pytest.approx(1.0)


def test_fraction_handles_pause_and_zero_duration():
	assert _interpolation_fraction(0, 10, 0, None, 10.0, 10) is None
	assert _interpolation_fraction(0, 10, 0, 10.1, 10.0, 0) is None
	assert _interpolation_fraction(0, 0, 0, 10.1, 10.0, 10) == pytest.approx(1.0)


def test_interpolate_position():
	assert _interpolate_position((0, 0), (10, 4), 0.0) == pytest.approx((0.0, 0.0))
	assert _interpolate_position((0, 0), (10, 4), 0.5) == pytest.approx((5.0, 2.0))
	assert _interpolate_position((0, 0), (10, 4), 1.0) == pytest.approx((10.0, 4.0))
	# clamp
	assert _interpolate_position((0, 0), (10, 4), 1.5) == pytest.approx((10.0, 4.0))
	assert _interpolate_position((0, 0), (10, 4), -1.0) == pytest.approx((0.0, 0.0))


import gc

from horizons.world.units.movingobject import _VISUAL_UNITS, _is_teleport


class _Point:
	def __init__(self, x, y):
		self.x = x
		self.y = y


def test_is_teleport():
	assert not _is_teleport(_Point(4, 4), _Point(5, 4))
	assert not _is_teleport(_Point(4, 4), _Point(5, 5))   # diagonal step
	assert _is_teleport(_Point(4, 4), _Point(6, 4))
	assert _is_teleport(_Point(4, 4), _Point(4, 9))


def test_visual_registry_does_not_keep_units_alive():
	import weakref

	class _Unit:
		pass

	unit = _Unit()
	_VISUAL_UNITS.add(unit)
	ref = weakref.ref(unit)
	del unit
	gc.collect()
	assert ref() is None


def test_update_visual_position_ignores_removed_unit():
	from horizons.world.units.movingobject import MovingObject

	unit = object.__new__(MovingObject)
	unit._instance = None
	unit._visual_duration = 1
	_VISUAL_UNITS.add(unit)

	unit._update_visual_position()

	assert unit not in _VISUAL_UNITS


def test_clamp_fraction_never_goes_backwards():
	from horizons.world.units.movingobject import _clamp_fraction

	assert _clamp_fraction(None, 0.2) == 0.2
	assert _clamp_fraction(0.2, 0.4) == 0.4
	# a speed change can make the raw estimate jump backwards; never show that
	assert _clamp_fraction(0.6, 0.4) == 0.6
