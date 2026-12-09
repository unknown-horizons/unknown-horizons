import math


def center_tile_count(target, leading, trailing, center):
	"""Number of center tiles so that leading + n * center + trailing >= target."""
	return max(1, math.ceil(max(0, target - leading - trailing) / center))


def clamp_center_tiles(count, limit, leading, trailing, center):
	"""Reduce count until the tiled size fits into limit, if that is possible."""
	max_count = max(1, (limit - leading - trailing) // center)
	return min(count, max_count)
