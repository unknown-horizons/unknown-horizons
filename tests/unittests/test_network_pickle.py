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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA

import os
import pickle
from types import SimpleNamespace

import pytest

import horizons.command.building  # noqa: F401 (registers commands in the whitelist)
from horizons.command.unit import Act
from horizons.manager import CommandPacket
from horizons.network import packets
from horizons.network.common import ErrorType, Game
from horizons.network.packets import SafeUnpickler, client, server, unserialize


class Evil:
	def __reduce__(self):
		return (os.getcwd, ())


@pytest.fixture(params=['client', 'server'])
def receive_from(request, monkeypatch):
	monkeypatch.setattr(packets, 'PICKLE_RECIEVE_FROM', request.param)
	return request.param


def test_disallowed_module_is_rejected(receive_from):
	with pytest.raises(pickle.UnpicklingError):
		unserialize(pickle.dumps(Evil(), packets.PICKLE_PROTOCOL))


def test_disallowed_class_in_allowed_module_is_rejected(receive_from):
	# module is whitelisted, class is not
	data = pickle.dumps(packets.packet(), packets.PICKLE_PROTOCOL)
	with pytest.raises(pickle.UnpicklingError):
		unserialize(data)


def test_arbitrary_getattr_is_rejected(receive_from):
	class GetAttr:
		def __reduce__(self):
			return (getattr, (Game, '__init__'))

	with pytest.raises(pickle.UnpicklingError):
		unserialize(pickle.dumps(GetAttr(), packets.PICKLE_PROTOCOL))


def _roundtrip(pkt, origin, monkeypatch):
	monkeypatch.setattr(packets, 'PICKLE_RECIEVE_FROM', origin)
	return unserialize(pkt.serialize())


def test_client_packets_roundtrip(monkeypatch):
	pkts = [
		client.cmd_creategame('1.0', 'cid', 'name', 1, 'game', 'map', 2),
		client.cmd_listgames('1.0'),
		client.cmd_joingame('uuid', '1.0', 'cid', 'name', 1),
		client.cmd_leavegame(),
		client.cmd_chatmsg('hi'),
		client.cmd_changename('n'),
		client.cmd_changecolor(2),
		client.cmd_preparedgame(),
		client.cmd_toggleready(),
		client.cmd_kickplayer(3),
		client.cmd_sessionprops({'a': 1}),
		client.cmd_mapdata(b'data'),
		packets.cmd_ok(),
		packets.cmd_error('e', ErrorType.TerminateGame),
		packets.cmd_fatalerror('f'),
	]
	for pkt in pkts:
		result = _roundtrip(pkt, 'client', monkeypatch)
		assert type(result) is type(pkt)
		assert result.__dict__ == pkt.__dict__


def test_server_packets_roundtrip(monkeypatch):
	game = object.__new__(Game)
	game.__dict__.update(uuid='u', mapname='m', maphash='', maxplayers=2, name='g',
		password='', players=[], playercnt=0, state=Game.State(Game.State.Open))
	game.creator = SimpleNamespace(name='c', version='1.0', protocol=1)
	pkts = [
		server.cmd_session('sid', {}),
		server.cmd_chatmsg('p', 'hi'),
		server.cmd_preparegame(),
		server.cmd_startgame(),
		server.cmd_kickplayer(None),
		packets.cmd_ok(),
		packets.cmd_error('e', ErrorType.TerminateGame),
		client.game_data(b'raw'),
		server.data_gamestate(game),
	]
	for pkt in pkts:
		result = _roundtrip(pkt, 'server', monkeypatch)
		assert type(result) is type(pkt)


def test_nested_class_and_builtin_set_roundtrip(monkeypatch):
	# protocol 2 pickles nested classes through builtins.getattr and sets through
	# __builtin__.set
	monkeypatch.setattr(packets, 'PICKLE_RECIEVE_FROM', 'server')
	state = unserialize(pickle.dumps(Game.State(Game.State.Running), packets.PICKLE_PROTOCOL))
	assert isinstance(state, Game.State)
	assert state.state == Game.State.Running
	SafeUnpickler.add('server', set)
	assert unserialize(pickle.dumps({1, 2}, packets.PICKLE_PROTOCOL)) == {1, 2}


def test_command_packet_roundtrip(monkeypatch):
	monkeypatch.setattr(packets, 'PICKLE_RECIEVE_FROM', 'server')
	cmd = Act.__new__(Act)
	cmd.__dict__.update(unit_id=1, x=2, y=3)
	pkt = CommandPacket(5, 1, [cmd])
	result = unserialize(pickle.dumps(pkt, packets.PICKLE_PROTOCOL))
	assert result.tick == 5
	assert isinstance(result.commandlist[0], Act)
	assert result.commandlist[0].__dict__ == cmd.__dict__
