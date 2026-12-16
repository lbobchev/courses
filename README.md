# Courses

Project-based course modules for software developers. Each module is a complete lesson that you can use alone: the theory, a
starter project with tasks, a full solution, and automatic tests.

## Courses

| Course | Topic | Target | Modules |
|--------|-------|--------|---------|
| [`clang`](clang/) | Modern C: fundamentals, operating system, embedded, networking and security, practice | ISO C23 | 44 |
| [`asm`](asm/) | x86-64 assembly language for Linux | System V AMD64 ABI, GNU `as` | 11 |
| [`shell`](shell/) | The Linux command line that coding agents use | GNU/Linux, bash 5.2 | 10 |
| [`networking`](networking/) | Networking for developers: addresses, sockets, DNS, HTTP, QUIC, TLS, reliable clients, troubleshooting | current IETF RFCs | 11 |
| [`security`](security/) | Software security: web, programming languages, operating systems | OWASP Top 10:2025, ASVS 5.0, NIST, CIS, CWE | 21 |
| [`cloud`](cloud/) | Cloud native software development | CNCF, Twelve-Factor, OCI, Kubernetes, OpenTelemetry, SLSA | 12 |
| [`ai-native`](ai-native/) | AI-native engineering: large language models, agents, evals, and coding agents | Claude API (`claude-opus-5-5`), Claude Code, MCP | 12 |
| [`go`](go/) | Go for C# engineers | Go 1.27 | 8 |
| [`rust`](rust/) | Rust for C# engineers | Rust 1.100, edition 2024 | 8 |
| [`python`](python/) | Python for C# engineers | Python 3.15 | 8 |
| [`react`](react/) | React for C# engineers | React 19.3, Next.js 16.5 | 7 |
| [`angular`](angular/) | Angular for C# engineers | Angular 22.3 | 7 |

## How a module works

```
module-name/
├── README.md      # The lesson: theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; its tests fail until you do the tasks
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Do the `TODO(n)` tasks in `project/`.
3. Run the tests. In most courses the command is `make test`, and the last result line is `N passed, M failed`.
4. Compare your work with `solution/`.

The five "for C# engineers" courses are older. They have a lesson, a starter, and a solution, but most of their modules have no
tests.

## Standards and sources

Each lesson follows the newest version of the standard for its topic on the date of the last check (2026-12-16). Each module
`README.md` ends with a `Sources` section: the URL, the fact that the source supports, and the date of the check. The older
language courses list their changes and sources in an `UPDATES.md` file.

## For maintainers

- [`HANDOFF.md`](HANDOFF.md): the state of the work, how it was done, and the open work.
- `<course>/STATUS.md`: the test results and the open points of each course.
- [`_authoring/`](_authoring/): the rules and the plans that the writers follow.
