# src/shader — Shader & Pipeline layer

Turns Slang sources into Vulkan pipelines and Shader Binding Tables. See [ADR-0002](../../docs/adr/0002-slang-shader-language.md) and [ADR-0004](../../docs/adr/0004-staged-shader-hot-reload.md).

## Purpose

The shader layer is the seam between *what an algorithm needs* and *what Vulkan can run*. It owns the Slang compiler session, the compile-and-pipeline pipeline, the SBT layout, the descriptor-set-layout inference from Slang reflection, and the hot-reload registry.

It is the only layer that talks to Slang. Layers above ask for a `ShaderRequest` and receive a `Pipeline`.

## The one invariant this layer protects

**No shader source path or specialization constant is set above this layer.** Passes describe what they need via `ShaderRequest`; this layer produces a pipeline.

Why: keeps Slang's vocabulary (modules, entry points, generic bindings) and Vulkan's vocabulary (descriptor sets, SBT records) localized to one layer. Pass authors do not write descriptor binding numbers; they trust reflection.

## Public extension points

- `ShaderRequest` — entry points (raygen / miss / closesthit / anyhit / intersection for RT, `main` for compute), specialization constants, **Slang generic type bindings**, defines, content hash.
- `CompiledModule` — SPIR-V + reflection blob; cached on disk under `.cache/shaders/`.
- `RayTracingPipelineDesc { raygen, miss[], hitGroups[], maxRecursion, payloadSize }` → `Pipeline` with auto-built SBT.
- `ComputePipelineDesc { entry, specializationConstants }` → `Pipeline`.
- `ShaderRegistry` — tracks `ShaderRequest → CompiledModule → Pipeline` lineage; `reloadAll()` recompiles every live request at a frame boundary.

## To add X, do Y

| To add… | Do this |
|---|---|
| A new shader entry point | Add it to the `ShaderRequest` for the pass that uses it. The reflection pass will pick up its bindings; no manual descriptor wiring needed. |
| A new generic binding to vary an algorithm (e.g., swap BSDF) | Pass it in `ShaderRequest::genericBindings`. Slang resolves; reflection picks up resulting bindings. |
| A new SBT layout (additional miss / hit group) | Update `RayTracingPipelineDesc` for the pass; auto-built from reflection. Do not hand-edit SBT byte offsets. |
| A new ray payload type | Define it in a Slang module under `shaders/`; reference it from the integrator interface. The shader layer respects the size declared via `payloadSize`. |
| File-watcher hot-reload | Currently deferred (v2). See [ADR-0004](../../docs/adr/0004-staged-shader-hot-reload.md). |

## Deliberately absent

- No DSL on top of Slang.
- No per-shader scripting (Lua / Python).
- No runtime shader graph editor.

## See also

- [`docs/architecture.md` §5](../../docs/architecture.md#5-shader--pipeline-layer-srcshader)
- [`shaders/README.md`](../../shaders/README.md) — the shader-source side of the contract
