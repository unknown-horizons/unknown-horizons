#!/usr/bin/env python3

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

# =============================================================================
# Tool: compile_translation_win.py
#
# Compiles every interface PO file into a gettext MO file on Windows. It finds
# the repository root from its own path, verifies that po/uh exists and calls
# msgfmt for each language into content/lang/<locale>/LC_MESSAGES/.
#
# Steps:
#   1. Locate the repository root from the script path.
#   2. Verify that the interface PO directory exists.
#   3. Compile every PO file with msgfmt into content/lang.
#   4. Report completion.
# =============================================================================

import glob
import os

# [1] Locate the repository root from the script path.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# [2] Verify that the interface PO directory exists.
if not os.path.isdir(os.path.join(REPO_ROOT, 'po', 'uh')):
	print('The translations directory does not exist! Quitting..')
	quit()

os.chdir(REPO_ROOT)
files = glob.glob('po/uh/*.po')
# [3] Compile every PO file with msgfmt into content/lang.
for x in files:
	file = x.rpartition("\\")[2]
	dir = file[:-len('.po')]
	dir = os.path.join('content', 'lang', dir, 'LC_MESSAGES', '')
	if not os.path.isdir(dir):
		os.makedirs(dir)
	print('Generating translations for', file)
	command = 'msgfmt ' + x + ' -o ' + dir + 'unknown-horizons.mo'
	os.system(command)

# [4] Report completion.
print('\n== Completed generating translations ==\n')
