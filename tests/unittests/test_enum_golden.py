import importlib
import operator

import pytest

# Golden member -> integer index table, generated from the legacy
# horizons.ext.enum implementation before the migration.
# These integers are persisted in savegames: never reorder or renumber.
ENUM_INDEX_GOLDEN = {
    ("horizons.constants", "PRODUCTION.STATES"): {'none': 0, 'waiting_for_res': 1, 'inventory_full': 2, 'producing': 3, 'paused': 4, 'done': 5},
    ("horizons.world.units.collectors.collector", "Collector.states"): {'idle': 0, 'moving_to_target': 1, 'working': 2, 'moving_home': 3, 'waiting_for_animal_to_stop': 4, 'waiting_for_herder': 5, 'no_job_walking_randomly': 6, 'no_job_waiting': 7, 'decommissioned': 8},
    ("horizons.world.units.collectors.collector", "JobList.order_by"): {'rating': 0, 'amount': 1, 'random': 2, 'fewest_available': 3, 'fewest_available_and_distance': 4, 'for_storage_collector': 5, 'distance': 6},
    ("horizons.ai.generic", "GenericAI.shipStates"): {'idle': 0, 'moving_random': 1},
    ("horizons.gui.keylisteners.keyconfig", "KeyConfig._Actions"): {'LEFT': 0, 'RIGHT': 1, 'UP': 2, 'DOWN': 3, 'ROTATE_LEFT': 4, 'ROTATE_RIGHT': 5, 'SPEED_UP': 6, 'SPEED_DOWN': 7, 'PAUSE': 8, 'ZOOM_IN': 9, 'ZOOM_OUT': 10, 'BUILD_TOOL': 11, 'DESTROY_TOOL': 12, 'ROAD_TOOL': 13, 'PIPETTE': 14, 'PLAYERS_OVERVIEW': 15, 'SETTLEMENTS_OVERVIEW': 16, 'SHIPS_OVERVIEW': 17, 'LOGBOOK': 18, 'CHAT': 19, 'QUICKSAVE': 20, 'QUICKLOAD': 21, 'ESCAPE': 22, 'TRANSLUCENCY': 23, 'TILE_OWNER_HIGHLIGHT': 24, 'HEALTH_BAR': 25, 'SHOW_SELECTED': 26, 'REMOVE_SELECTED': 27, 'HELP': 28, 'SCREENSHOT': 29, 'DEBUG': 30, 'CONSOLE': 31, 'GRID': 32, 'COORD_TOOLTIP': 33},
    ("horizons.gui.tabs.buildtabs", "BuildTab.unlocking_strategies"): {'tab_per_tier': 0, 'single_per_tier': 1},
    ("horizons.ai.aiplayer.mission.foundsettlement", "FoundSettlement.missionStates"): {'created': 0, 'moving': 1},
    ("horizons.ai.aiplayer.mission.specialdomestictrade", "SpecialDomesticTrade.missionStates"): {'created': 0, 'moving_to_source_settlement': 1, 'moving_to_destination_settlement': 2},
    ("horizons.ai.aiplayer.mission.domestictrade", "DomesticTrade.missionStates"): {'created': 0, 'moving_to_source_warehouse': 1, 'moving_to_destination_warehouse': 2},
    ("horizons.ai.aiplayer.mission.preparefoundationship", "PrepareFoundationShip.missionStates"): {'created': 0, 'moving': 1},
    ("horizons.ai.aiplayer.strategy.mission", "FleetMission.missionStates"): {'created': 0, 'fleeing_home': 1},
    ("horizons.ai.aiplayer.mission.internationaltrade", "InternationalTrade.missionStates"): {'created': 0, 'moving_to_my_settlement': 1, 'moving_to_other_settlement': 2, 'returning_to_my_settlement': 3},
    ("horizons.ai.aiplayer.combat.fleet", "Fleet.shipStates"): {'idle': 0, 'moving': 1, 'blocked': 2, 'reached': 3},
    ("horizons.ai.aiplayer.combat.fleet", "Fleet.fleetStates"): {'idle': 0, 'moving': 1},
    ("horizons.ai.aiplayer.behavior", "BehaviorManager.action_types"): {'offensive': 0, 'defensive': 1, 'idle': 2},
    ("horizons.ai.aiplayer.behavior", "BehaviorManager.strategy_types"): {'offensive': 0, 'idle': 1, 'diplomatic': 2},
    ("horizons.ai.aiplayer.combat.combatmanager", "CombatManager.shipStates"): {'idle': 0, 'moving': 1},
    ("horizons.ai.aiplayer.behavior.behaviorcomponents", "BehaviorDiplomatic.actions"): {'wait': 0, 'war': 1, 'peace': 2, 'neutral': 3},
    ("horizons.ai.trader", "Trader.shipStates"): {'idle': 0, 'moving_random': 1, 'moving_to_warehouse': 2, 'reached_warehouse': 3},
    ("horizons.ai.pirate", "Pirate.shipStates"): {'idle': 0, 'moving_random': 1, 'on_a_mission': 2, 'chasing_ship': 3, 'going_home': 4},
    ("horizons.ai.aiplayer", "AIPlayer.shipStates"): {'idle': 0, 'moving_random': 1, 'on_a_mission': 2},
    ("horizons.ai.aiplayer.combat.combatmanager", "PirateCombatManager.shipStates"): {'idle': 0, 'moving': 1, 'chasing_ship': 2, 'going_home': 3},
    ("horizons.ai.aiplayer.strategy.mission.surpriseattack", "SurpriseAttack.missionStates"): {'created': 0, 'fleeing_home': 1, 'sailing_to_target': 2, 'in_combat': 3, 'breaking_diplomacy': 4, 'going_back': 5},
    ("horizons.ai.aiplayer.strategy.mission.scouting", "ScoutingMission.missionStates"): {'created': 0, 'fleeing_home': 1, 'sailing_to_target': 2, 'going_back': 3},
    ("horizons.ai.aiplayer.strategy.mission.pirateroutine", "PirateRoutine.missionStates"): {'created': 0, 'fleeing_home': 1, 'sailing_to_target': 2, 'chasing_ship': 3, 'going_home': 4},
    ("horizons.ai.aiplayer.strategy.mission.chaseshipsandattack", "ChaseShipsAndAttack.missionStates"): {'created': 0, 'fleeing_home': 1, 'sailing_to_target': 2, 'in_combat': 3},
}


def _member_name(member):
    return member.name if hasattr(member, "name") else member.key


def _position(member):
    return member.index if hasattr(member, "index") else member.value


@pytest.mark.parametrize(("module", "path"), ENUM_INDEX_GOLDEN)
def test_enum_member_indices_are_stable(module, path):
    enum = operator.attrgetter(path)(importlib.import_module(module))
    actual = {_member_name(member): _position(member) for member in enum}
    assert actual == ENUM_INDEX_GOLDEN[(module, path)]
