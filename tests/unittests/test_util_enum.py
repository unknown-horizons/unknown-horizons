from enum import Enum

import pytest

from horizons.util.enum import extend_enum


class Base(Enum):
    a = 0
    b = 1


def test_extend_enum_appends_after_base():
    Extended = extend_enum(Base, 'c', 'd')
    assert [member.value for member in Extended] == [0, 1, 2, 3]
    assert Extended.c.value == 2
    assert Extended.a is not Base.a


def test_extend_enum_rejects_duplicate_key():
    with pytest.raises(ValueError):
        extend_enum(Base, 'a')
