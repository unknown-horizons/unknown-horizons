#!/bin/bash

# =============================================================================
# Tool: create_pot.sh
#
# Regenerates the interface and multiplayer-server POT templates. It extracts
# strings from GUI XML, object YAML, Python source and SQL data, merges them
# into po/uh/unknown-horizons.pot and builds po/uh-server from the network
# package. It is the entry point for every template update.
#
# Steps:
#   1. Enter the repository root and verify tools and SQLAlchemy.
#   2. Regenerate the XML helper module.
#   3. Extract XML strings with itstool into the interface template.
#   4. Add the desktop entry strings.
#   5. Regenerate YAML strings and extract Python/SQL strings with xgettext.
#   6. Strip itstool notes and reset the template if nothing changed.
#   7. Generate the server template from the network package.
# =============================================================================

# == I18N CHEATSHEET ==
#
# * To translate a string 'New string' in python, use _('New string').
#
# * Formatting placeholders: use 'num: {amount}' instead of 'num: %s'.
#
# * To test the current translations from Weblate in-game, follow this guide:
# http://github.com/unknown-horizons/unknown-horizons/wiki/Interface-translation
#
# * Hints about translation maintenance:
# https://github.com/unknown-horizons/unknown-horizons/wiki/Translations
#
# * 'i18n' is short for 'internationalization': i + 18 letters + n.
#   See  http://en.wikipedia.org/wiki/i18n  for more info.
#
###############################################################################
#
# Create pot files for the Weblate subprojects "Interface" (`uh/uh/`) and
# "MP-Server" (`uh/uh-server/`).
# Update strings extracted from xml, yaml and sql files.
#
# You may want to run  development/translation/update_translations.py  afterwards to
# update all translation files against those new templates.

set -e

# [1] Enter the repository root and verify tools and SQLAlchemy.
# script assumes working dir to be our base directory
cd "$(dirname "$0")"/../..

for tool in python3 itstool xgettext; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "create_pot.sh requires $tool." >&2
    exit 1
  fi
done

if ! python3 -c 'import sqlalchemy' >/dev/null 2>&1; then
  echo "create_pot.sh requires SQLAlchemy." >&2
  echo "Run 'uv sync --group translation' or use 'uv run --group translation development/translation/create_pot.sh'." >&2
  exit 1
fi

VERSION=$(python3 -c 'from horizons.constants import VERSION;print("%s" % VERSION.RELEASE_VERSION)')

RESULT_FILE=po/uh/unknown-horizons.pot
RESULT_FILE_SERVER=po/uh-server/unknown-horizons-server.pot
XML_PY_FILE=horizons/gui/translations.py
YAML_PY_FILE=horizons/i18n/objecttranslations.py
SQL_POT_FILE=po/sqltranslations.pot

strip_itstool()
{
  # Remove lines containing comments like these ones:
  #. (itstool) path: Container/Label@text
  #. (itstool) comment: Container/Label@text
  sed -i '/^#\. (itstool) /d' "$1"
  sed -i '/^#\. noi18n_\(help\)\?text$/d' "$1"
  # Now do more complicated magic that we need python's polib for:
  # Fixup extracted python {format} strings from xml files (add right flag)
  python3 << END
import re; FORMAT = re.compile(r'{.*}')
try:
  import polib
except ImportError:
  from horizons.ext import polib
# itstool emits empty msgid entries for empty XML text. Drop them as text
# before polib parses the file, otherwise polib mistakes them for the header.
from pathlib import Path
path = Path('$1')
blocks = path.read_text().split('\n\n')
def is_empty_entry(block):
  lines = [line for line in block.splitlines() if line and not line.startswith('#')]
  return lines[:2] == ['msgid ""', 'msgstr ""']
path.write_text('\n\n'.join([blocks[0]] + [b for b in blocks[1:] if not is_empty_entry(b)]))
po = polib.pofile('$1', wrapwidth=80)
po.metadata.update({
  'Project-Id-Version': 'Unknown Horizons $VERSION',
  'Report-Msgid-Bugs-To': 'team@unknown-horizons.org',
  'MIME-Version': '1.0',
  'Content-Type': 'text/plain; charset=UTF-8',
  'Content-Transfer-Encoding': '8bit',
})
for entry in [e for e in po if not e.obsolete]:
  if FORMAT.search(entry.msgid) and 'python-brace-format' not in entry.flags:
    entry.flags.append(u'python-brace-format')
po.save('$1')
END
}

reset_if_empty()
{
  # Ignore the volatile POT-Creation-Date: if nothing else changed, reset the
  # file to the committed version so the CI staleness check stays green.
  if diff -q \
      <(git show HEAD:"$1" | grep -v '^"POT-Creation-Date:') \
      <(grep -v '^"POT-Creation-Date:' "$1") > /dev/null; then
    echo "  -> No content changes in $1, resetting to previous state."
    git checkout -- "$1"
  fi
}

# [2] Regenerate the XML helper module.
# XML files
python3 development/translation/extract_strings_from_xml.py "$XML_PY_FILE"
echo "   * Regenerated xml translation file at $XML_PY_FILE."

# [3] Extract XML strings with itstool into the interface template.
find content/gui/xml/editor content/gui/xml/ingame content/gui/xml/mainmenu -name "*.xml" -print0 \
  | LC_ALL=C sort -z \
  | xargs -0 itstool -i development/translation/its-rule-pychan.xml \
          -i development/translation/its-rule-uh.xml \
          -o "$RESULT_FILE"
echo "   * Wrote xml translation template to $RESULT_FILE."
strip_itstool "$RESULT_FILE"

# [4] Add the desktop entry strings.
# Desktop entry
xgettext --language=Desktop --output="$RESULT_FILE" \
         --join-existing --omit-header --no-wrap \
         content/packages/unknown-horizons.desktop.in
echo "   * Updated desktop entry strings in $RESULT_FILE."

# [5] Regenerate YAML strings and extract Python/SQL strings with xgettext.
# YAML files
python3 development/translation/extract_strings_from_objects.py "$YAML_PY_FILE"
echo "   * Regenerated yaml translation file at $YAML_PY_FILE."

echo "=> Creating UH gettext pot template file at $RESULT_FILE."

# Python files
(
  find . -mindepth 1 -maxdepth 1 -name \*.py && \
  find horizons \( -name \*.py ! -name "translations.py" \) \
) | xgettext --files-from=- --output="$RESULT_FILE" \
             --join-existing \
             --omit-header \
             --from-code=UTF-8 --add-comments \
             --no-wrap --sort-by-file \
             --copyright-holder='The Unknown Horizons Team' \
             --package-name='Unknown Horizons' \
             --package-version="$VERSION" \
             --msgid-bugs-address='team@unknown-horizons.org' \
             --keyword=NT:1,2 \
             --keyword=LazyT \
             --keyword=T

# SQL files
python3 development/translation/extract_strings_from_sqlite.py > "$SQL_POT_FILE"
echo "   * Regenerated sql translation file at $SQL_POT_FILE."
# Merge with python+xml file RESULT_FILE, do not update header
xgettext --output="$RESULT_FILE" \
         --join-existing \
         --omit-header \
         "$SQL_POT_FILE"
rm -f "$SQL_POT_FILE"

# [6] Strip itstool notes and reset the template if nothing changed.
# Some make-up
reset_if_empty "$RESULT_FILE"


# [7] Generate the server template from the network package.
# generate translation file for server
# empty --keyword disables all known keywords
echo "=> Creating UH Server gettext pot template file at $RESULT_FILE_SERVER."
(
  find horizons/network -iname \*.py
) | xgettext --files-from=- --output="$RESULT_FILE_SERVER" \
             --from-code=UTF-8 --add-comments \
             --no-wrap --sort-by-file \
             --copyright-holder='The Unknown Horizons Team' \
             --package-name='Unknown Horizons Server' \
             --package-version="$VERSION" \
             --msgid-bugs-address='team@unknown-horizons.org' \
             --keyword \
             --keyword=S_:2 \
             --keyword=SN_:2,3 \
             --keyword=__
reset_if_empty "$RESULT_FILE_SERVER"
