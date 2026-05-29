# ADR-0006: Lightweight ordered-pass Pipeline with graduation seams

- **Status:** Accepted
- **Date:** 2026-05-28
- **Related:** [ADR-0007](0007-concept-anypass.md), [ADR-0009](0009-reference-pt-peer-pipeline.md), [architecture §7](../architecture.md#7-render-layer-srcrender)

## Context

icygine has two qualitatively different render modes: a small reference path tracer (~3 passes, no history) and a real-time ReSTIR + denoiser pipeline (~10–15 passes with history buffers, ping-pong, and motion vectors). It also has stated v2 ambitions for a wavefront path tracer and eventually a more powerful render-graph abstraction. The v1 abstraction must serve both modes today and graduate cleanly later.

A production-grade render-graph compiler with automatic resource lifetime inference and barrier inference is the canonical answer for production engines but is many months of work, has many edge cases, and earns its value from a high number of render paths sharing it — none of which apply at v1.

## Decision

v1 ships a **single, lightweight ordered-pass `Pipeline`** abstraction shared by both modes. Both reference PT and real-time ReSTIR are pipelines; reference PT happens to be a 3-pass pipeline. Headless mode is a *runner* over the same pipelines, not a separate code path.

The Pipeline is intentionally shaped so a future render-graph compiler is a **mechanical graduation**, not a rewrite. Three constraints are enforced:

1. Passes read and write resources **by name** via `PassBuilder`. Never raw `VkImage` from outside.
2. **All barriers between passes** are emitted by `Pipeline::execute` via the RHI barrier helper — never inside `Pass::record`. (Read-modify-write *within* a pass stays inside the pass.)
3. `FrameContext` is read-only to passes except their own slot in the per-frame constant buffer.

Resource lifetimes are declared explicitly up front (`Transient` or `History`, `SwapchainSized` or `Fixed`); allocation happens once at `build()`. No automatic aliasing in v1.

## Alternatives considered

- **Two separate code paths, no shared abstraction.** Rejected: changes to pass orchestration would happen twice; comparing reference PT to a real-time pipeline becomes harder when tonemapper, output stage, and RNG seeding are accidentally divergent.
- **Full render-graph compiler in v1.** Rejected: months of work, edge cases, and the value only earns out at scale we won't have for some time.

## Consequences

- **Positive:** one mental model and one extension point; `docs/specs/` algorithms add or compose passes without touching the framework; reference and real-time share tonemapping, output, and seed mechanics; the three constraints make a future graph compiler tractable.
- **Negative:** barriers and resources are written by hand. For ~15 passes this is explicit code an agent can read; at much larger scale it becomes a graduation trigger.
- **Follow-ups:** `Pipeline::resetHistory()` is the single mechanism that clears `History` resources on camera change, setting change, scene reload, and swapchain resize.

## Trigger to reopen

The pass count across all pipelines grows beyond what hand-written barriers and resource maps comfortably track (rough threshold: ~50 passes / ~3 distinct pipelines), or pass scheduling across queues becomes a research target.
