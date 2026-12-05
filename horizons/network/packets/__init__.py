# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.	See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA	02110-1301	USA
# ###################################################

import _compat_pickle
import importlib
import inspect
import pickle
import sys
from io import BytesIO
from typing import Dict, Set

from horizons.network import NetworkException, PacketTooLarge

__version__ = '0.1'

PICKLE_PROTOCOL = 2
PICKLE_RECIEVE_FROM = 'server'
PICKLE_SAFE = {
	'client': {},
	'server': {},
} # type: Dict[str, Dict[str, Set[str]]]


class SafeUnpickler:
	"""
	NOTE: this is a security related method and may lead to
	execution of arbitrary code if used in a wrong way

	pickle encodes modules and classes using their name. during "unpickling"
	pickle imports the modules and creates instances of these classes again.
	knowing this an attacker could easily create a packet "tricking" pickle
	to load and execute an instance of dangerous classes/methods/commands.
	this is not an exploit but by design!
	e.g. python -c 'import pickle; pickle.loads("cos\nsystem\n(S\"ls ~\"\ntR.")'

	In order to make pickle safer we build a whitelist of modules and classes
	which pickle will check during "unpickling". Please note that we aren't
	100% sure if there is still a way to execute arbitrary code.

	References:
	- http://docs.python.org/library/pickle.html
	- http://nadiana.com/python-pickle-insecure
	"""
	@classmethod
	def add(cls, origin, klass):
		"""Adding SafeUnpickler to the pickle whitelist"""
		global PICKLE_SAFE
		module = klass.__module__
		name = klass.__name__
		if (module == cls.__module__ and name == cls.__name__):
			raise RuntimeError("Adding SafeUnpickler to the pickle whitelist is not allowed")
		types = ['client', 'server'] if origin == 'common' else [origin]
		for origin in types:
			if module not in PICKLE_SAFE[origin]:
				PICKLE_SAFE[origin][module] = set()
			if name not in PICKLE_SAFE[origin][module]:
				PICKLE_SAFE[origin][module].add(name)

	@classmethod
	def set_mode(cls, client=True):
		global PICKLE_RECIEVE_FROM
		if client:
			PICKLE_RECIEVE_FROM = 'server'
		else:
			PICKLE_RECIEVE_FROM = 'client'

	@staticmethod
	def _safe_getattr(obj, name):
		"""Stand-in for builtins.getattr, which protocol 2 uses to pickle nested
		classes (e.g. Game.State). Only resolves classes nested in a whitelisted
		class, so it can't be used to reach arbitrary attributes."""
		allowed = PICKLE_SAFE[PICKLE_RECIEVE_FROM].get(getattr(obj, '__module__', None), ())
		if not (isinstance(obj, type) and obj.__name__ in allowed and isinstance(name, str)):
			raise pickle.UnpicklingError('Attempting to unpickle unsafe attribute lookup')
		if name.startswith('_'):
			raise pickle.UnpicklingError('Attempting to unpickle unsafe attribute "{0}"'.format(name))
		attr = obj.__dict__.get(name)
		if not (isinstance(attr, type) and attr.__module__ == obj.__module__):
			raise pickle.UnpicklingError('Attempting to unpickle unsafe attribute "{0}"'.format(name))
		return attr

	@staticmethod
	def _safe_encode(data, encoding):
		"""Stand-in for _codecs.encode, which protocol 2 uses to pickle bytes."""
		if not (isinstance(data, str) and encoding == 'latin1'):
			raise pickle.UnpicklingError('Attempting to unpickle unsafe codec call')
		return data.encode(encoding)

	@classmethod
	def find_class(cls, module, name):
		global PICKLE_SAFE, PICKLE_RECIEVE_FROM
		# protocol 2 pickles carry python 2 module/class names
		if (module, name) in _compat_pickle.NAME_MAPPING:
			module, name = _compat_pickle.NAME_MAPPING[(module, name)]
		elif module in _compat_pickle.IMPORT_MAPPING:
			module = _compat_pickle.IMPORT_MAPPING[module]
		if (module, name) == ('builtins', 'getattr'):
			return cls._safe_getattr
		if (module, name) == ('_codecs', 'encode'):
			return cls._safe_encode
		if module not in PICKLE_SAFE[PICKLE_RECIEVE_FROM]:
			raise pickle.UnpicklingError(
				'Attempting to unpickle unsafe module "{0}" (class="{1}")'.
				format(module, name))
		mod = importlib.import_module(module)
		if name not in PICKLE_SAFE[PICKLE_RECIEVE_FROM][module]:
			raise pickle.UnpicklingError(
				'Attempting to unpickle unsafe class "{0}" (module="{1}")'.
				format(name, module))
		klass = getattr(mod, name)
		return klass

	@classmethod
	def loads(cls, str):
		class CustomUnpickler(pickle.Unpickler):
			def find_class(self, module, name):
				return cls.find_class(module, name)

		file = BytesIO(str)
		return CustomUnpickler(file).load()


#-------------------------------------------------------------------------------

class packet:
	maxpacketsize = 0

	def __init__(self):
		"""ctor"""

	@staticmethod
	def validate(pkt, protocol):
		return True

	def serialize(self):
		return pickle.dumps(self, PICKLE_PROTOCOL)


#-------------------------------------------------------------------------------
class cmd_ok(packet):
	"""simple ok message"""


SafeUnpickler.add('common', cmd_ok)


#-------------------------------------------------------------------------------
class cmd_error(packet):
	def __init__(self, errorstr, _type=0):
		self.errorstr = errorstr
		self.type = _type

	@staticmethod
	def validate(pkt, protocol):
		if not isinstance(pkt.errorstr, str):
			raise NetworkException("Invalid datatype: errorstr")
		if not isinstance(pkt.type, int):
			raise NetworkException("Invalid datatype: type")


SafeUnpickler.add('common', cmd_error)


#-------------------------------------------------------------------------------
class cmd_fatalerror(packet):
	def __init__(self, errorstr):
		self.errorstr = errorstr

	@staticmethod
	def validate(pkt, protocol):
		if not isinstance(pkt.errorstr, str):
			raise NetworkException("Invalid datatype: errorstr")


SafeUnpickler.add('common', cmd_fatalerror)


#-------------------------------------------------------------------------------
def unserialize(data, validate=False, protocol=0):
	mypacket = SafeUnpickler.loads(data)
	if validate:
		if not inspect.isfunction(mypacket.validate):
			raise NetworkException("Attempt to override packet.validate()")
		if mypacket.__class__.maxpacketsize > 0 and len(data) > mypacket.__class__.maxpacketsize:
			raise PacketTooLarge("packet={}, length={:d})".format(mypacket.__class__.__name__, len(data)))
		mypacket.__class__.validate(mypacket, protocol)
	return mypacket

#-------------------------------------------------------------------------------


import horizons.network.packets.client
import horizons.network.packets.server
