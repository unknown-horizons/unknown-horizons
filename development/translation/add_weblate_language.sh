#!/bin/bash

# =============================================================================
# Tool: add_weblate_language.sh
#
# Scaffolds all PO files for a new language in the Weblate project: interface,
# multiplayer server, voices, glossary and every scenario. It stages only the
# files it creates and commits them with a language-specific message.
#
# Steps:
#   1. Locate the PO directory and enter it.
#   2. Define a helper that creates a PO file from a template and stages it.
#   3. Create the domain PO files (interface, server, voices, glossary).
#   4. Create one PO file per scenario template.
#   5. Commit only the created files.
# =============================================================================

set -e

if [[ "$#" -ne 1 ]]; then
	echo "Usage: $0 locale_code  (e.g. fi)"
	exit 1
fi

# [1] Locate the PO directory and enter it.
PO_DIR=po/
while ! [ -d "${PO_DIR}" ]; do
	PO_DIR="../${PO_DIR}"
done

cd "${PO_DIR}" || exit

created_files=()

# [2] Create a PO file from a template and stage it.
create_po_from_pot(){
	l="${1}"
	f="${2}"
	o="${3}"
	msginit --locale "${l}" --input "${f}" --no-translator --output-file "${o}"
	git add "${o}"
	created_files+=("${o}")
}

# [3] Create the domain PO files.
create_po_from_pot "${1}" "uh/unknown-horizons.pot" "uh/${1}.po"

create_po_from_pot "${1}" "uh-server/unknown-horizons-server.pot" "uh-server/${1}.po"

create_po_from_pot "${1}" "voices/unknown-horizons-voices.pot" "voices/${1}.po"

create_po_from_pot "${1}" "terminology/terminology.pot" "terminology/${1}.po"

# [4] Create one PO file per scenario template.
mkdir -p "scenarios/${1}/"
for s in scenarios/templates/*.pot; do
	o="scenarios/${1}/"$(basename "${s}")
	o="${o%t}"
	create_po_from_pot "${1}" "${s}" "${o}"
done

# [5] Commit only the created files.
if git diff --cached --quiet -- "${created_files[@]}"; then
	echo "No translation file changes to commit."
else
	# Commit only the files created above, not unrelated staged changes.
	git commit -m "Add $1 translation files" -- "${created_files[@]}"
fi

echo "Remember to add the respective horizons.constants LANGUAGENAMES entries!"
