"""Temporary factory for enums not yet migrated to stdlib enum syntax.

Consumers are being migrated to stdlib class syntax
(``class X(Enum): ...``), after which this module is deleted.
"""

from enum import Enum as _StdlibEnum


def Enum(*keys):
	return _StdlibEnum('Enum', {key: position for position, key in enumerate(keys)})
