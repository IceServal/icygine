# Glossary

Single source of definitions for terms used across the codebase, docs, and ADRs. If a term is missing, add it here in the same change that introduces it.

## Project-specific

**AnyPass** — type-erased holder used by `Pipeline` to store any value satisfying the `PassLike` concept. Provides `name / declare / compile / record / onGui` via a function-pointer table; no virtual dispatch. See [ADR-0007](adr/0007-concept-anypass.md).

**Bindless table** — the single, descriptor-indexed Vulkan descriptor set holding all textures and storage buffers used by shaders. Materials and lights reference assets by integer index into this table.

**FrameContext** — the per-frame, read-only parameter bundle passed to every `Pass::record`: frame index, camera (current + previous), scene tables (read-only views), per-frame constant buffer, debug flags. Invariant 3.

**Graduation seam** — a design choice that lets a v1 abstraction be replaced or extended by a more powerful one with minimal code change. The Pipeline / Pass abstraction has three: resources by name, barriers emitted only by `Pipeline::execute`, and a read-only `FrameContext`. These are what would let a future render-graph compiler take over.

**History resource** — a resource whose contents survive across frames (ping-pong rotated as needed). Used by SVGF, ReSTIR reservoirs, and reference PT accumulation. Cleared by `Pipeline::resetHistory()` on camera move, setting change, or scene reload.

**ICY_CHECK** — the project's single assert macro. Used for Vulkan return codes, schema validation, shader compile, asset load. Never silent failure.

**Layer (icygine layer)** — one of `rhi`, `shader`, `scene`, `render`, `app`. Strict downward dependencies: a layer includes only from layers below it, never from layers above or sideways.

**Megakernel path tracer** — a path tracer where the entire bounce loop runs inside one `traceRays` invocation. Simple to write, but suffers GPU divergence. v1's `ReferencePathTracerPipeline` is a megakernel. Contrast: wavefront path tracer.

**Pass** — a unit of GPU work with declared inputs and outputs. In code: any struct satisfying the `PassLike` concept. Composed into a `Pipeline`.

**Pipeline (icygine Pipeline)** — an ordered list of Passes plus a named resource map. Two pipelines ship in v1: `ReferencePathTracerPipeline` and `RealtimeReSTIRPipeline`. Not to be confused with `VkPipeline`, which is owned by the shader layer.

**Pipeline switcher** — the ImGui control that toggles the active `Pipeline` at runtime.

**Radiance** (Slang type alias) — the per-ray color value carried by the renderer. Currently `float3` (RGB). Used everywhere instead of bare `float3` to keep a future spectral migration tractable. See [ADR-0005](adr/0005-rgb-with-spectral-interfaces.md).

**Save-EXR** — the ImGui button (and CLI equivalent) that writes the current accumulation buffer of the reference PT to disk as an OpenEXR plus a sidecar `.json` of every setting used. Makes runs reproducible by construction.

**Scene::sync()** — the single point of host→device data motion per frame. Uploads any host-side changes to scene tables, rebuilds the TLAS, and rotates `prevTransform ← currTransform`. Invariant 2.

**Wavefront path tracer** — a path tracer whose bounce loop is split into multiple GPU dispatches with persistent ray queues. Much better GPU utilization than a megakernel, at the cost of multi-dispatch orchestration. Planned for v2; v1 interfaces are designed so the algorithm code is reusable. See [ADR-0010](adr/0010-megakernel-pt-with-wavefront-future.md).

## Graphics / Vulkan

**Acceleration Structure (AS)** — a Vulkan object that accelerates ray-geometry intersection queries. Two kinds: BLAS (bottom-level, holds geometry) and TLAS (top-level, holds instances of BLASes).

**BLAS** — Bottom-Level Acceleration Structure. Built per `Mesh` once at scene load; never rebuilt in v1.

**TLAS** — Top-Level Acceleration Structure. Holds instance records pointing at BLASes with transforms. Rebuilt every frame in v1 with `FAST_BUILD`.

**SBT** — Shader Binding Table. A Vulkan buffer holding shader group handles and per-group records, used by `vkCmdTraceRaysKHR` to dispatch raygen, miss, and hit shaders. Auto-built by the shader layer from Slang reflection.

**RHI** — Render Hardware Interface. The thin Vulkan wrapper layer (`src/rhi/`). Not a multi-API abstraction; see [ADR-0001](adr/0001-vulkan-only-rhi.md).

**VMA** — VulkanMemoryAllocator. The library used for all buffer and image allocation.

**volk** — the meta-loader used for Vulkan function dispatch.

**Slang** — the shader language used by the project. Compiles to SPIR-V. See [ADR-0002](adr/0002-slang-shader-language.md).

**SPIR-V** — the binary intermediate representation Vulkan consumes for shaders.

**glTF** — the asset interchange format used for meshes and materials. v2.0.

**JSONC** — JSON with comments (and trailing commas). The project's scene/config file format. See [ADR-0003](adr/0003-jsonc-scene-config.md).

## Algorithms

**Path tracing (PT)** — Monte Carlo rendering algorithm that traces light paths through the scene and integrates radiance. The reference algorithm against which others are validated.

**MIS** — Multiple Importance Sampling. Weighted combination of samples from different sampling strategies (e.g., BSDF sampling vs light sampling) to reduce variance.

**NEE** — Next-Event Estimation. The direct-lighting sampling strategy that explicitly samples light sources at every path vertex.

**Russian Roulette (RR)** — probabilistic path termination used to bound path length without introducing bias.

**ReSTIR** — Reservoir-based Spatiotemporal Importance Resampling. A family of algorithms for sample reuse across pixels and frames. Variants: DI (direct illumination), GI (global illumination), PT (full path).

**Reservoir** — the per-pixel weighted-sample data structure ReSTIR maintains across frames. Stored in `History` resources.

**SVGF** — Spatiotemporal Variance-Guided Filtering. A real-time denoiser that combines temporal accumulation with variance-aware A-trous wavelet filtering.

**NRD** — NVIDIA Real-time Denoisers. A reference suite of denoisers; "NRD-style" refers to similar architectures (not the library itself).

**G-buffer** — a set of screen-space buffers holding per-pixel geometry attributes (position, normal, motion vector, material id, etc.). In icygine the G-buffer is produced by ray-traced primary visibility (not rasterization).

**BSDF / BRDF** — Bidirectional (Reflectance) Distribution Function. The material's scattering model. Behind a Slang `interface` so variants can be swapped via generic binding.

**Integrator** — the shader logic that drives the path bounce loop and accumulates radiance. Behind a Slang `interface`.

**Sampler** (renderer sense) — the low-discrepancy sequence provider (Halton, Sobol, blue noise, …). Not to be confused with `VkSampler`.

**Tone mapper** — the function mapping HDR radiance to displayable LDR values (e.g., ACES). Behind a Slang `interface`.

## Documentation artifacts

**ADR** — Architecture Decision Record. A short numbered Markdown file in `docs/adr/` capturing a decision, alternatives, and rationale. Ratified ADRs are not edited; reopen by writing a superseding ADR.

**Spec** (algorithm spec) — a `docs/specs/` document describing an algorithm precisely enough for a golden-image regression test. A spec earns a golden test.

**Skill** (project-local) — a multi-step workflow captured in `.claude/skills/` so agents can invoke it consistently. Graduation criterion: explained the same workflow to an agent twice.
