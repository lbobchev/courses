# Depth change (user decision 2026-12-15) — overrides STANDARD.md and the course specs where they differ
- NOTES.md theory outline: about 300 lines per module (total NOTES.md 300-400 lines). Cover the rules and pitfalls a working C programmer needs; skip trivia.
- NO web reads per fact. Do not use WebFetch/WebSearch at all. Write from your own knowledge. In Sources, list the standard reference pages by URL
  (for example https://en.cppreference.com/w/c/..., https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf, man7.org pages,
  https://gcc.gnu.org/onlinedocs/gcc/...) and write "Sources listed, not re-read for this module." Mark anything you are unsure of as "not confirmed".
- Keep everything else: project/ + solution/ + identical tests, `make test` passes in solution/, starter builds and its tests fail, C23 flags, no C#, no cross-module references.
- Keep tool output short: pipe compiler/test output through `tail -20`. Do not cat large files you do not need.
- A module is DONE when: solution `make test` passes, project builds, NOTES.md exists, the old README.md is deleted.
