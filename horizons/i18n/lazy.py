"""Minimal lazy strings for translated text.

A LazyString defers a callable until the value is used, so translated
constants defined at import time follow later language changes.
"""


class LazyString:
	"""A str-like value that re-evaluates func(*args, **kwargs) on every use."""

	__slots__ = ('_func', '_args', '_kwargs')

	def __init__(self, func, *args, **kwargs):
		self._func = func
		self._args = args
		self._kwargs = kwargs

	@property
	def value(self):
		return self._func(*self._args, **self._kwargs)

	def __str__(self):
		return str(self.value)

	def __format__(self, format_spec):
		return format(self.value, format_spec)

	def __bool__(self):
		return bool(self.value)

	def __eq__(self, other):
		return self.value == other

	def __hash__(self):
		return hash(self.value)

	def __getattr__(self, name):
		# Only reached for attributes the class doesn't define. Guard against
		# recursion before __init__ has run (e.g. during copy or unpickling).
		if name in ('_func', '_args', '_kwargs'):
			raise AttributeError(name)
		return getattr(self.value, name)

	def __repr__(self):
		try:
			return f'LazyString({self.value!r})'
		except Exception:
			return '<LazyString broken>'
