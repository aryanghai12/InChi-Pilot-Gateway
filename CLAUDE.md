# CLAUDE.md

All project instructions live in [`AGENTS.md`](AGENTS.md). It is the single source of truth for shared rules and for all eight role definitions. Do not add project rules to this file.

Before starting any task:

1. Follow `AGENTS.md`, imported below.
2. Activate the role the user states (`Role: <Name> | <Role>` or `@role: <alias>`), following AGENTS.md §D. Never infer a role from a Git username or email.
3. Check scope and acceptance criteria in [`docs/MVP_FEATURES.md`](docs/MVP_FEATURES.md), and the stack, ownership (§4) and decision status (§9, §10) in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
4. When asked to fix a member's issues (`Fix my issues in ISSUES.md`, `@issues: fix`), follow AGENTS.md §G: work only through that member's section of [`ISSUES.md`](ISSUES.md), mark each issue's status in the same PR, and never edit another member's section.

@AGENTS.md
