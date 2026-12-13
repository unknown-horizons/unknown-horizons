"""Compatibility shim: the legacy UH enum API backed by the stdlib enum module.

This module is temporary. Consumers are being migrated to stdlib idioms
(``Enum(value)``, ``.value``, ``.name``, ``horizons.util.enum.extend_enum``),
after which this module is deleted.
"""

from enum import Enum as _StdlibEnum
from enum import EnumMeta as _StdlibEnumMeta


class _UHEnumMeta(_StdlibEnumMeta):
	def __getitem__(cls, name):
		# Legacy API: E[0] meant positional lookup. Stdlib E['name'] still works.
		if isinstance(name, int) and not isinstance(name, bool):
			return cls(name)
		return super().__getitem__(name)


class _UHEnum(_StdlibEnum, metaclass=_UHEnumMeta):
	@property
	def index(self):
		return self.value

	def __str__(self):
		return self.name

	def __lt__(self, other):
		if not isinstance(other, _UHEnum):
			return NotImplemented
		return self.value < other.value

	def __le__(self, other):
		if not isinstance(other, _UHEnum):
			return NotImplemented
		return self.value <= other.value

	def __gt__(self, other):
		if not isinstance(other, _UHEnum):
			return NotImplemented
		return self.value > other.value

	def __ge__(self, other):
		if not isinstance(other, _UHEnum):
			return NotImplemented
		return self.value >= other.value

	@classmethod
	def get_item_for_string(cls, key):
		return cls[key]


def Enum(*keys):
	return _UHEnum('Enum', {key: position for position, key in enumerate(keys)})


def _get_extended(base_enum, *keys):
	members = {member.name: member.value for member in base_enum}
	next_value = max(members.values(), default=-1) + 1
	for offset, key in enumerate(keys):
		if key in members:
			raise ValueError(f'{key!r} already in {base_enum.__name__}')
		members[key] = next_value + offset
	return _UHEnum('Enum', members)


Enum.get_extended = _get_extended
