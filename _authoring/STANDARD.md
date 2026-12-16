# Module standard for the sold course modules (all courses)

Repo: /home/lbobc/dev/courses (git, branch main). Do NOT commit, push, or create branches. The main session does that.

## Goal
Every module is a product that a buyer gets ALONE. A buyer who has only this one module folder must be able to
read it, set it up, do the project, and run the tests. The audience is general software developers (any
background), not C# developers.

## Hard rules
1. Remove every C#/.NET reference (C# code blocks, "Key C# Contrast", "vs Task.Run", "like LINQ", and so on).
   Where a comparison helps, use a short "Coming from another language" box that names 2-3 common languages
   (for example Java, Python, JavaScript, C#) neutrally. Max 6 lines.
   Exception (owner decision of 2026-12-16): `go`, `rust`, `python`, `react`, and `angular` keep their "for C# engineers" framing.
2. No cross-module references: never write "as in module 3", "previous module", "next module". If the module
   needs a concept, list it under Prerequisites as a SKILL ("You can write a function that returns an error")
   and give a 3-8 line recap inside the README.
3. Each module folder holds everything it needs: its own build file (go.mod, Cargo.toml, pyproject.toml,
   package.json, Makefile), its own data files, its own tests. Nothing points outside the module folder.
4. Target the current stable versions (December 2026) given in the course spec. Use modern idioms of that
   version. Do not invent features: before you write about a feature, read the official source (release notes,
   docs) with WebFetch and add the URL to the module's sources file.
5. Fix all known bugs listed in the course spec.

## Folder layout (exact)
```
<course>/<NN-slug>/
  README.md         # written later by another agent from NOTES.md, do NOT write it (see "Your outputs")
  NOTES.md          # YOU write this (spec below)
  project/          # starter: compiles/builds; the learner's TODOs; tests fail until TODOs are done
  solution/         # complete reference; all tests pass
```
Tests are the SAME test files in project/ and solution/ (byte-identical copies). Test command is identical in
both folders. Each course spec gives the exact test command.

## Code rules
- Starter code must build (compile/type-check) as given; TODO stubs return a placeholder so the tests FAIL,
  they must not fail to compile. Mark each learner task as `TODO(n):` with a number that matches the NOTES.md task list.
- Solutions: no compiler warnings with the course spec's warning flags; idiomatic for the target version.
- Comment rule (verbatim from the user's instructions, applies to all code you write):
  "Do not add inline comments that describe or justify the change, unless the user asks for them. Default to no
  comment. Match the comment density and idiom of the surrounding code. A comment may only state a constraint
  the code cannot show. Keep it to one short line. Never write: work-item or AC citations as rationale,
  'moved from X', 'was removed', 'pre-change behaviour', 'byte-for-byte', 'unchanged', 'instead of'."
  Teaching TODO comments in project/ are allowed (they are the exercise text). Keep them short.
- No network access in tests. No real API keys. Tests must be deterministic.

## NOTES.md (one per module, you write it; a cheaper model turns it into README.md)
Write in plain English, short sentences, no idioms. Sections, exactly in this order:
```
# <Module title>
level: Beginner | Intermediate | Advanced
time: <hours, for example "3-4 hours">
versions: <tested toolchain, for example "Go 1.26">
## Prerequisites (skills)
## You will build
<2-4 sentences: the project>
## Learning outcomes
<4-7 bullets, each starts with a verb>
## Setup
<exact install + run commands, from inside the module folder>
## Theory outline
<ordered list of sections. For each section: the key facts, and 1 short correct code snippet per section.
 Every code snippet must be correct for the target version. This is the bulk of the module.>
## Coming from another language
<optional, max 6 lines>
## Tasks
<numbered list; task n matches TODO(n) in project/; each task: goal, hints, how the tests check it>
## Run the tests
<exact command and the expected result for solution/ (for example "12 passed")>
## Common mistakes
<3-6 bullets>
## Going further
<2-4 optional extra exercises>
## Verification
<what you actually ran, with which toolchain version, and the result. If the local toolchain is too old to run
 a check, write "NOT RUN: needs <toolchain>" — never claim a pass you did not see.>
## Sources
<full URL per source; mark which facts each source checks>
```

## Your outputs
- Code, tests, build files, data files in project/ and solution/.
- NOTES.md per module.
- At the end, one report file: /tmp/claude-1000/s/219490398957/scratchpad/reports/<course>.md with: module list
  (old name -> new name), files deleted/renamed, every verification command and its result, every check NOT RUN
  and why, open problems. Your final message: a short summary + the report path.
- Delete the old README.md of each module only AFTER its NOTES.md is complete (the README writer needs NOTES.md
  only). Keep the course-level README.md as it is; the main session rewrites it.
- Do not install system packages or toolchains. Use the local tools only (npm/cargo/pip downloads of project
  dependencies into the module folder are fine; remove node_modules, target/, .venv, build output when done).

## Local toolchains (what you can verify with)
gcc 14.2 (supports -std=c23), clang 19, make, gdb, valgrind; go 1.24.4 (run with GOTOOLCHAIN=local);
python 3.13.5 (no uv, no pytest installed globally: use `python3 -m venv` in the scratchpad, not in the repo);
node 20.20.2 / npm 10.8. No Rust toolchain.
If a module targets a newer version than the local tool, still verify as much as possible (for example run the
tests with the older tool when the code does not use newer features) and record NOT RUN for the rest.
