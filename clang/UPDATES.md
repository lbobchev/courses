# Updates of the C course (2026-12-16)

Target standard: ISO C23 (ISO/IEC 9899:2024). Build flags: `-std=c23 -Wall -Wextra -Wpedantic`. Audit date: 2026-12-16. The audit checked
the statements about compiler versions and C23 support in the whole course. Code and tests did not change.

Current compilers on the audit date (as shown by the sources below): GCC 16.2 (released 2026-08-07), GCC 15.3, GCC 14.4, GCC 13.5; the newest LLVM
release tag on GitHub is `llvmorg-23.1.8` (2026-12-15). The course tests run with GCC 14.2 on this machine, so the course states GCC 14 as the tested version.

| Module | Change | Why | Source (URL) |
|--------|--------|-----|--------------|
| `clang/README.md` | Rewrote the part catalog as a product list (44 modules, level, time, what you build). Removed the comparison with C#. Replaced the build line `-std=c17` with the course flags `-std=c23`. States the target ISO C23. | The old text targeted C# developers and C17. The modules target C23. | https://gcc.gnu.org/gcc-15/changes.html (the default C mode in GCC 15 is `gnu23`) |
| `02-os-and-systems/07-minishell` | Wrote `README.md` from `NOTES.md`. Removed the C# item in "Coming from another language". Added the result of a new test run (205 + 32 checks passed with GCC 14.2). | The module had no lesson page. The course rules do not use C# framing. | https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html |
| `04-networking-security/07-hardening` | Wrote `README.md` from `NOTES.md`. Kept the notice "This lab is for authorized, local use only". New test run: 14 and 33 checks passed. | The module had no lesson page. | https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html |
| `04-networking-security/08-securefileserver` | Wrote `README.md` from `NOTES.md`. Kept the lab notice. New test run: 49 and 97 checks passed. | The module had no lesson page. | https://man7.org/linux/man-pages/man2/openat2.2.html |
| all other modules | No change. Statements such as "GCC 13 or newer", "GCC 14 or newer", "Clang 18 or newer", and "GCC 15 and newer default to `gnu23`" are minimum versions or true statements. | They are still correct on 2026-12-16. | https://gcc.gnu.org/gcc-15/changes.html (checked: the default C mode changes from `gnu17` to `gnu23` in GCC 15) |

## Audit result

Search used: `rg -n "GCC 1[0-9]|Clang [12][0-9]|C2y|C23 support"` and a wider search for `-std=c17`, `gnu17`, "default", and "newest".

1. `01-c-fundamentals/01-toolchain` says that GCC 15 and newer default to `gnu23` and older compilers to `gnu17`. This is correct. No change.
2. The statements "tested with GCC 14.2" and "Clang 19.1.7" in the module headers record the test machine. They are facts about the test run, not about the newest version. No change.
3. Minimum-version lines (`GCC 13 or newer (or Clang 18)`, `GCC 14 or newer`) are still valid minimums. No change.
4. `-std=c17` and `-std=c11` appear in `01-c-fundamentals/09-modern-c23` (an exercise) and in `05-modern-c-practice/11-portability-and-standards` (a test of old modes) on purpose. No change.
5. The old root `README.md` used `-std=c17` in its workflow. This was wrong for this course. Fixed.
6. `01-c-fundamentals/01-toolchain` records "NOT RUN: GCC 15 and Clang 20". GCC 16 and LLVM 23 now exist. A new run with them is open work (see below).

## Not checked or not done

- https://gcc.gnu.org/gcc-15/changes.html and the GCC 16 release notes: the GCC 15 page was read. The GCC 16 release notes were not read, so no GCC 16 feature statement was added.
- https://releases.llvm.org/ listed no release rows. The LLVM version came from the GitHub releases page (https://github.com/llvm/llvm-project/releases). The page showed dates without a year.
- Not confirmed: the GCC 16.x release dates read from the `releases.html` page (the dates of the 13.5 and 14.4 releases look unusual; read them again before you cite them).
- glibc statements (for example, "glibc 2.41 does not declare `memset_explicit`" in `03-embedded/02-nomalloc`) were not re-checked against newer glibc. A newer glibc can change them.
- The module sources that the three new modules list were not re-read. The READMEs say so.

## Sources

- https://gcc.gnu.org/releases.html : GCC release series and dates (checked 2026-12-16).
- https://gcc.gnu.org/gcc-15/changes.html : C default mode `gnu23` in GCC 15 (checked 2026-12-16).
- https://github.com/llvm/llvm-project/releases : newest LLVM release tag (checked 2026-12-16).
- https://releases.llvm.org/ : the page showed no release list when read (checked 2026-12-16).

## Verification

Run on 2026-12-16 with GCC 14.2 and GNU Make 4.4 in each `solution/` folder, then `make clean`:

- `02-os-and-systems/07-minishell`: `205 passed, 0 failed` and `32 passed, 0 failed`. Exit code 0.
- `04-networking-security/07-hardening`: `14 passed, 0 failed` and `33 passed, 0 failed`. Exit code 0.
- `04-networking-security/08-securefileserver`: `49 passed, 0 failed` and `97 passed, 0 failed`. Exit code 0.
- NOT RUN: tests that need clang, cmake, gdb, or valgrind (not on this machine). Those modules keep their recorded results.
