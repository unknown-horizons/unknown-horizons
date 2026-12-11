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
