REM =============================================================================
REM Tool: compile_langs.bat
REM
REM Windows entry point for compiling the interface translations. It puts the
REM bundled GNU gettext tools on PATH and forwards to the Python compiler in the
REM same directory.
REM
REM Steps:
REM   1. Add the gettext binary directory to PATH.
REM   2. Run the Python compiler next to this script.
REM =============================================================================

REM [1] Make msgfmt available on Windows.
path %ProgramFiles(x86)%\GNU\gettext\bin

REM [2] Compile all interface PO files.
python "%~dp0compile_translation_win.py"
