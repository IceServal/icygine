# shaders/

Slang source for every shader in icygine. Compiled to SPIR-V by the shader layer ([`src/shader/`](../src/shader/README.md)). See [ADR-0002](../docs/adr/0002-slang-shader-language.md).

## Layout

Mirror `src/render/` by folder so the host code for a pass and its shader live at parallel paths. Example:

```
src/render/restir_di/         shaders/restir_di/
src/render/svgf/              shaders/svgf/
src/render/reference_pt/      shaders/reference_pt/
shaders/scene_interface.slang     ← the scene contract (read by every shader)
shaders/interfaces/              ← BSDF, Integrator, Sampler, Rng, Light, ToneMapper Slang interfaces
shaders/bsdf/                    ← BSDF implementations
shaders/integrator/              ← Integrator implementations
shaders/sampler/                 ← Sampler implementations
shaders/common/                  ← shared math, color, RNG primitives
```

## Conventions

- **Module per concept.** A BSDF lives in `shaders/bsdf/<name>.slang` and implements the `BSDF` interface. An integrator lives in `shaders/integrator/<name>.slang`. Don't bundle multiple concepts in one module.
- **Generic bindings, not `#define`.** Variation is expressed by Slang generics ([ADR-0002](../docs/adr/0002-slang-shader-language.md)); `#define` is for build-time constants only.
- **`Radiance` and `Throughput`, not `float3`.** Radiance-carrying values use the Slang aliases defined in `shaders/common/radiance.slang`. Bare `float3` for radiance is rejected in review ([ADR-0005](../docs/adr/0005-rgb-with-spectral-interfaces.md)).
- **No descriptor binding numbers by hand.** Slang reflection produces the binding layout; the shader layer wires it. Author shaders against module-level resource declarations only.
- **One entry point per role.** A raygen shader has one `[shader("raygeneration")] void main()`; a miss shader has one `void main(inout Payload)`. Hit groups are declared in `RayTracingPipelineDesc`, not by shader-name pattern matching.

## The scene contract

`shaders/scene_interface.slang` is the contract by which shaders read scene data. It mirrors the GPU table layout owned by [`src/scene/`](../src/scene/README.md). Changes to GPU table layout must update both sides in the same commit.

## Interface modules

`shaders/interfaces/` defines Slang `interface`s for the swappable algorithm components:

- `BSDF` — `evaluate`, `sample`, `pdf`. Returns `Radiance`.
- `Integrator` — drives the bounce loop. Reusable from megakernel raygen and (planned, v2) wavefront passes — see [ADR-0010](../docs/adr/0010-megakernel-pt-with-wavefront-future.md).
- `Sampler` — Halton, Sobol, blue-noise.
- `Rng` — stateless or stateful, per-pixel seeded.
- `LightSampler` — picks a light and a sample on it.
- `ToneMapper` — final RGB mapping.

Each interface has an "implementing a new variant" checklist at the top of its module.

## Hot-reload

Compile is exposed as a repeatable step by the shader layer ([ADR-0004](../docs/adr/0004-staged-shader-hot-reload.md)). A failed compile keeps the last-good pipeline; the Slang diagnostic appears verbatim in the ImGui shader error panel.

## See also

- [`src/shader/README.md`](../src/shader/README.md) — the host-side compiler / SBT / reflection wiring
- [`src/scene/README.md`](../src/scene/README.md) — the scene table layout the contract reflects
- [`docs/architecture.md` §5](../docs/architecture.md#5-shader--pipeline-layer-srcshader)
