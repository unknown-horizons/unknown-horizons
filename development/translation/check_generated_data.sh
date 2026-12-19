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
#   3. Compare Python outputs byte-wise and POT files semantically.
#   4. Write the diff and fail if anything changed.
# =============================================================================

set -euo pipefail

# [1] Enter the repository root.
cd "$(dirname "$0")"/../..

PYTHON_FILES=(
	horizons/gui/translations.py
	horizons/i18n/objecttranslations.py
)
POT_FILES=(
	po/uh/unknown-horizons.pot
	po/uh-server/unknown-horizons-server.pot
)

# [2] Regenerate the translation data with create_pot.sh.
bash development/translation/create_pot.sh

# [3] Compare Python outputs byte-wise and POT files semantically.
# POT files are compared without header, entry order or source locations, so
# gettext/itstool version differences (wrapping, version string, date) do not
# fail the gate while added, removed or changed strings still do.
normalize_pot() {
	# Drop the header (first entry, up to the first blank line), obsolete
	# entries, entry order and source locations.
	msgattrib --no-obsolete - | msgcat --sort-output --no-location - | sed '1,/^$/d'
}

diff_file="${RUNNER_TEMP:-/tmp}/translation-data.diff"
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT
: > "$diff_file"
changed=()

for file in "${PYTHON_FILES[@]}"; do
	if ! git diff --quiet -- "$file"; then
		changed+=("$file")
		git diff -- "$file" >> "$diff_file" || true
	fi
done

for file in "${POT_FILES[@]}"; do
	committed="$tmp_dir/committed.pot"
	regenerated="$tmp_dir/regenerated.pot"
	git show HEAD:"$file" | normalize_pot > "$committed"
	normalize_pot < "$file" > "$regenerated"
	if ! diff -q "$committed" "$regenerated" > /dev/null; then
		changed+=("$file")
		{
			echo "--- a/$file (normalized)"
			echo "+++ b/$file (normalized)"
			diff -u "$committed" "$regenerated" || true
		} >> "$diff_file"
	fi
done

# [4] Write the diff and fail if anything changed.
if [ "${#changed[@]}" -ne 0 ]; then
	echo "::error title=Stale translation data::Translation sources changed without committing the regenerated files. Run development/translation/create_pot.sh and commit the result."
	printf '  changed: %s\n' "${changed[@]}"
	echo "Full diff written to $diff_file"
	sed -n '1,80p' "$diff_file"
	exit 1
fi

echo "Translation data is up to date."
