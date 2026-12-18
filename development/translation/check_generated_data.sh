#!/bin/bash

# =============================================================================
# Tool: check_generated_data.sh
#
# Regenerates the translation templates and the generated Python lookup tables,
# then fails if the result differs from the committed files. It is the CI gate
# that tells developers to run create_pot.sh and commit the refreshed data.
#
# Steps:
#   1. Enter the repository root.
#   2. Regenerate the translation data with create_pot.sh.
#   3. Collect the generated files that changed.
#   4. Print the diff summary and fail if anything changed.
# =============================================================================

set -euo pipefail

# [1] Enter the repository root.
cd "$(dirname "$0")"/../..

GENERATED_FILES=(
	horizons/gui/translations.py
	horizons/i18n/objecttranslations.py
	po/uh/unknown-horizons.pot
	po/uh-server/unknown-horizons-server.pot
)

# [2] Regenerate the translation data with create_pot.sh.
bash development/translation/create_pot.sh

# [3] Collect the generated files that changed.
mapfile -t changed < <(git diff --name-only -- "${GENERATED_FILES[@]}")

# [4] Print the diff summary and fail if anything changed.
if [ "${#changed[@]}" -ne 0 ]; then
	echo "::error title=Stale translation data::Translation sources changed without committing the regenerated files. Run development/translation/create_pot.sh and commit the result."
	git diff --stat -- "${changed[@]}"
	diff_file="${RUNNER_TEMP:-/tmp}/translation-data.diff"
	git diff -- "${changed[@]}" > "$diff_file" || true
	echo "Full diff written to $diff_file"
	exit 1
fi

echo "Translation data is up to date."
