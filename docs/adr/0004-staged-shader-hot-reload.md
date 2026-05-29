# ADR-0004: Staged shader hot-reload

- **Status:** Accepted
- **Date:** 2026-05-26
- **Related:** [ADR-0002](0002-slang-shader-language.md), [architecture §5](../architecture.md#5-shader--pipeline-layer-srcshader)

## Context

Tuning ReSTIR and SVGF-style algorithms is a tight loop of "tweak a constant or heuristic → look at the image." Without shader hot-reload, every change requires an application restart with scene reload, BLAS rebuild, and re-convergence — minutes of friction per iteration. With hot-reload, it is sub-second.

The cost is non-trivial: a recompiled ray tracing pipeline means rebuilding the Shader Binding Table; partial reloads must not crash the viewer; cross-OS file watching is fussy.

## Decision

Shader hot-reload is **designed-in from day one but staged across v1 / v2**:

- **v1 (now):** the shader compilation function (`compile(ShaderRequest) → CompiledModule → Pipeline`) is built as an explicit, idempotent, repeatable step. A `ShaderRegistry::reloadAll()` recompiles every live request; on success, it swaps pipelines and SBTs at a frame boundary; on failure, it keeps the last-good pipeline and surfaces the diagnostic in the ImGui overlay. **The trigger is a manual ImGui button + hotkey only.**
- **v2 (later):** add a file watcher that calls `reloadAll()` automatically on shader file change. Cross-OS file watching is deferred to avoid v1 fussiness.

## Alternatives considered

- **Automatic file watcher in v1.** Rejected: cross-OS file-watching corner cases (rename storms from editors, atomic-save semantics, network filesystems) are real engineering work that does not earn its keep until the manual trigger proves annoying.
- **No hot-reload.** Rejected: would slow research iteration by orders of magnitude for the project's primary use case.
- **Reload that crashes on compile error.** Rejected: a research framework must keep the viewer alive while the contributor fixes a typo.

## Consequences

- **Positive:** ~99% of the value of full hot-reload at a fraction of the engineering cost; the abstraction is structured so promoting to a file watcher is purely additive.
- **Negative:** v1 contributors hit a hotkey instead of saving the file. Tolerable.
- **Follow-ups:** `ShaderRegistry` tracks `ShaderRequest → CompiledModule → Pipeline` lineage for reload; SBT rebuild path is exercised on every reload, not just startup; diagnostics route to the ImGui error panel verbatim.

## Trigger to reopen

The manual-trigger workflow becomes a friction point during iteration (we save more often than we reload), or cross-OS file watching matures enough to be ~zero engineering cost.
