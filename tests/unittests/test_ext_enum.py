import enum

from horizons.ext.enum import Enum

Colors = Enum('red', 'blue', 'green')


def test_enum_is_stdlib_enum_class():
    assert isinstance(Colors, enum.EnumType)


def test_member_is_stdlib_enum_member():
    assert isinstance(Colors.red, enum.Enum)


def test_attribute_access_values():
    assert [Colors.red.value, Colors.blue.value, Colors.green.value] == [0, 1, 2]


def test_name_indexing():
    assert Colors['blue'] is Colors.blue


def test_iteration_order():
    assert [member.name for member in Colors] == ['red', 'blue', 'green']


def test_cross_enum_members_are_not_equal():
    Other = Enum('red', 'blue', 'green')
    assert Colors.red != Other.red
    assert len({Colors.red, Other.red}) == 2


def test_keyconfig_action_names_are_plain():
    from horizons.gui.keylisteners.keyconfig import KeyConfig
    assert KeyConfig._Actions.LEFT.name == 'LEFT'
    assert [action.name for action in KeyConfig._Actions][:2] == ['LEFT', 'RIGHT']
