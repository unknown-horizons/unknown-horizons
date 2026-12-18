# Translation tooling

Helpers for maintaining the gettext catalogs, glossary and scenario translations.
Most tools expect the repository root as the working directory.

| Tool | Description |
|---|---|
| `add_weblate_language.sh <locale>` | Creates and commits the PO files for a new language in every Weblate component (interface, server, voices, glossary, scenarios). |
| `check_generated_data.sh` | Regenerates the translation templates and lookup tables and fails if they differ from the committed files. Used by CI. |
| `check_glossary.py` | Audits the glossary: every language file must match the terminology template and every term must still occur in a translation template. `--check` for CI, `--prune` to drop unused terms and refresh the template. |
| `compare_string_lengths_in_pos.py <po> [min] [max]` | Flags PO entries whose translation length deviates strongly from the source string. |
| `compile_langs.bat` | Windows helper that puts gettext on `PATH` and runs `compile_translation_win.py`. |
| `compile_translation_win.py` | Compiles `po/uh/*.po` into `content/lang/<locale>/LC_MESSAGES/unknown-horizons.mo`. |
| `create_pot.sh` | Regenerates the interface and server POT templates from Python, XML, YAML and SQL sources. Requires `itstool`, `xgettext`, `python3` and SQLAlchemy. |
| `create_scenario_pot.sh <scenario>` | Extracts one scenario's strings into `po/scenarios/templates/<scenario>.pot`. |
| `extract_strings_from_objects.py <file>` | Generates `horizons/i18n/objecttranslations.py` from the object YAML definitions. |
| `extract_strings_from_sqlite.py` | Prints translatable strings from the SQLite game data as a POT fragment. |
| `extract_strings_from_xml.py <file>` | Generates `horizons/gui/translations.py` from the GUI XML files. |
| `its-rule-pychan.xml` | itstool rule describing which pychan XML attributes are translatable. |
| `its-rule-uh.xml` | itstool rule for Unknown Horizons specific XML attributes (`noi18n`, help text). |
| `translate_scenario.py` | Turns scenario PO files into translated scenario YAML files and compiled MO files. |
| `translation_stats.py` | Builds `content/lang/stats.json` with per-domain and combined translation coverage. |
| `update_translations.py` | Runs `msgmerge` for interface, server, glossary, scenario and voice PO files and prints new translator credits. |
