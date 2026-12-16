# Research spec: "The history of C — what went wrong, why, and when" (clang/00-history)
Goal: a standalone, sellable reading module. Output: /home/lbobc/dev/courses/clang/00-history/NOTES.md (README is written later from it).
Do NOT write code projects. Do not commit or push. Every fact needs a source URL (or full book citation) next to it; mark anything uncertain.
Use WebFetch/WebSearch on primary sources first: Dennis Ritchie "The Development of the C Language" (bell-labs / nokia.com archive), WG14 documents
(open-std.org: C99 rationale, N1570, N3220, N1967 "Field Experience With Annex K"), CVE/NVD entries, CERT, CISA/NSA/ONCD memory-safety publications, MITRE CWE Top 25.
Structure of NOTES.md (use the NOTES.md format of STANDARD.md sections where they fit: level, time, learning outcomes, theory outline, sources; no Tasks/tests;
write "Tasks: reading questions" with 8-12 review questions and answers):
1. Timeline: BCPL/B → C (1969-1973, Unix rewrite 1973), K&R 1978, ANSI X3.159-1989 / C89, ISO C90, NA1 1995, C99, C11, C17, C23 (ISO/IEC 9899:2024), C2y work.
   For each: what changed and WHY (the problem it solved).
2. The design decisions behind the problems (why they made sense then): null-terminated strings, arrays decay to pointers, no bounds checks, manual memory,
   UB as a portability device, implicit int/declarations, the preprocessor.
3. The problems and the incidents, with dates: Morris worm 1988 (fingerd gets()), the gets() story (deprecated C99 TC3, removed C11), format-string bugs (~1999-2000),
   integer overflow bugs, Heartbleed 2014 (CVE-2014-0160), other major memory-safety CVEs, UB-exploiting optimizations (for example the Linux null-check removal case 2009),
   strict aliasing, signed overflow, Annex K failure (N1967), VLAs made optional in C11, threads optional, the "Microsoft ~70% of CVEs are memory safety" (2019) and
   Chromium figures, CISA/NSA/ONCD memory-safety guidance (2022-2024), CWE Top 25 positions of C-related weaknesses.
4. How the language and the ecosystem responded: standard changes (C11 Annex K, _Static_assert, _Noreturn, C23 nullptr/constexpr/checked int/memset_explicit,
   removal of K&R definitions and implicit int, two's complement mandated in C23), compiler hardening, sanitizers, static analysis, CERT/MISRA, safer subsets,
   fbounds-safety, memory-safe languages as replacement or complement; where C is still the right tool today.
5. Lessons for writing C today (summary list that links each lesson to the history item).
Depth: thorough (800-1500 lines). Neutral tone, no hype.
Report file: /tmp/claude-1000/s/219490398957/scratchpad/reports/clang-history.md (sources list + facts you could not confirm).
