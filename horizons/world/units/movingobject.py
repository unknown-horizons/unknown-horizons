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
# ###################################################

import logging
import math
import time
import weakref
from typing import TYPE_CHECKING, Type

from fife import fife

import horizons.globals
from horizons.component.componentholder import ComponentHolder
from horizons.constants import GAME_SPEED
from horizons.scheduler import Scheduler
from horizons.util.pathfinding import PathBlockedError
from horizons.util.python.weakmethodlist import WeakMethodList
from horizons.util.shapes import Point
from horizons.world.concreteobject import ConcreteObject
from horizons.world.units import UnitClass
from horizons.world.units.unitexeptions import MoveNotPossible

if TYPE_CHECKING:
	from horizons.util.pathfinding.pather import AbstractPather


def _interpolation_fraction(start_tick, duration_ticks, cur_tick, tick_next_time,
                            now, ticks_per_second):
	"""Return how far the current model step has progressed in [0, 1].

	Returns None while the game is paused (no next tick) or when the step has
	no duration, so the caller can hold the last drawn position.
	"""
	if duration_ticks <= 0:
		return 1.0
	if tick_next_time is None or ticks_per_second <= 0:
		return None
	# Timer semantics: the next tick (cur_tick + 1) runs at tick_next_time.
	fractional_tick = (cur_tick + 1) - (tick_next_time - now) * ticks_per_second
	fraction = (fractional_tick - start_tick) / float(duration_ticks)
	return min(1.0, max(0.0, fraction))


def _interpolate_position(start, end, fraction):
	fraction = min(1.0, max(0.0, fraction))
	return (
		start[0] + (end[0] - start[0]) * fraction,
		start[1] + (end[1] - start[1]) * fraction,
	)


def _is_teleport(last_position, position):
	return max(abs(last_position.x - position.x), abs(last_position.y - position.y)) > 1


def _clamp_fraction(previous, current):
	"""Keep the visual fraction from jumping backwards (e.g. on a speed change)."""
	if previous is None:
		return current
	return max(previous, current)


_VISUAL_UNITS = weakref.WeakSet()


def _update_visual_units():
	for unit in list(_VISUAL_UNITS):
		unit._update_visual_position()


class MovingObject(ComponentHolder, ConcreteObject):
	"""This class provides moving functionality and is to be inherited by Unit.
	Its purpose is to provide a cleaner division of the code.

	It provides:
	*attributes:
	- position, last_position: Point
	- path: Pather

	*moving methods:
	- move
	- stop
	- add_move_callback

	*getters/checkers:
	- check_move
	- get_move_target
	- is_moving
	"""
	movable = True

	log = logging.getLogger("world.units")

	# overwrite this with a descendant of AbstractPather
	pather_class = None # type: Type[AbstractPather]

	def __init__(self, x, y, **kwargs):
		super().__init__(x=x, y=y, **kwargs)
		self.__init(x, y)

	def __init(self, x, y):
		self.position = Point(x, y)
		self.last_position = Point(x, y)
		self._next_target = Point(x, y)

		self.move_callbacks = WeakMethodList()
		self.blocked_callbacks = WeakMethodList()
		self._conditional_callbacks = {}

		self.__is_moving = False

		self.path = self.pather_class(self, session=self.session)

		self._visual_from = None
		self._visual_to = None
		self._visual_start_tick = 0
		self._visual_duration = None
		self._visual_location = None
		self._visual_direction = None
		self._visual_last_fraction = None

	def check_move(self, destination):
		"""Tries to find a path to destination
		@param destination: destination supported by pathfinding
		@return: object that can be used in boolean expressions (the path in case there is one)
		"""
		return self.path.calc_path(destination, check_only=True)

	def is_moving(self):
		"""Returns whether unit is currently moving"""
		return self.__is_moving

	def stop(self, callback=None):
		"""Stops a unit with currently no possibility to continue the movement.
		The unit actually stops moving when current move (to the next coord) is finished.
		@param callback: a parameter supported by WeakMethodList. is executed immediately if unit isn't moving
		"""
		if not self.is_moving():
			WeakMethodList(callback).execute()
			return
		self.move_callbacks = WeakMethodList(callback)
		self.path.end_move()

	def _setup_move(self, action='move'):
		"""Executes necessary steps to begin a movement. Currently only the action is set."""
		# try a number of actions and use first existent one
		for action_iter in (action, 'move', self._action):
			if self.has_action(action_iter):
				self._move_action = action_iter
				return
		# this case shouldn't happen, but no other action might be available (e.g. ships)
		self._move_action = 'idle'

	def move(self, destination, callback=None, destination_in_building=False, action='move',
	         blocked_callback=None, path=None):
		"""Moves unit to destination
		@param destination: Point or Rect
		@param callback: a parameter supported by WeakMethodList. Gets called when unit arrives.
		@param action: action as string to use for movement
		@param blocked_callback: a parameter supported by WeakMethodList. Gets called when unit gets blocked.
		@param path: a precalculated path (return value of FindPath()())
		"""
		if not path:
			# calculate the path
			move_possible = self.path.calc_path(destination, destination_in_building)

			self.log.debug("%s: move to %s; possible: %s; is_moving: %s", self,
			               destination, move_possible, self.is_moving())

			if not move_possible:
				raise MoveNotPossible
		else:
			self.path.move_on_path(path, destination_in_building=destination_in_building)

		self.move_callbacks = WeakMethodList(callback)
		self.blocked_callbacks = WeakMethodList(blocked_callback)
		self._conditional_callbacks = {}
		self._setup_move(action)

		# start moving by regular ticking (only if next tick isn't scheduled)
		if not self.is_moving():
			self.__is_moving = True
			# start moving in 1 tick
			# this assures that a movement takes at least 1 tick, which is sometimes subtly
			# assumed e.g. in the collector code
			Scheduler().add_new_object(self._move_tick, self)

	def _movement_finished(self):
		self.log.debug("%s: movement finished. calling callbacks %s", self, self.move_callbacks)
		self._next_target = self.position
		self.__is_moving = False
		self.move_callbacks.execute()

	def _move_tick(self, resume=False):
		"""Called by the scheduler, moves the unit one step for this tick.
		"""
		assert self._next_target is not None

		if resume:
			self.__is_moving = True
		else:
			#self.log.debug("%s move tick from %s to %s", self, self.last_position, self._next_target)
			self.last_position = self.position
			self.position = self._next_target
			self._changed()
			if _is_teleport(self.last_position, self.position):
				# snap, and cancel any interpolation still animating the jump
				self._set_fife_position(self.position.x, self.position.y)
				self._visual_duration = None
				_VISUAL_UNITS.discard(self)

		# try to get next step, handle a blocked path
		while self._next_target == self.position:
			try:
				self._next_target = self.path.get_next_step()
			except PathBlockedError:
				# if we are trying to resume and it isn't possible then we need to raise it again
				if resume:
					raise

				self.log.debug("path is blocked")
				self.log.debug("owner: %s", self.owner)
				self.__is_moving = False
				self._next_target = self.position
				if self.blocked_callbacks:
					self.log.debug('PATH FOR UNIT %s is blocked. Calling blocked_callback', self)
					self.blocked_callbacks.execute()
				else:
					# generic solution: retry in 2 secs
					self.log.debug('PATH FOR UNIT %s is blocked. Retry in 2 secs', self)
					# technically, the ship doesn't move, but it is in the process of moving,
					# as it will continue soon in general. Needed in border cases for add_move_callback
					self.__is_moving = True
					Scheduler().add_new_object(self._move_tick, self,
					                           GAME_SPEED.TICKS_PER_SECOND * 2)
				self.log.debug("Unit %s: path is blocked, no way around", self)
				return

		if self._next_target is None:
			self._movement_finished()
			return
		else:
			self.__is_moving = True

		#setup movement
		move_time = self.get_unit_velocity()
		diagonal = self._next_target.x != self.position.x and self._next_target.y != self.position.y
		UnitClass.ensure_action_loaded(self._action_set_id, self._move_action) # lazy load move action

		self._start_visual_step(move_time[int(diagonal)])
		self._update_move_facing()

		#self.log.debug("%s registering move tick in %s ticks", self, move_time[int(diagonal)])
		Scheduler().add_new_object(self._move_tick, self, move_time[int(diagonal)])

		# check if a conditional callback becomes true
		for cond in list(self._conditional_callbacks.keys()): # iterate of copy of keys to be able to delete
			if cond():
				# start callback when this function is done
				Scheduler().add_new_object(self._conditional_callbacks[cond], self)
				del self._conditional_callbacks[cond]

	def _start_visual_step(self, duration_ticks):
		# a non-adjacent model jump (teleport) must not be animated across the map
		if _is_teleport(self.last_position, self.position):
			self._set_fife_position(self.position.x, self.position.y)
		self._visual_from = (self.position.x, self.position.y)
		self._visual_to = (self._next_target.x, self._next_target.y)
		self._visual_start_tick = Scheduler().cur_tick
		self._visual_duration = duration_ticks
		self._visual_last_fraction = 0.0
		_VISUAL_UNITS.add(self)
		if _update_visual_units not in horizons.globals.fife.pump:
			horizons.globals.fife.pump.append(_update_visual_units)

	def _update_visual_position(self):
		if self._instance is None or self._visual_duration is None:
			_VISUAL_UNITS.discard(self)
			return
		timer = self.session.timer
		fraction = _interpolation_fraction(
			self._visual_start_tick, self._visual_duration, Scheduler().cur_tick,
			timer.tick_next_time, time.time(), timer.ticks_per_second)
		if fraction is None:
			return
		fraction = _clamp_fraction(self._visual_last_fraction, fraction)
		self._visual_last_fraction = fraction
		x, y = _interpolate_position(self._visual_from, self._visual_to, fraction)
		self._set_fife_position(x, y)
		if fraction >= 1.0:
			_VISUAL_UNITS.discard(self)
			self._visual_duration = None

	def _set_fife_position(self, x, y):
		if self._visual_location is None:
			self._visual_location = fife.Location(self._instance.getLocationRef().getLayer())
		self._visual_location.setExactLayerCoordinates(fife.ExactModelCoordinate(x, y, 0))
		# setLocation keeps the instance tree / cell cache in sync
		self._instance.setLocation(self._visual_location)

	def _get_step_rotation(self):
		dx = self._next_target.x - self.position.x
		dy = self._next_target.y - self.position.y
		if dx == 0 and dy == 0:
			return None
		return int(round(math.degrees(math.atan2(-dy, dx)))) % 360

	def _update_move_facing(self):
		rotation = self._get_step_rotation()
		if rotation is None:
			return
		direction = (self._next_target.x - self.position.x,
		             self._next_target.y - self.position.y)
		if direction != self._visual_direction:
			self.act(self._move_action)
			self._visual_direction = direction
		else:
			self.act(self._move_action, force_restart=False)
		self._instance.setRotation(rotation)

	def teleport(self, destination, callback=None, destination_in_building=False):
		"""Like move, but nearly instantaneous"""
		if hasattr(destination, "position"):
			destination_coord = destination.position.center.to_tuple()
		else:
			destination_coord = destination
		self.move(destination, callback=callback, destination_in_building=destination_in_building, path=[destination_coord])

	def add_move_callback(self, callback):
		"""Registers callback to be executed when movement of unit finishes.
		This has no effect if the unit isn't moving."""
		if self.is_moving():
			self.move_callbacks.append(callback)

	def add_blocked_callback(self, blocked_callback):
		"""Registers callback to be executed when movement of the unit gets blocked."""
		self.blocked_callbacks.append(blocked_callback)

	def add_conditional_callback(self, condition, callback):
		"""Adds a callback, that gets called, if, at any time of the movement, the condition becomes
		True. The condition is checked every move_tick. After calling the callback, it is removed."""
		assert callable(condition)
		assert callable(callback)
		self._conditional_callbacks[condition] = callback

	def get_unit_velocity(self):
		"""Returns the number of ticks that it takes to do a straight (i.e. vertical or horizontal)
		or diagonal movement as a tuple in this order.
		@return: (int, int)
		"""
		tile = self.session.world.get_tile(self.position)
		if self.id in tile.velocity:
			return tile.velocity[self.id]
		else:
			return (12, 17) # standard values

	def get_move_target(self):
		return self.path.get_move_target()

	def save(self, db):
		super().save(db)
		# NOTE: _move_action is currently not yet saved and neither is blocked_callback.
		self.path.save(db, self.worldid)

	def load(self, db, worldid):
		super().load(db, worldid)
		x, y = db("SELECT x, y FROM unit WHERE rowid = ?", worldid)[0]
		self.__init(x, y)
		path_loaded = self.path.load(db, worldid)
		if path_loaded:
			self.__is_moving = True
			self._setup_move()
			Scheduler().add_new_object(self._move_tick, self, run_in=0)
