# Coding standards

**Status:** stub. The detailed standards will be filled in by the maintainer as conventions stabilize during development. While this document is a stub, the operative rules live in [`CLAUDE.md`](../CLAUDE.md) under "Rules of the road."

## Current rules (provisional)

These hold until this document supersedes them:

- Prefer `struct` (default-public) over `class`.
- Composition / mixins are the default; use C++20 concepts + type erasure for pass-like polymorphism. **No `virtual` in core types without an ADR.** ([ADR-0008](adr/0008-mixin-composition-default.md))
- No comments stating *what* the code does. Comments only for non-obvious *why* — a constraint, a subtle workaround, an invariant.
- One assert macro `ICY_CHECK`. Never silent failure paths.
- No `using namespace std;` in headers.
- `icy::` is the root namespace; sub-namespaces follow the layer (`rhi::`, `shader::`, `scene::`, `render::`, `app::`).
- Don't add dependencies without an ADR.

## Naming convention

To be decided. Until then, follow the existing style of whichever module you're editing.

## How this document evolves

While the codebase is small enough that a full sweep is tractable, the maintainer treats standards changes as one-shot refactors: pick a rule, sweep the whole codebase to conform, document the rule here. When the codebase outgrows a single-pass sweep, this approach will be replaced with a more conventional adoption process.
