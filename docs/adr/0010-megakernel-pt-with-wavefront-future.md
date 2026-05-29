# ADR-0010: v1 path tracer is a megakernel; wavefront PT is a planned v2

- **Status:** Accepted
- **Date:** 2026-05-29
- **Related:** [ADR-0002](0002-slang-shader-language.md), [ADR-0006](0006-lightweight-pipeline.md), [ADR-0009](0009-reference-pt-peer-pipeline.md)

## Context

A "megakernel" path tracer runs the entire bounce loop inside one `traceRays` invocation. It is simple to write and ideal for v1, but suffers GPU divergence (paths take different branches per bounce; the warp/wave stalls on the slowest path).

A "wavefront" path tracer (Laine et al. 2013, used by production renderers) splits the bounce loop across multiple GPU dispatches with persistent ray queues per bounce or per material. GPU utilization is much higher, but the orchestration cost is real: queue compaction, sorting, multi-pass dispatch, and per-bounce reservoir / temp state.

The maintainer has stated wavefront PT as a v2 goal. v1 must not paint the architecture into a corner that would make the migration a rewrite.

## Decision

v1 ships the reference path tracer as a **megakernel raygen shader**. The bounce loop lives entirely inside the raygen, calling Slang-interface'd `Integrator`, `BSDF`, `Sampler`, `Rng`, and `PathVertex` types — none of which assume megakernel orchestration.

A future `WavefrontPathTracerPipeline` will be a separate `Pipeline` in `src/render/` composing multiple `Pass`es (initial samples / shading / continuation / compaction / …). It will **reuse the same Slang interfaces** for the algorithm code (BSDF evaluation, light sampling, RNG, path-vertex state); only the orchestration changes.

## Alternatives considered

- **Build wavefront in v1.** Rejected: substantial up-front complexity (queue management, compaction, multi-dispatch) for a project whose v1 goal is RT algorithm prototyping, not GPU-occupancy engineering.
- **Lock to megakernel forever.** Rejected: contradicts the maintainer's stated v2 goal; wavefront is the standard production architecture for path tracing.
- **Hybrid (megakernel with optional split passes).** Rejected: half-builds the abstraction; adds complexity without delivering wavefront's utilization win.

## Consequences

- **Positive:** v1 has a small, simple path tracer to validate against; algorithm code (BSDFs, samplers, light sampling, RNG) is reused unchanged in v2; the design decision is captured before code lands.
- **Negative:** v1 PT will have suboptimal GPU occupancy on divergent scenes; acceptable for a research reference where convergence speed matters less than correctness and clarity.
- **Follow-ups:** Slang interfaces (`Integrator`, `BSDF`, `Sampler`, `Rng`, `PathVertex`) are defined in `shaders/` such that they are equally usable from a megakernel raygen and from per-bounce compute dispatches.

## Trigger to reopen

A research target requires GPU occupancy measurements that only wavefront can deliver, or v2 development begins — at which point a `WavefrontPathTracerPipeline` is added and this ADR is superseded by a "wavefront PT shipped" ADR.
