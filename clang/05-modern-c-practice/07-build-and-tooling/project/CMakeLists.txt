cmake_minimum_required(VERSION 3.20)
project(textstat LANGUAGES C)

# TODO(1): Set the project VERSION to 1.2.0. Use C standard 23 with no extensions and turn on
#   CMAKE_EXPORT_COMPILE_COMMANDS. Add the option TEXTSTAT_SANITIZE (OFF). Call
#   include(GNUInstallDirs) and enable_testing(). Create the INTERFACE library ts_options with
#   -Wall -Wextra -Wpedantic -g, and the sanitizer flags (address,undefined) when the option is ON.

# TODO(2): Use configure_file to turn src/ts_version.h.in into generated/ts_version.h in the build
#   directory. Create the STATIC library target textstat from src/ts.c. Its public include
#   directory is include/ (build interface) and the install include dir (install interface).
#   src/ and the generated directory are private. Link ts_options privately.

# TODO(3): Create the SHARED library textstat_shared from the same source. Set OUTPUT_NAME
#   textstat, hidden C visibility, VERSION and SOVERSION from the project version, and
#   define TS_BUILD_SHARED privately.

# TODO(4): Create the executable tsstat from src/main.c, linked to textstat.

# TODO(5): Create the executable ts_unit from tests/test_main.c (include dir tests/).
#   Register the ctest tests: unit (runs ts_unit), cli_words (runs tsstat on data/sample.txt and
#   needs the output "lines=3 words=11 bytes=56": use PASS_REGULAR_EXPRESSION),
#   compile_commands (runs tests/check_compile_commands.sh with the build dir),
#   symbols (runs tests/check_symbols.sh with $<TARGET_FILE:textstat_shared>).

# TODO(6): Generate textstat.pc from textstat.pc.in with configure_file @ONLY. Install the targets
#   (RUNTIME, LIBRARY, ARCHIVE to the GNUInstallDirs folders), the header into include/textstat,
#   and textstat.pc into lib/pkgconfig. Register the test install that runs
#   tests/check_install.sh with the build dir.
