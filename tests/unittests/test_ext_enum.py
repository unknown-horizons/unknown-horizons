import enum

import pytest

from horizons.ext.enum import Enum

Colors = Enum('red', 'blue', 'green')


def test_enum_is_stdlib_enum_class():
    assert isinstance(Colors, enum.EnumType)


def test_member_is_stdlib_enum_member():
    assert isinstance(Colors.red, enum.Enum)


def test_attribute_access_values_and_index():
    assert [Colors.red.index, Colors.blue.index, Colors.green.index] == [0, 1, 2]


def test_str_returns_name():
    assert str(Colors.green) == 'green'


def test_int_indexing_keeps_legacy_semantics():
    assert Colors[0] is Colors.red
    assert Colors[2] is Colors.green


def test_name_indexing():
    assert Colors['blue'] is Colors.blue


def test_iteration_order():
    assert [member.name for member in Colors] == ['red', 'blue', 'green']


def test_ordering_by_index():
    assert Colors.red < Colors.blue
    assert Colors.green > Colors.red
    assert Colors.blue <= Colors.blue


def test_cross_enum_members_are_not_equal():
    Other = Enum('red', 'blue', 'green')
    assert Colors.red != Other.red
    assert len({Colors.red, Other.red}) == 2


def test_get_item_for_string():
    assert Colors.get_item_for_string('blue') is Colors.blue


def test_get_item_for_string_unknown_key():
    with pytest.raises(KeyError):
        Colors.get_item_for_string('black')


def test_get_extended_appends_after_base():
    Extended = Enum.get_extended(Colors, 'yellow')
    assert Extended.yellow.index == 3
    assert Extended.red.index == 0
    assert Extended.red is not Colors.red
