# ADR-0009: Reference path tracer is a runtime-switchable peer pipeline

- **Status:** Accepted
- **Date:** 2026-05-29
- **Related:** [ADR-0006](0006-lightweight-pipeline.md), [ADR-0010](0010-megakernel-pt-with-wavefront-future.md), [architecture §7](../architecture.md#7-render-layer-srcrender)

## Context

The original framing imagined the reference path tracer as a *headless-only* mode that produced EXRs for ground-truth comparison, with the real-time ReSTIR pipeline as the interactive viewer experience. In practice, research workflow benefits from being able to *look at* the reference renderer's progressive convergence interactively — to compare it against the real-time renderer in the same session, eyeball noise vs. bias, and save the current state to disk on demand.

## Decision

The reference path tracer ships as a **`ReferencePathTracerPipeline`** that is a runtime-switchable peer of the `RealtimeReSTIRPipeline`. Both pipelines run in the viewer; the user toggles between them via an ImGui pipeline switcher.

The reference pipeline displays the current accumulation buffer in the window each frame. ImGui exposes a **Reset** button (camera or setting changes reset automatically) and a **Save EXR** button that writes the current accumulation (pre-tonemap) plus a sidecar JSON of every setting used. Output is reproducible by construction.

Headless mode is preserved and now defined as a `HeadlessRunner` driving the same `Pipeline::execute` — not a separate code path. Batch sweeps reuse the in-app code.

## Alternatives considered

- **Headless-only reference path.** Rejected: gives up the research UX win of interactive visual comparison; duplicates rendering logic across interactive and batch.
- **Reference PT as a debug mode inside the real-time pipeline.** Rejected: conflates two distinct algorithms inside one Pipeline; harder to compare cleanly; couples reset semantics that should be independent.

## Consequences

- **Positive:** identical rendering code drives interactive and headless; mode switch is one ImGui control; saving a reference EXR is a button-press from any session; reference and real-time share tonemapper, output stage, and RNG seeding by construction.
- **Negative:** the viewer always pays the cost of being able to display either pipeline (negligible).
- **Follow-ups:** `Pipeline::resetHistory()` is the single mechanism for both pipelines' "reset" semantics (camera, setting, scene reload, swapchain resize); Save EXR writes the accumulation buffer with a sidecar JSON of all settings.

## Trigger to reopen

A use case requires running both pipelines simultaneously (e.g., side-by-side comparison view) rather than switching between them, prompting a split into separate concurrent pipelines.
