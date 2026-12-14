from horizons.i18n.lazy import LazyString


def test_reevaluates_on_every_use():
	value = 'a'
	lazy = LazyString(lambda: value)
	assert str(lazy) == 'a'
	value = 'b'
	assert str(lazy) == 'b'


def test_format_applies_spec_to_resolved_value():
	lazy = LazyString(lambda: 1.2345)
	assert f'{lazy:.2f}' == '1.23'
	assert format(lazy, '>8') == '  1.2345'


def test_eq_and_hash_match_resolved_value():
	lazy = LazyString(lambda: 'x')
	assert lazy == 'x'
	assert hash(lazy) == hash('x')
	assert {'x': 1}[lazy] == 1


def test_bool_follows_resolved_value():
	assert LazyString(lambda: 'x')
	assert not LazyString(lambda: '')


def test_getattr_delegates_to_resolved_value():
	assert LazyString(lambda: 'abc').upper() == 'ABC'


def test_repr_shows_resolved_value():
	assert repr(LazyString(lambda: 'x')) == "LazyString('x')"
