# Build Systems and Tooling for C Projects

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23; CMake 3.31.6 (tested); CMake 4.x documentation (latest docs list 4.5.1); gcc 14.2; clang 19.1.7; clang-format 19; clang-tidy 19; cppcheck (system version)

## What you will build

You get a small C project named `textstat`. It has a library, a command-line program, and tests. The project builds with a hand-written `legacy.mk`. You convert the project to CMake.

The new build has these parts:

- a static library and a shared library, with hidden symbols,
- a version header made by `configure_file`,
- a `compile_commands.json` file,
- five ctest tests,
- an install step with a pkg-config file,
- an option for sanitizers.

`make test` still works. It runs CMake and ctest.

## What you will learn

- Explain what `make` and CMake each do, and when to choose one.
- Write a modern, target-based `CMakeLists.txt` with correct `PUBLIC`, `PRIVATE`, and `INTERFACE` use.
- Produce static and shared libraries, control the exported symbols, and install them with a pkg-config file.
- Register tests with `add_test`, and run them with `ctest`.
- Use `clang-format`, `clang-tidy`, `cppcheck`, and the GCC static analyzer. Know what each tool finds.
- Set a warnings policy and a CI pipeline.

## Before you start

Prerequisites (skills):

- You can compile a multi-file C program from the command line.
- You can read and write a simple `Makefile` (target, prerequisites, and recipe).
- You know the difference between a compiler, a linker, and a library.
- You can run a shell script, and read its exit code.

Setup:

1. Install the tools. You need `cmake` 3.20 or newer, `make`, and `gcc` or `clang`. The optional tools are `clang-format`, `clang-tidy`, `cppcheck`, `pkg-config`, and `nm`.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # cmake configure + build + ctest
make asan            # the same with AddressSanitizer and UBSan (-DTEXTSTAT_SANITIZE=ON)
make legacy          # the old build in legacy.mk
make format-check    # clang-format check
make clean
```

3. To use another compiler, run `make test CC=clang BUILD_DIR=build-clang`. Use a fresh build directory when you change the compiler.

## 1. What a build system does

A build system turns source files into programs. It must:

1. know which files depend on which files. A change of `ts.h` rebuilds every file that includes `ts.h`,
2. run the compiler and the linker with the right flags,
3. rebuild only what changed,
4. run in parallel,
5. do the same on every machine.

C has no package manager and no module system, like other languages have. The build system, the `*.pc` files, and `compile_commands.json` fill that gap.

## 2. Make

`make` reads a `Makefile`. The file has rules. Each rule has the form `target: prerequisites`, followed by an indented recipe.

```make
CC ?= cc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g -MMD -MP
OBJ = build/ts.o build/main.o

build/tsstat: $(OBJ)
	$(CC) $(OBJ) -o $@

build/%.o: src/%.c | build
	$(CC) $(CFLAGS) -Iinclude -c $< -o $@

build:
	mkdir -p build

-include $(OBJ:.o=.d)

.PHONY: clean
clean:
	rm -rf build
```

Key facts:

- `$@` is the target. `$<` is the first prerequisite. `$^` is all prerequisites.
- `-MMD -MP` makes the compiler write `.d` files that list the header dependencies. The `-include` line reads those files. Without this, a header change does not rebuild the objects.
- `| build` is an order-only prerequisite. The directory must exist, but its timestamp does not matter.
- `.PHONY` marks the targets that are not files, such as `all`, `test`, and `clean`.
- Use `make -j$(nproc)` for parallel builds. A correct Makefile lists all dependencies. Otherwise, parallel builds fail at random.
- Recipes use tab characters. Each line runs in its own shell.
- `CC ?= cc` lets the user override the compiler: `make CC=clang`.

Strengths: Make is simple, it exists on almost every system, and it is explicit. Weaknesses: you write every dependency by hand, the platform logic grows, and Make has no find-library step, no install conventions, and no IDE model. Source for GNU make: https://www.gnu.org/software/make/manual/make.html (named. NOT fetched here.)

## 3. CMake: what it is

CMake is a **build-system generator**. You describe the project in `CMakeLists.txt`. CMake writes the build files for a generator, such as Unix Makefiles, Ninja, Visual Studio, or Xcode. Then you build with `cmake --build`.

The three steps are these:

```sh
cmake -S . -B build                     # configure and generate
cmake --build build --parallel          # build
ctest --test-dir build --output-on-failure   # test
```

- `-S` is the source directory. `-B` is the build directory. Always build **out of tree**. The source folder stays clean, and you can have many build directories, for example for debug, release, sanitizers, and another compiler.
- `-G Ninja` selects the Ninja generator. Ninja is faster than Make for incremental builds.
- `-DNAME=value` sets a cache variable, for example `-DCMAKE_BUILD_TYPE=Release`.

Version facts (source: https://cmake.org/cmake/help/latest/release/index.html, checked): the latest documentation lists release 4.5.1. CMake 4.0 removed compatibility with versions older than 3.5. So `cmake_minimum_required(VERSION 2.8)` is an error (source: https://cmake.org/cmake/help/latest/release/4.0.html, checked). The range syntax `cmake_minimum_required(VERSION 3.20...4.0)` means "needs 3.20, tested with policies up to 4.0". The local machine used for this module has CMake 3.31.6. So the code here is verified with 3.31.6 only. The code uses nothing that is new in 4.x. NOT RUN: with CMake 4.x.

`C_STANDARD 23` is accepted from CMake 3.21 on. If the compiler has no flag for the requested standard, CMake silently falls back to an older standard. Set `C_STANDARD_REQUIRED ON` to prevent the fallback (source: https://cmake.org/cmake/help/latest/prop_tgt/C_STANDARD.html, checked).

## 4. The `CMakeLists.txt` of this module

```cmake
cmake_minimum_required(VERSION 3.20)
project(textstat VERSION 1.2.0 LANGUAGES C)

set(CMAKE_C_STANDARD 23)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(TEXTSTAT_SANITIZE "Build with AddressSanitizer and UBSan" OFF)

include(GNUInstallDirs)
enable_testing()
```

- `project(... VERSION ...)` sets `PROJECT_VERSION`, `PROJECT_VERSION_MAJOR`, and the other version variables.
- `CMAKE_C_EXTENSIONS OFF` gives `-std=c23`, not `-std=gnu23`.
- `CMAKE_EXPORT_COMPILE_COMMANDS` writes `compile_commands.json` (section 8). Only the Makefile and Ninja generators support it (source: https://cmake.org/cmake/help/latest/variable/CMAKE_EXPORT_COMPILE_COMMANDS.html, checked).
- `include(GNUInstallDirs)` defines `CMAKE_INSTALL_BINDIR`, `CMAKE_INSTALL_LIBDIR`, and `CMAKE_INSTALL_INCLUDEDIR`.
- `enable_testing()` must be in the top-level file, so that ctest works from the build root.

## 5. Targets, and `PUBLIC`, `PRIVATE`, `INTERFACE`

Modern CMake is **target based**. A target (a library or an executable) carries its own sources, include directories, definitions, flags, and dependencies. In new code, never set global flags for the whole project with `include_directories()` or `add_definitions()`.

```cmake
add_library(ts_options INTERFACE)
target_compile_options(ts_options INTERFACE -Wall -Wextra -Wpedantic -g)
if(TEXTSTAT_SANITIZE)
  target_compile_options(ts_options INTERFACE -fsanitize=address,undefined -fno-sanitize-recover=all)
  target_link_options(ts_options INTERFACE -fsanitize=address,undefined)
endif()

add_library(textstat STATIC src/ts.c)
target_include_directories(textstat
  PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
  PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${CMAKE_CURRENT_BINARY_DIR}/generated)
target_link_libraries(textstat PRIVATE ts_options)

add_executable(tsstat src/main.c)
target_link_libraries(tsstat PRIVATE textstat ts_options)
```

The three keywords:

| Keyword | Used to build this target | Passed on to targets that link it |
|---|---|---|
| `PRIVATE` | yes | no |
| `PUBLIC` | yes | yes |
| `INTERFACE` | no | yes |

Rule: if your public header needs an item, the item is `PUBLIC`. If only your `.c` files need it, the item is `PRIVATE`. An `INTERFACE` library, such as `ts_options`, is a set of flags. Other targets get the flags with `target_link_libraries`.

Generator expressions (`$<...>`) are evaluated at generation time. `$<BUILD_INTERFACE:...>` applies when you build in the source tree. `$<INSTALL_INTERFACE:...>` applies after the install. `$<TARGET_FILE:name>` is the path of the built file. The symbols test uses it.

## 6. Generated files: `configure_file`

`configure_file` copies a template, and it replaces `@VAR@` with the value of the CMake variable.

```cmake
configure_file(src/ts_version.h.in ${CMAKE_CURRENT_BINARY_DIR}/generated/ts_version.h @ONLY)
```

Template `src/ts_version.h.in`:

```c
#define TS_VERSION_STRING "@PROJECT_VERSION@"
```

The version lives in one place, which is `project(...)`. The `@ONLY` option replaces only `@VAR@`, and it leaves `${VAR}` alone. This is safer in C code. Generated files go to the **build** directory.

## 7. Static and shared libraries; symbol visibility

- A **static library** (`libtextstat.a`) is an archive of object files. The linker copies the needed objects into the program.
- A **shared library** (`libtextstat.so`) is loaded at run time. Many programs share one copy. You can update the library without a relink, if the ABI stays compatible.

```cmake
add_library(textstat_shared SHARED src/ts.c)
set_target_properties(textstat_shared PROPERTIES
  OUTPUT_NAME textstat
  C_VISIBILITY_PRESET hidden
  VERSION ${PROJECT_VERSION}
  SOVERSION ${PROJECT_VERSION_MAJOR})
target_compile_definitions(textstat_shared PRIVATE TS_BUILD_SHARED)
```

- CMake adds `-fPIC` (position-independent code) for shared libraries. For a static library that you link into a shared library, set `POSITION_INDEPENDENT_CODE ON`.
- `VERSION` and `SOVERSION` create `libtextstat.so.1.2.0`, `libtextstat.so.1` (the soname), and the link `libtextstat.so`. Change `SOVERSION` only when the ABI breaks.
- **Symbol visibility.** By default, every function that is not `static` is exported from a shared library. This makes the internal names part of your ABI. It slows the dynamic linker, and it prevents some optimizations. Compile with `-fvisibility=hidden`. In CMake, set `C_VISIBILITY_PRESET hidden`. Then mark the public API:

```c
#if defined(TS_BUILD_SHARED) && defined(__GNUC__)
#define TS_API __attribute__((visibility("default")))
#else
#define TS_API
#endif

TS_API ts_stats ts_count(const char *data, size_t len);
```

On Windows, you use `__declspec(dllexport)` and `__declspec(dllimport)`. CMake can generate the macro with `generate_export_header`. This module did NOT use it.

Check what a library exports:

```sh
nm -D --defined-only --extern-only build/libtextstat.so
```

The `symbols` test of this module does this check. It requires `ts_count` and `ts_version` to be exported. It requires that the internal function `scan_word_end` is **not** exported. This function is not `static`, because it is declared in `src/ts_internal.h`. Without the visibility setting, it would be exported.

Other tools: `ldd` (shared library dependencies), `readelf -d` (soname and rpath), and `objdump -T`.

**rpath.** A program finds its shared libraries through the system paths and through `LD_LIBRARY_PATH`. CMake adds a build-tree rpath, so that tests run from the build tree. CMake removes the build-tree rpath on install. Set `CMAKE_INSTALL_RPATH` if you install to a private prefix.

## 8. `compile_commands.json`

A compilation database lists the exact compiler command for each source file:

```json
[
  { "directory": "/path/build",
    "command": "/usr/bin/cc -I/path/include -std=c23 -o ts.o -c /path/src/ts.c",
    "file": "/path/src/ts.c" }
]
```

Tools use this file. Examples are `clang-tidy`, `clangd` (the editor language server), `cppcheck --project`, and code indexers. Without the file, the tools must guess your flags. Make a symbolic link from the source root: `ln -s build/compile_commands.json .`. For a Makefile project, `bear -- make` records one. The `compile_commands` test checks that the file exists, lists `ts.c`, and contains a C23 flag.

## 9. Tests with CTest

```cmake
add_executable(ts_unit tests/test_main.c)
target_include_directories(ts_unit PRIVATE tests)
target_link_libraries(ts_unit PRIVATE textstat ts_options)
add_test(NAME unit COMMAND ts_unit)

add_test(NAME cli_words COMMAND tsstat ${CMAKE_CURRENT_SOURCE_DIR}/data/sample.txt)
set_tests_properties(cli_words PROPERTIES
  PASS_REGULAR_EXPRESSION "lines=3 words=11 bytes=56")

add_test(NAME symbols
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/check_symbols.sh $<TARGET_FILE:textstat_shared>)
```

Facts:

- A test passes when its command exits with 0. With `PASS_REGULAR_EXPRESSION`, a test passes when the output matches the expression. The exit code is then ignored.
- `ctest --output-on-failure` prints the output of the failed tests. `ctest -R name` runs the tests that match the name. `ctest -j4` runs the tests in parallel. `--no-tests=error` makes an empty test list a failure. Without this option, an empty test list is a success. The `make test` target of this module uses this option.
- Other properties are `WORKING_DIRECTORY`, `ENVIRONMENT`, `TIMEOUT`, `LABELS`, and `WILL_FAIL`.
- Build the test programs as part of the normal build. Then `cmake --build` finds compile errors in the tests.
- Scripts can be tests too. Examples are the checks of the compile database, the symbols, and the install.

## 10. Install, `GNUInstallDirs`, and pkg-config

```cmake
install(TARGETS textstat textstat_shared tsstat
  RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
  LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
  ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(FILES include/textstat/textstat.h DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/textstat)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/textstat.pc DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig)
```

```sh
cmake --install build --prefix /tmp/stage
```

`RUNTIME` is for executables and DLLs. `LIBRARY` is for shared libraries. `ARCHIVE` is for static libraries. Package builders use `DESTDIR` to stage files: `DESTDIR=/stage cmake --install build`.

**pkg-config.** A `.pc` file tells other builds how to compile and link against your library. Template `textstat.pc.in`:

```text
prefix=@CMAKE_INSTALL_PREFIX@
libdir=${prefix}/@CMAKE_INSTALL_LIBDIR@
includedir=${prefix}/@CMAKE_INSTALL_INCLUDEDIR@

Name: textstat
Description: Count lines, words, and bytes
Version: @PROJECT_VERSION@
Libs: -L${libdir} -ltextstat
Cflags: -I${includedir}
```

Use the file like this:

```sh
cc $(pkg-config --cflags textstat) main.c $(pkg-config --libs textstat)
PKG_CONFIG_PATH=/tmp/stage/lib/pkgconfig pkg-config --modversion textstat
```

Caveat: `@CMAKE_INSTALL_PREFIX@` is fixed at configure time. The command `cmake --install --prefix X` does not change it, so the file keeps the prefix from configure time. Real projects use `prefix=${pcfiledir}/../..`. In that form, pkg-config computes the path from the position of the file. Other projects generate the file at install time. The module test checks only that a `prefix=/` line exists.

For CMake users, install an exported target set and a package config file, with `install(EXPORT ...)` and `find_package`. This module does NOT cover this.

## 11. Using other libraries

- `find_package(ZLIB REQUIRED)` and `target_link_libraries(app PRIVATE ZLIB::ZLIB)` use a CMake find module or a package config file.
- `find_package(PkgConfig)` and `pkg_check_modules(FOO IMPORTED_TARGET foo)` use pkg-config.
- `FetchContent` downloads and builds a dependency at configure time. Pin an exact commit or a hash. It needs network access, so the tests of this module do not use it.
- Vendor small libraries into `third_party/` for full control.

## 12. Presets and build types

`CMakePresets.json` stores named configure, build, and test settings. Everyone then runs the same commands:

```json
{
  "version": 6,
  "configurePresets": [
    { "name": "dev", "binaryDir": "build/dev",
      "cacheVariables": { "CMAKE_BUILD_TYPE": "Debug", "TEXTSTAT_SANITIZE": "ON" } }
  ]
}
```

Run the preset with `cmake --preset dev`.

Build types for single-config generators:

- `Debug` (`-g`)
- `Release` (`-O3 -DNDEBUG`)
- `RelWithDebInfo` (`-O2 -g -DNDEBUG`)
- `MinSizeRel`

Multi-config generators, such as Visual Studio and Xcode, choose the build type at build time, with `--config Release`. Do not put `-O2` into your own flags. Let the build type decide. NOT run in this module. The presets format version 6 is from memory.

## 13. Make or CMake?

| Need | Choice |
|---|---|
| One small program, one platform | Make or a shell script |
| Libraries, tests, install rules, many platforms, IDE support | CMake (or Meson) |
| Windows and Visual Studio users | CMake |
| An existing large Make-based project | keep it, and add a `compile_commands.json` with `bear` |

A hybrid is fine. The `Makefile` of this module is a thin wrapper: `make test` calls cmake and ctest. So developers keep a short command.

## 14. Compiler warnings policy

Always compile with `-std=c23 -Wall -Wextra -Wpedantic`. These extra flags are useful:

| Flag | Finds |
|---|---|
| `-Wshadow` | a local variable that hides another variable |
| `-Wconversion`, `-Wsign-conversion` | lossy conversions or signedness conversions |
| `-Wformat=2` | unsafe `printf` formats |
| `-Wstrict-prototypes`, `-Wmissing-prototypes` | functions without prototypes |
| `-Wcast-align`, `-Wcast-qual` | casts that drop alignment or `const` |
| `-Wnull-dereference` | a likely null dereference (needs `-O2`) |
| `-Wdouble-promotion`, `-Wfloat-equal` | float surprises |

**`-Werror` policy.** Do not put `-Werror` in the build files that users and distributions build with. A new compiler adds new warnings, and those warnings break their build. Use `-Werror` **in CI only**, with the compilers that you pin. The CI file below passes it as `CMAKE_C_FLAGS`. The warnings stay on for everybody, and they fail the CI job.

## 15. Sanitizers in the build

`-fsanitize=address,undefined` finds memory and UB errors at run time. See the sanitizer topics in the other parts of this course for details. In this module, the `TEXTSTAT_SANITIZE` option adds these flags to the compile and link lines through `ts_options`. Run the whole test suite with the option in CI. `-fsanitize=thread` and `-fsanitize=memory` need their own build directories.

## 16. clang-format

`clang-format` rewrites code to a style that is set in `.clang-format`. In this module, the file contains:

```yaml
BasedOnStyle: LLVM
IndentWidth: 4
ColumnLimit: 100
AllowShortFunctionsOnASingleLine: None
AllowShortIfStatementsOnASingleLine: Never
BreakBeforeBraces: Linux
```

```sh
clang-format -i src/*.c            # rewrite files
clang-format --dry-run --Werror src/*.c   # CI check: non-zero exit on any difference
```

Rules: commit the configuration. Run the format check in CI, and in a pre-commit hook. Format the whole code base in one commit, and put that commit in `.git-blame-ignore-revs`. Result on the solution of this module with clang-format 19: no differences. Observed.

## 17. clang-tidy

`clang-tidy` is a linter built on the Clang front end. It reads the compilation database.

```yaml
Checks: >
  -*,
  bugprone-*,
  clang-analyzer-*,
  misc-*,
  readability-braces-around-statements,
  -bugprone-easily-swappable-parameters,
  -misc-include-cleaner,
  -clang-analyzer-security.insecureAPI.DeprecatedOrUnsafeBufferHandling
```

```sh
clang-tidy -p build src/ts.c src/main.c
```

Facts:

- `-p build` points to the folder that contains `compile_commands.json`.
- Start with a small set of check groups. Add groups when the code base is clean. A noisy configuration gets ignored.
- `-warnings-as-errors='*'` turns the warnings into errors, so the tool works as a gate.
- CMake can run clang-tidy during the build, with `CMAKE_C_CLANG_TIDY`.
- The first run on this module showed these results. The check `clang-analyzer-security.insecureAPI.DeprecatedOrUnsafeBufferHandling` wants the Annex K `_s` functions for `fprintf`. Those functions are optional, and glibc does not provide them. See the strings topic of this course. The check `misc-include-cleaner` was noisy. Both checks are switched off in the configuration. The `unix.Stream` check found a real issue. The read loop in `main.c` called `fread` again after the end of the file. The loop was changed to stop at a short read. Observed.
- The result for the final solution: no warnings with clang-tidy 19. Observed.
- clang-tidy checks the `*.h` files only through the `.c` files that include them, unless you pass `-header-filter`.

## 18. GCC `-fanalyzer`

`-fanalyzer` is a static analyzer in GCC (since GCC 10). It follows the paths through the program across functions. Source: https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html (checked).

- It finds use after free, double free, memory leaks (`-Wanalyzer-malloc-leak`), null dereference, out-of-bounds access, uninitialized values, `FILE *` leaks and misuse, and tainted values that are used as sizes or indexes.
- It supports C only. The checked page text does not mention C++. The analyzer is "neither sound nor complete". It gives false positives, and it misses bugs.
- It costs more time than normal warnings. Use it in CI on the whole project, not on every local build.
- It can stop on complex code (`-Wanalyzer-too-complex`).

```sh
gcc -std=c23 -fanalyzer -Wall -Wextra -c src/ts.c -o /dev/null
```

A common use is `-fanalyzer` with `-O0` or `-O1`. The page states that some checks do not trigger at high optimization levels.

Result on the solution of this module with gcc 14.2.0: no analyzer warnings for `src/ts.c` and `src/main.c`. Observed. The analyzer needs one file for each call when you use `-c -o`.

## 19. cppcheck

`cppcheck` is a separate static analyzer. It does not need a full build, and it knows the behavior of many library functions.

```sh
cppcheck --enable=warning,style,performance,portability --std=c11 \
         --inline-suppr --error-exitcode=1 -Iinclude -Isrc -Ibuild/generated src
```

- `--error-exitcode=1` makes any finding fail the run.
- `--inline-suppr` lets you suppress one finding with a comment, `// cppcheck-suppress <id>`. Put the comment next to the code that justifies the suppression.
- `--project=build/compile_commands.json` uses the compilation database.
- The `--std` option of the installed version accepts `c11`. Check `cppcheck --help` for `c23`. NOT checked.
- Result on the solution: no findings. Observed.

## 20. include-what-you-use

`include-what-you-use` (IWYU) checks that each file includes the headers for the symbols that it uses, and no other headers. It is a Clang-based tool. Run it through `iwyu_tool.py -p build`, or through `CMAKE_C_INCLUDE_WHAT_YOU_USE`. It is not installed on the test machine. NOT RUN. Source: https://include-what-you-use.org (named. NOT fetched.) The clang-tidy check `misc-include-cleaner` is a lighter alternative.

## 21. Other build-time tools

- **LTO** (link-time optimization): `-flto`. In CMake, use `set(CMAKE_INTERPROCEDURAL_OPTIMIZATION ON)` for release builds.
- **ccache**: caches object files. Set `CMAKE_C_COMPILER_LAUNCHER=ccache`.
- **Unity builds** (`CMAKE_UNITY_BUILD`): fewer compiler runs, but hidden name clashes.
- **Coverage**: `--coverage`. See the testing topics of this course.
- **Reproducible builds**: pin the tool versions in the CI containers. Avoid `__DATE__` and `__TIME__`.
- **Meson and Bazel**: other build systems. Meson has a similar model with a simpler language. NOT covered.

## 22. Continuous integration (GitHub Actions)

The CI file `ci/github-actions.yml` of this module is a text file. In a repository, it goes to `.github/workflows/ci.yml`:

```yaml
name: ci

on:
  push:
    branches: [develop, main]
  pull_request:

jobs:
  build-test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        compiler: [gcc, clang]
    steps:
      - uses: actions/checkout@v4
      - name: Configure
        run: cmake -S . -B build -DCMAKE_C_COMPILER=${{ matrix.compiler }} -DCMAKE_C_FLAGS="-Werror"
      - name: Build
        run: cmake --build build --parallel
      - name: Test
        run: ctest --test-dir build --output-on-failure --no-tests=error

  sanitizers:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Configure with AddressSanitizer and UBSan
        run: cmake -S . -B build-asan -DTEXTSTAT_SANITIZE=ON
      - run: cmake --build build-asan --parallel
      - run: ctest --test-dir build-asan --output-on-failure --no-tests=error

  static-analysis:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install tools
        run: sudo apt-get update && sudo apt-get install -y clang-format clang-tidy cppcheck
      - name: Configure for the compile database
        run: cmake -S . -B build
      - name: Format check
        run: clang-format --dry-run --Werror src/*.c include/textstat/*.h tests/test_main.c
      - name: clang-tidy
        run: clang-tidy -p build --warnings-as-errors='*' src/ts.c src/main.c
      - name: cppcheck
        run: cppcheck --enable=warning,style,performance,portability --error-exitcode=1 --inline-suppr -Iinclude -Isrc -Ibuild/generated src
      - name: GCC static analyzer
        run: |
          for f in src/ts.c src/main.c; do
            gcc -std=c23 -fanalyzer -Werror -Iinclude -Isrc -Ibuild/generated -c "$f" -o /dev/null
          done
```

Design rules for CI:

1. Give one command that reproduces each job on a developer machine. In this module, the commands are the `make` targets.
2. Test with at least two compilers, and with sanitizers.
3. Run `-Werror` and the analyzers in CI, not in the default build.
4. Pin the tool versions for stable results. For example, use a container image.
5. Cache dependencies and compiler output (ccache), to keep the jobs fast.
6. Keep the pipeline short enough to run on every pull request.

The YAML file was parsed with the Python YAML loader. All three jobs loaded. The workflow was NOT run on GitHub. The versions of the `uses:` actions (`actions/checkout@v4`) were NOT checked against the current releases.

## 23. A checklist for a new C project

1. Use an out-of-tree build. Provide one command to build, and one command to test.
2. Set the C standard once, in one place.
3. Turn on the warnings for everybody. Use `-Werror` in CI.
4. Export `compile_commands.json`.
5. Add a sanitizer build option, and a CI job for it.
6. Keep `.clang-format` and `.clang-tidy` in the repository.
7. Put the public headers in `include/<project>/`. Put the private headers beside the sources.
8. Hide the symbols of shared libraries, and use an explicit export macro.
9. Keep the version number in one place, and generate a header from it.
10. Write install rules, and a `.pc` file for libraries.

## Coming from another language

- Python, JavaScript, Rust, Go: a package manager and a build tool come with the language. C has several build tools, and no single package manager.
- Java: Maven, Gradle, and MSBuild describe projects. CMake plays the same role for C, but you must name each library and each flag.
- All: IDEs and language servers (clangd) need the compilation database in C.

## Project tasks

Work in `project/`. `legacy.mk` builds the program with plain Make. You edit `project/CMakeLists.txt`. Each task has a `TODO(n)` comment in that file. `make test` runs cmake and ctest. It fails when ctest finds no tests.

1. **Project setup.** Goal: version 1.2.0, C23 without extensions, the compile database, the `TEXTSTAT_SANITIZE` option, `GNUInstallDirs`, `enable_testing`, and the `ts_options` interface library. Test: all later tests need this setup. `make asan` uses the option.
2. **Static library with a generated header.** Goal: `configure_file` for `ts_version.h`. A target `textstat` with correct `PUBLIC` and `PRIVATE` includes. Test: `unit` checks that `ts_version()` is `"1.2.0"`.
3. **Shared library.** Goal: `textstat_shared` with the output name `textstat`, hidden visibility, a soname, and `TS_BUILD_SHARED`. Test: `symbols` (exports `ts_count` and `ts_version`, and hides `scan_word_end`).
4. **Command-line program.** Goal: `tsstat` linked to the static library. Test: `cli_words`. This test needs the next task for the registration.
5. **Tests.** Goal: `ts_unit`, and the four `add_test` entries `unit`, `cli_words` (with `PASS_REGULAR_EXPRESSION`), `compile_commands`, and `symbols`. Test: `ctest` lists them.
6. **Install and pkg-config.** Goal: `textstat.pc`, the install rules, and the `install` test. Test: `install` stages the files into a temporary prefix. It checks the files and `pkg-config --modversion`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `100% tests passed, 0 tests failed out of 5`. The five tests are `unit`, `cli_words`, `compile_commands`, `symbols`, and `install`. For `project/` at the start: `No tests were found!!!` and a non-zero exit code. The test target uses `--no-tests=error`. The unit test program runs four checks (`4 passed, 0 failed`).

## Common mistakes

- You use global `include_directories()` and `add_definitions()`, and you lose control of what each target needs.
- You make a dependency `PRIVATE` when your public header includes it.
- You forget `-MMD -MP` in a Makefile, and you get stale objects after a header change.
- You build in the source tree, and you mix the build output with the sources.
- You put `-Werror` in the default flags.
- You export every symbol from a shared library, and then you cannot change any internal function.
- You change the compiler without a new build directory. CMake keeps the old compiler in its cache.
- You put absolute paths into installed files, so the files cannot move.

## Going further

- Add `install(EXPORT ...)` and a `textstatConfig.cmake`, so that other CMake projects can use `find_package(textstat)`.
- Add a `CMakePresets.json` with `dev`, `release`, and `asan` presets.
- Add `-DCMAKE_C_CLANG_TIDY=clang-tidy`, and see the checks run during the build.
- Replace the `prefix=` line of the `.pc` file with paths based on `${pcfiledir}`. Test a staged install.

## Verification status

- `make test` in `solution/` with CMake 3.31.6 and gcc 14.2.0: `100% tests passed, 0 tests failed out of 5`, no compiler warnings. PASSED.
- `make asan` in `solution/`: `100% tests passed, 0 tests failed out of 5`. PASSED.
- `make test CC=clang BUILD_DIR=build-clang` in `solution/` (clang 19.1.7): `100% tests passed, 0 tests failed out of 5`. PASSED.
- `make test` in `project/`: `No tests were found!!!`, make exit code 2. As expected for the starter.
- `make legacy` in `solution/`: builds. `ts_unit` prints `4 passed, 0 failed`. `tsstat data/sample.txt` prints `lines=3 words=11 bytes=56`. PASSED.
- Configure with `-DCMAKE_C_FLAGS=-Werror` (gcc): builds with no error. PASSED.
- `make format-check` (clang-format 19): no differences. PASSED.
- `clang-tidy -p build --warnings-as-errors='*' src/ts.c src/main.c` (clang-tidy 19): no warnings. PASSED.
- `cppcheck` (the command in section 19): no findings. PASSED.
- `gcc -std=c23 -fanalyzer -Werror` on both source files: no findings. PASSED.
- `ci/github-actions.yml`: parsed by the Python YAML loader, three jobs. PASSED (syntax only).
- NOT RUN: CMake 4.x. The GitHub Actions workflow. `include-what-you-use` (not installed). The Ninja and Visual Studio generators. Windows `dllexport`. `CMakePresets.json`. A staged install used by a second project.

## Sources

- https://cmake.org/cmake/help/latest/release/index.html (checked: the latest documentation is CMake 4.5.1).
- https://cmake.org/cmake/help/latest/release/4.0.html (checked: compatibility with CMake versions older than 3.5 is removed).
- https://cmake.org/cmake/help/latest/prop_tgt/C_STANDARD.html (checked: values 90, 99, 11, 17, and 23. Values 17 and 23 are available from 3.21. Silent fallback.)
- https://cmake.org/cmake/help/latest/variable/CMAKE_EXPORT_COMPILE_COMMANDS.html (checked: Makefile and Ninja generators only.)
- https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html (checked: what `-fanalyzer` checks, its limits, and C only in the checked text.)
- https://www.gnu.org/software/make/manual/make.html (named. NOT fetched.)
- https://include-what-you-use.org (named. NOT fetched.)
- https://clang.llvm.org/docs/ClangFormat.html and https://clang.llvm.org/extra/clang-tidy/ (named. NOT fetched. The tools were run.)
- https://cppcheck.sourceforge.io (named. NOT fetched. The tool was run.)
- https://www.freedesktop.org/wiki/Software/pkg-config/ (named. NOT fetched. The `pkg-config --modversion` call was run.)
- Content without a source is the author's own design. This includes the project design, the tasks, the CI file, and the `-Werror` policy.
