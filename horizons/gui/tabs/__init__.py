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

import sys

from .barrackstabs import (
	BarracksConfirmTab as BarracksConfirmTab,
	BarracksSelectTab as BarracksSelectTab,
	BarracksSwordmanTab as BarracksSwordmanTab,
	BarracksTab as BarracksTab,
)
from .barriertab import BarrierOverviewTab as BarrierOverviewTab
from .boatbuildertabs import (
	BoatbuilderConfirmTab as BoatbuilderConfirmTab,
	BoatbuilderFisherTab as BoatbuilderFisherTab,
	BoatbuilderTab as BoatbuilderTab,
	BoatbuilderTradeTab as BoatbuilderTradeTab,
	BoatbuilderWar1Tab as BoatbuilderWar1Tab,
	BoatbuilderWar2Tab as BoatbuilderWar2Tab,
	ProducerOverviewTabBase as ProducerOverviewTabBase,
	UnitbuilderTabBase as UnitbuilderTabBase,
)
from .buildingtabs import (
	ResourceDepositOverviewTab as ResourceDepositOverviewTab,
	SignalFireOverviewTab as SignalFireOverviewTab,
	TowerOverviewTab as TowerOverviewTab,
)
from .buildrelatedtab import BuildRelatedTab as BuildRelatedTab
from .buildtabs import BuildTab as BuildTab
from .buyselltab import BuySellTab as BuySellTab
from .diplomacytab import DiplomacyTab as DiplomacyTab
from .enemybuildingtabs import (
	EnemyBuildingOverviewTab as EnemyBuildingOverviewTab,
	EnemyWarehouseOverviewTab as EnemyWarehouseOverviewTab,
)
from .inventorytab import InventoryTab as InventoryTab
from .mainsquaretabs import (
	AccountTab as AccountTab,
	MainSquareCitizensTab as MainSquareCitizensTab,
	MainSquareMerchantsTab as MainSquareMerchantsTab,
	MainSquareOverviewTab as MainSquareOverviewTab,
	MainSquarePioneersTab as MainSquarePioneersTab,
	MainSquareSailorsTab as MainSquareSailorsTab,
	MainSquareSettlersTab as MainSquareSettlersTab,
)
from .overviewtab import (
	GenericOverviewTab as GenericOverviewTab,
	GroundUnitOverviewTab as GroundUnitOverviewTab,
	OverviewTab as OverviewTab,
)
from .productiontabs import (
	LumberjackOverviewTab as LumberjackOverviewTab,
	ProductionOverviewTab as ProductionOverviewTab,
	SmallProductionOverviewTab as SmallProductionOverviewTab,
)
from .residentialtabs import SettlerOverviewTab as SettlerOverviewTab
from .selectmultitab import SelectMultiTab as SelectMultiTab
from .shiptabs import (
	EnemyShipOverviewTab as EnemyShipOverviewTab,
	FightingShipOverviewTab as FightingShipOverviewTab,
	ShipOverviewTab as ShipOverviewTab,
	TraderShipOverviewTab as TraderShipOverviewTab,
	TradeShipOverviewTab as TradeShipOverviewTab,
)
from .tabwidget import TabWidget as TabWidget
from .tradetab import TradeTab as TradeTab


def resolve_tab(tabclass_name):
	"""Converts a string like 'DiplomacyTab' to the respective class DiplomacyTab."""
	return getattr(sys.modules[__name__], tabclass_name)
