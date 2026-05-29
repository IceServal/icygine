# src/render — Render layer (Pipeline + Pass + algorithms)

The Pipeline + Pass abstraction and the algorithm implementations (integrators, ReSTIR, denoisers). This is where research lives.

## Purpose

The render layer composes `Pass`es into `Pipeline`s and executes them per frame. It owns the resource registry (named transient and history buffers), the barrier emission between passes, and the per-frame `FrameContext`. It does not own Vulkan handles directly — those come from `src/rhi/` — and it does not own shader compilation — that comes from `src/shader/`.

## The one invariant this layer protects

**Passes communicate only through declared resources and the `FrameContext`.** No mutable global state, no sideways calls between passes.

Combined with the other two invariants this enforces:

1. Barriers between passes are emitted only by `Pipeline::execute` ([ADR-0006](../../docs/adr/0006-lightweight-pipeline.md), Invariant 1).
2. `FrameContext` is read-only to passes except their own slot in the per-frame constant buffer (Invariant 3).

Together these are the "graduation seam" that lets a future render-graph compiler take over without rewriting pass code.

## Public extension points

- `PassLike` concept — any struct with `name()`, `declare(PassBuilder&)`, `compile(ShaderRegistry&)`, `record(CommandEncoder&, const FrameContext&)`, and an optional `onGui()` qualifies. No base class. See [ADR-0007](../../docs/adr/0007-concept-anypass.md).
- `AnyPass` — type-erased holder Pipeline stores passes in. Function-pointer table, no virtual.
- `Pipeline` — ordered list of `AnyPass` plus a `ResourceRegistry`. `addPass`, `build`, `execute`, `resetHistory`.
- `PassBuilder` — used inside `Pass::declare` to declare read/write resource bindings by name.
- `ResourceRegistry` — named resources with `Transient` or `History` persistence and `SwapchainSized` / `Fixed` / `Ratio` sizing.
- `FrameContext` — frame index, camera (current + previous), `SceneTables` view (read-only), per-frame constant buffer, debug flags.

### Concrete pipelines in v1

- `ReferencePathTracerPipeline` — `[ AccumulatePT, Tonemap, Display ]`. See [ADR-0009](../../docs/adr/0009-reference-pt-peer-pipeline.md), [ADR-0010](../../docs/adr/0010-megakernel-pt-with-wavefront-future.md).
- `RealtimeReSTIRPipeline` — `[ RTGBuffer, ReSTIR_DI_Initial, ReSTIR_DI_Temporal, ReSTIR_DI_Spatial, Shade, SVGF_TemporalAccum, SVGF_ATrous, Tonemap, Present ]`.

### Algorithm extension via Slang interfaces

BSDFs, integrators, samplers, light samplers, RNGs, and tone mappers each live behind a Slang `interface`. Swapping is a generic binding in the `ShaderRequest`. The C++ side typically does not change when a new algorithm variant is added.

Radiance values use the `Radiance` Slang alias, never bare `float3`; see [ADR-0005](../../docs/adr/0005-rgb-with-spectral-interfaces.md).

## To add X, do Y

| To add… | Do this |
|---|---|
| A new pass (e.g., a different ReSTIR spatial filter) | Write a struct that satisfies `PassLike`; declare resources by name; request a shader via `ShaderRequest`; expose knobs via `onGui()`. Wire it into the pipeline that hosts it. Update the host pipeline's pass list comment. |
| A new BSDF | Implement the Slang `BSDF` interface in `shaders/`. Register the binding key. No C++ render-layer change required for the common case. |
| A new integrator | Implement the Slang `Integrator` interface; bind it via `ShaderRequest` from the reference pipeline. |
| A new pipeline (e.g., `ReSTIR_GI`, `WavefrontPathTracerPipeline`) | Subclass-free: write a function or struct that builds a `Pipeline` and registers it with the viewer's switcher. Add an entry in the JSON Schema `render.pipeline` enum. |
| A barrier between passes | Stop. Barriers between passes are emitted by `Pipeline::execute`. If you find yourself wanting one inside `Pass::record`, the resource declaration is probably wrong. |

## Deliberately absent

- No automatic graph compiler (graduation goal — [ADR-0006](../../docs/adr/0006-lightweight-pipeline.md)).
- No pass-level async / multi-queue scheduling.
- No shader graph editor.
- No scriptable passes.

## See also

- [`docs/architecture.md` §7](../../docs/architecture.md#7-render-layer-srcrender)
- [`shaders/README.md`](../../shaders/README.md)
