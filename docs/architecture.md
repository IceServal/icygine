# icygine — Architecture

> The canonical design document. Distilled from the original brainstorming session.
> If this disagrees with `CLAUDE.md`, this document wins on detail and `CLAUDE.md` wins on rules-of-the-road. Disagreements between this file and ratified ADRs in `docs/adr/` are resolved by the ADR.

---

## 1. Overview

`icygine` is a Vulkan hardware ray tracing renderer built as a **research framework**. Its sole purpose is to let the maintainer prototype and compare state-of-the-art RT algorithms quickly: reference path tracing with sampling / MIS variants, the ReSTIR family (DI, GI, PT), and SVGF-style real-time denoising.

It is not a commercial engine. The deliberate non-goals (see §13) keep scope tight enough that AI coding agents can do most of the implementation work against a small, legible architecture.

### Success criteria

- A new RT algorithm variant can be added by composing existing passes and Slang interfaces — no architecture changes required for the common case.
- The reference path tracer's output is bit-stable for fixed seeds and serves as the ground truth all other algorithms are validated against.
- An AI agent landing in any subsystem can navigate it from the layer `README.md` alone, without reading unrelated layers.

### Out of scope

See §13 and `docs/adr/0011-non-goals.md`.

---

## 2. Stack

| Concern | Choice | ADR |
|---|---|---|
| Language | C++20 | — |
| Build | CMake | — |
| Dependency acquisition | CPM.cmake (Vulkan SDK + Slang located via `find_package`) | — |
| Graphics API | Vulkan only (NV primary, AMD best-effort) | [0001](adr/0001-vulkan-only-rhi.md) |
| Vulkan loader | volk | — |
| Vulkan allocator | VulkanMemoryAllocator (VMA) | — |
| Shader language | Slang → SPIR-V | [0002](adr/0002-slang-shader-language.md) |
| Windowing | GLFW | — |
| Debug UI | Dear ImGui | — |
| Asset import | glTF 2.0 via cgltf | — |
| Scene/config format | JSONC + JSON Schema | [0003](adr/0003-jsonc-scene-config.md) |
| HDR output | OpenEXR (tinyexr) | — |
| LDR output | PNG (stb_image_write) | — |

---

## 3. Repository layout

```
icygine/
├── CMakeLists.txt
├── cmake/                       # CPM.cmake, find modules (FindSlang, etc.)
├── CLAUDE.md                    # agent contract (root)
├── AGENTS.md                    # cross-tool agent redirect
├── README.md                    # human-facing
├── .claude/skills/              # graduated, project-local agent workflows
├── docs/
│   ├── architecture.md          # this file
│   ├── glossary.md
│   ├── coding-standards.md
│   ├── adr/                     # 0000-template.md + ratified ADRs
│   ├── specs/                   # algorithm specs (one per golden-tested variant)
│   └── schemas/                 # JSON Schemas (scene.schema.json, …)
├── src/
│   ├── rhi/                     # layer 1 (lowest) — Vulkan wrapper
│   ├── shader/                  # layer 2 — Slang compile, pipeline + SBT build
│   ├── scene/                   # layer 3 — assets, materials, BLAS/TLAS, tables
│   ├── render/                  # layer 4 — Pipeline + Pass, integrators, ReSTIR, denoisers
│   └── app/                     # layer 5 (highest) — window, ImGui, headless, main
├── shaders/                     # Slang source, mirrors src/render/
├── assets/                      # small test scenes (or out-of-tree per config)
├── tests/
│   ├── unit/                    # GoogleTest, no GPU
│   └── golden/                  # GPU-required EXR regression
└── tools/
    └── compare_exr.py
```

Each `src/<layer>/` has a `README.md` stating: purpose, the one invariant the layer protects, public extension points, and "to add X, do Y."

`shaders/` mirrors `src/render/` by folder so an agent jumping between a pass's host code and its shader has a trivial mapping.

**Layer rule:** a layer may include from layers *below*; never from layers above or sideways. Verified by `#include` discipline plus a small CMake check (to be added in the implementation phase).

---

## 4. RHI layer (`src/rhi/`)

A thin, opinionated Vulkan wrapper. *Not* a multi-API abstraction (see [ADR-0001](adr/0001-vulkan-only-rhi.md)).

**One invariant:** *no `Vk*` types appear above this layer.* Everything is wrapped in `rhi::` handles.

### Boot path

- `volk` for the Vulkan loader.
- VMA for all buffer and image allocation.
- Required device features are a single constant: `VK_KHR_acceleration_structure`, `VK_KHR_ray_tracing_pipeline`, `VK_KHR_ray_query`, `VK_KHR_buffer_device_address`, `VK_KHR_deferred_host_operations`, `VK_KHR_swapchain`, `VK_KHR_synchronization2`, descriptor indexing, timeline semaphores, scalar block layout. Missing any → fail at startup with a precise message.

### Core abstractions

- `Device` — instance, physical/logical device, queues, VMA, descriptor pools.
- `Buffer`, `Image`, `Sampler` — RAII handles around VMA allocations. `Image` carries its current layout.
- `AccelStructure` — wraps BLAS or TLAS (discriminated). Owns scratch buffer policy.
- `Pipeline` — opaque to upper layers; *built by the shader layer*, owned through here.
- `CommandEncoder` — records into a `VkCommandBuffer`; exposes `traceRays`, `dispatch`, `copy`, `barrier(...)`, `beginDebugLabel`, `writeTimestamp`. The barrier helper is the **only** place `VkImageMemoryBarrier2` is constructed.
- `Frame` — per-frame command buffers, fences, timeline values, frame-indexed descriptor allocators. `acquire / submit / present`.
- `BindlessTable` — one big descriptor-indexed set for textures and storage buffers; materials/lights index into this. Removes per-pass descriptor-set churn for asset data.

### Validation & debugging

- Validation layers always on in `Debug` and `RelWithDebInfo`; off in `Release`.
- `VK_EXT_debug_utils` labels wrap every pass — visible in RenderDoc / Nsight by name.
- `ICY_CHECK(vkresult)` macro; never silent failure.

### Deliberately absent

No render pass / framebuffer abstraction (dynamic rendering only). No descriptor-set-layout cache above bindless. No multi-queue scheduling in v1 (graphics + compute on one queue; transfer queue used only for asset upload).

---

## 5. Shader & Pipeline layer (`src/shader/`)

Turns Slang sources into Vulkan pipelines and Shader Binding Tables.

**One invariant:** *no shader source path or specialization constant is set above this layer.* Passes describe what they need; this layer produces a pipeline.

### Slang integration

- Link `slang` as a runtime library (also usable offline at build time).
- One `SlangSession` per app run, configured with the `shaders/` search path and Vulkan/SPIR-V target.
- All compilation goes through `compile(ShaderRequest) → CompiledModule`. `ShaderRequest` carries: entry points (raygen / miss / closest-hit / any-hit / intersection for RT, `main` for compute), specialization constants, **Slang generic type bindings** (the killer feature — e.g. `Integrator=PathTracer`, `BSDF=DisneyBRDF`), defines, and a content hash of inputs.
- **Disk cache** keyed on hash: SPIR-V + reflection blob written to `.cache/shaders/`. Automatic invalidation via hash.

### Reflection-driven binding

Slang reflection gives us descriptor set/binding layouts directly. The shader layer builds `VkDescriptorSetLayout`s automatically from reflection; passes don't write binding numbers by hand. A small `PipelineLayout` cache deduplicates layouts.

### Pipeline construction

- `RayTracingPipelineDesc { raygen, miss[], hitGroups[], maxRecursion, payloadSize }` → `Pipeline` + auto-built **SBT**. SBT layout follows reflection so adding a hit group doesn't mean hand-editing offsets.
- `ComputePipelineDesc { entry, specializationConstants }` → `Pipeline`.

### Hot-reload (staged — see [ADR-0004](adr/0004-staged-shader-hot-reload.md))

- `ShaderRegistry` tracks `ShaderRequest → CompiledModule → Pipeline` lineage.
- `ShaderRegistry::reloadAll()` recompiles every live request; on success swaps pipelines/SBTs at a frame boundary; on failure logs the diagnostic and keeps the last-good pipeline. The renderer never sees a partially-reloaded state.
- v1: ImGui button + hotkey. File watcher deferred.

### Graduation seam

Passes ask for named shader requests; inputs are reflection-described. A future render-graph compiler can build the descriptor set + barrier graph from the same metadata without touching pass code.

---

## 6. Scene & Acceleration layer (`src/scene/`)

Loads assets, holds the scene state, builds and maintains BLAS/TLAS, exposes bindless-indexed geometry/material/light tables for shaders.

**One invariant:** *the GPU representation is the source of truth during a frame.* The host-side `Scene` is the editable mirror; `Scene::sync()` reconciles them before render.

### Import & on-disk model

- glTF 2.0 via `cgltf`. The importer copies into our internal types; `cgltf_*` objects do not outlive the importer.
- Scene/config file (JSONC, validated by [`docs/schemas/scene.schema.json`](schemas/scene.schema.json)) has two top-level sections:

```jsonc
{
  // composition — defines geometry, transforms, lights, camera
  "scene":  { "assets": [...], "instances": [...], "lights": [...], "camera": {...} },
  // render settings — algorithm choice and knobs
  "render": { "integrator": "...", "spp": 1, "restir": {...}, "denoiser": {...}, "output": {...} }
}
```

Splitting them lets batch sweeps vary `render` without re-touching `scene` (no BLAS rebuild between sweep samples).

### Core types

- `Mesh` — vertex/index buffers (SoA), one `BLAS` per mesh, built once at load. Vertex layout fixed: position, normal, tangent, uv0. Extras in side buffers.
- `Material` — PBR metallic-roughness baseline: base color, metallic, roughness, normal map, emissive. Flat GPU array indexed by `materialId`. Texture handles are bindless indices.
- `Instance` — `{ meshId, materialId, transform, prevTransform, flags }`. Per-frame transforms here; `prevTransform` powers motion vectors.
- `Light` — point / directional / area (mesh-area). Flat GPU array; ReSTIR DI samples directly over it.
- `Camera` — view/proj + previous view/proj for reprojection; jitter for temporal accumulation.

### TLAS strategy

- **BLAS:** built once at load, never rebuilt.
- **TLAS:** rebuilt every frame with `FAST_BUILD` (cheap for thousands of instances). No refit, no compaction in v1. If profiling later shows TLAS rebuild as a hotspot, an ADR-gated change moves to `UPDATE`.

### GPU-side tables (read by every shader)

- One bindless geometry buffer-of-buffers (per-instance vertex/index buffer device addresses).
- One material table, one light table, one instance table — all in SSBOs at known descriptor slots.
- This is *the* shader-side contract; documented in `shaders/scene_interface.slang` and mirrored in `src/scene/README.md`.

### Deliberately absent

No scene graph hierarchy (flat instance list — transforms baked at config-load). No LOD, no streaming, no virtual texturing, no async builds.

---

## 7. Render layer (`src/render/`)

The Pipeline + Pass abstraction (see [ADR-0006](adr/0006-lightweight-pipeline.md)) and the algorithm implementations.

**One invariant:** *passes communicate only through declared resources and the `FrameContext`.* No mutable global state, no sideways calls between passes.

### Core types — concept + type erasure, no virtual ([ADR-0007](adr/0007-concept-anypass.md))

```cpp
// A Pass is anything that satisfies this concept.
template <typename T>
concept PassLike = requires(T& t, PassBuilder& b, ShaderRegistry& sr,
                            CommandEncoder& cmd, const FrameContext& ctx) {
    { t.name() }           -> std::convertible_to<std::string_view>;
    { t.declare(b) }       -> std::same_as<void>;
    { t.compile(sr) }      -> std::same_as<void>;
    { t.record(cmd, ctx) } -> std::same_as<void>;
};  // onGui() detected via a trait; default no-op.

// Type-erased holder used by Pipeline — function-pointer table, no vtable.
struct AnyPass {
    void*               state;
    const PassFnTable*  fns;
};

struct Pipeline {
    std::vector<AnyPass>  passes;
    ResourceRegistry      resources;

    template <PassLike T> void addPass(T&& p);
    void build(Device&, ShaderRegistry&);
    void execute(CommandEncoder&, FrameContext&);
    void resetHistory();   // zeros all History resources; used on camera/setting/scene change
};
```

Cross-cutting concerns (GUI knobs, reload tracking, timing) attach as **mixin helpers** via `[[no_unique_address]]` members or `using` aliases. Not via base classes.

### The three graduation constraints ([ADR-0006](adr/0006-lightweight-pipeline.md))

Enforced by the abstraction itself:

1. Passes read/write resources **by name** via `PassBuilder`. Never raw `VkImage` from outside.
2. **All barriers between passes** are emitted by `Pipeline::execute` via the RHI barrier helper — never inside `Pass::record`. (Read-modify-write *within* a pass is fine and stays inside the pass.)
3. `FrameContext` is read-only to passes except their own slot in the per-frame constant buffer.

Together, these are what makes a future render-graph compiler a graduation, not a rewrite.

### Resource lifetimes (explicit)

A `Pipeline` declares its resource set up front:

| Field | Values |
|---|---|
| `name` | string identifier (the contract) |
| `format` | `VkFormat` |
| `size` | `SwapchainSized` \| `Fixed(w, h)` \| `Ratio(swapchain, 1/2)` |
| `persistence` | `Transient` (lifetime within frame) \| `History` (survives across frames) |

Allocation happens once at `build()`. No per-frame churn.

### Two pipelines in v1 ([ADR-0009](adr/0009-reference-pt-peer-pipeline.md))

Both are **runtime-switchable peers in the viewer** (toggle in ImGui) and both are runnable headless.

**`ReferencePathTracerPipeline`** — `[ AccumulatePT, Tonemap, Display ]`

- Megakernel raygen drives the bounce loop using Slang-interface'd `Integrator` / `BSDF` / `Sampler` / `Rng`.
- `Accumulation` is a `History` resource: each frame adds a sample; `frameIndex` divides on display.
- Reset triggers: camera move, setting change, scene reload, explicit "Reset" button. One mechanism — `Pipeline::resetHistory()` — used identically by both pipelines.
- ImGui: max bounces, RR, light/BSDF sampling toggles, sample-count cap, **Reset**, **Save EXR** (writes the current accumulation pre-tonemap plus a sidecar `.json` of every setting).
- **Wavefront-ready** ([ADR-0010](adr/0010-megakernel-pt-with-wavefront-future.md)): every interface used here is the same one a future `WavefrontPathTracerPipeline` will use. v1 megakernel; v2 wavefront reuses interfaces in a queue-based multi-dispatch shape.

**`RealtimeReSTIRPipeline`** — `[ RTGBuffer, ReSTIR_DI_Initial, ReSTIR_DI_Temporal, ReSTIR_DI_Spatial, Shade, SVGF_TemporalAccum, SVGF_ATrous, Tonemap, Present ]`

- ReSTIR GI and ReSTIR PT will arrive as sibling pipelines composing more Passes. That composition is the test of whether the abstraction earns its keep.

### Algorithm extension model

BSDFs, integrators, samplers, light samplers, RNGs, and tone mappers each live behind a Slang `interface`. Swapping a BRDF from Lambert to Disney is a **generic binding in the `ShaderRequest`**, not editing the integrator. Variants that earn golden-image regression also earn a `docs/specs/` entry.

Radiance values flow through a `Radiance` Slang type alias (currently `float3`) — see [ADR-0005](adr/0005-rgb-with-spectral-interfaces.md). Spectral migration is a one-type-alias change plus interface signature updates, not a sweep across every shader.

### Deliberately absent

No automatic graph compiler. No pass-level async / multi-queue scheduling. No shader graph editor. No scriptable passes.

---

## 8. App layer (`src/app/`)

The outer shell. The only layer that knows about windows, input, files, and the command line.

**One invariant:** *the same pipelines run in interactive and headless mode.* The app layer differs only in what surrounds them.

### Core types (struct, no inheritance)

- `App` — owns `Device`, `ShaderRegistry`, `Scene`, the active `Pipeline`, and an `AppMode` (interactive | headless). Constructed from a parsed `Config`. One `App::run()`.
- `Window` — GLFW wrapper, surface creation, resize events, swapchain ownership. Headless mode skips this entirely.
- `InputState` — keyboard/mouse → camera controller; ImGui captures first.
- `GuiOverlay` — Dear ImGui setup, dockspace, panels:
  - **Pipeline switcher** (Reference PT ↔ Realtime ReSTIR)
  - **Pass list** — each pass's `onGui()` rendered inline so knobs live next to the pass that owns them
  - **Perf HUD** — per-pass GPU timing via `vkCmdWriteTimestamp` already exposed by `CommandEncoder`
  - **Shader reload** button
  - **Save EXR** button
- `ConfigLoader` — reads JSONC, validates against `docs/schemas/scene.schema.json`, produces a typed `Config`. Errors surface with file/line.
- `HeadlessRunner` — given `mode: "headless"`, runs the chosen pipeline for `N` frames (or until accumulation converges within a tolerance), writes EXR + sidecar JSON of every setting used.
- `OutputWriter` — tinyexr for HDR, stb_image_write for LDR previews. EXR carries scene + settings metadata in its attributes.

### CLI

- `icygine path/to/scene.jsonc` — interactive.
- `icygine path/to/scene.jsonc --headless --frames 4096 --out out.exr` — batch.
- `icygine path/to/scene.jsonc --pipeline reference|realtime` — runtime pipeline override.

### Deliberately absent

No plugin system. No Lua/Python embedding. No remote control / IPC. No multi-window.

---

## 9. Frame walkthrough

### Interactive frame, RealtimeReSTIR pipeline

```
[InputState] ──drives──► [Camera (curr/prev)]
                                │
[GuiOverlay::newFrame] ─knobs─► Pass.onGui() ─writes─► [Pass.knobs_]
                                                          │
[Scene::sync()] ─uploads─► [TLAS rebuild][Instance table][Light table][prevTransform ← currTransform]
                                                          │
[Frame::acquire()] ──► [swapchainImage, frameIdx, timeline value]
                                                          │
[Pipeline::execute(cmd, FrameContext)]
   │  FrameContext = { frameIdx, camera, scene tables (read-only), per-frame CB, debug flags }
   ▼
   for each Pass p:
       Pipeline emits barriers for p's declared inputs   ◄── only place barriers live
       p.record(cmd, ctx)                                ◄── writes only to declared outputs
   │
   ▼
[GuiOverlay::render] ─draws ImGui over the final image
   │
   ▼
[Frame::submit() → present()]
   │
   ▼
[History resources rotate]   // ping-pong for SVGF, reservoirs, motion-vector prev depth
```

### Interactive frame, ReferencePathTracer pipeline

Identical loop, different `Pipeline`. `Pipeline::execute` walks `[ AccumulatePT → Tonemap → Display ]`. `AccumulatePT` reads `frameIdx` from `FrameContext` and *adds* the new sample. Camera or setting changes call `Pipeline::resetHistory()` which zeros `History` resources and resets `frameIdx → 0`. Save-EXR pulls the current accumulation post-`AccumulatePT`, pre-`Tonemap`, writes an EXR plus a sidecar JSON of every setting and the sample count.

### Headless frame

Identical minus `acquire / input / GUI / present`. `HeadlessRunner` drives `Pipeline::execute` directly into an offscreen image, polls a fence, writes the EXR when target spp is reached (or convergence tolerance is met for reference PT).

---

## 10. Three invariants (called out)

These are what the architecture is built to protect. Breaking any one creates compounding problems. If a change touches them, write an ADR first.

1. **Barriers between passes are emitted only by `Pipeline::execute`.** A pass never barriers between itself and another pass; it only barriers within its own work.
2. **`Scene::sync()` is the only host→device data motion per frame.** Passes consume scene tables; they do not upload.
3. **`FrameContext` is read-only to passes** (except a pass's own slot in the per-frame constant buffer).

---

## 11. Error handling

- One assert macro `ICY_CHECK(expr, msg)` — used for all Vulkan returns, schema validation, shader compile, asset load. Failures print: file:line, the failing expression, a human message, and (where relevant) the JSONC path or shader entry point.
- Vulkan validation always on in `Debug` / `RelWithDebInfo`; off in `Release`. Validation messages routed through the same logger.
- Shader compile failures **never crash the running viewer**. `ShaderRegistry` keeps the last-good pipeline; the new error appears in an ImGui panel with the Slang diagnostic verbatim, file:line, and the `ShaderRequest` that triggered it.
- Schema-violated configs fail at load with the JSON path of the bad field.
- Three logging severities: `info`, `warn`, `error`. No `debug` / `trace` layer in v1.

---

## 12. Testing

- **`tests/unit/`** (GoogleTest, runs on CI without a GPU): JSONC schema validation, scene importer (glTF → internal types), camera math, BLAS/TLAS build *inputs* (not Vulkan itself), color/tonemap math, RNG sequences.
- **`tests/golden/`** (GPU required, runs locally and on a self-hosted runner): small set of scenes × pipelines, each producing a reference EXR. `tools/compare_exr.py` does perceptual + numerical diff (relMSE + FLIP) against a checked-in golden EXR with per-scene tolerance. Failures dump diff images.
- **Spec-driven graduation:** when an algorithm earns a `docs/specs/` entry, it gains a golden test. That's the spec-to-test pairing.
- CMake targets: `ctest` runs unit; `ctest -L golden` runs goldens. CI runs unit only by default.

---

## 13. Non-goals

Canonical list lives in [ADR-0011](adr/0011-non-goals.md). Summary:

- Rasterization / hybrid raster pipeline (primary visibility is RT)
- Animation, skinning, physics, audio
- Asset editor / scene authoring tools
- D3D12 / Metal backends; render-graph compiler in v1
- Plugin / scripting system
- Networking, distributed rendering, multi-window, IPC

Building any of these without a superseding ADR is a contract violation.

---

## 14. Decision Log

The full list of design decisions made during brainstorming. Items marked with an ADR are formally ratified and must not be re-litigated without superseding the ADR.

| # | Decision | ADR |
|---|---|---|
| D1 | Research focus: PT/MIS + ReSTIR (DI/GI/PT) + SVGF-style denoising; no neural | — |
| D2 | Linux + Windows; Vulkan-only RHI; NVIDIA primary / AMD best-effort | [0001](adr/0001-vulkan-only-rhi.md) |
| D3 | Scene scope: static geometry + per-frame rigid TLAS transforms | — |
| D4 | Slang as shader language | [0002](adr/0002-slang-shader-language.md) |
| D5 | AI scaffolding Level 1.5 (lightweight content, structured-ready layout) | — |
| D6 | GLFW + headless render-to-file | — |
| D7 | Dear ImGui debug overlay | — |
| D8 | Non-goals: raster, animation, editor, multi-API, networking | [0011](adr/0011-non-goals.md) |
| D9 | CPM.cmake; Vulkan SDK + Slang via `find_package` | — |
| D10 | JSONC + JSON Schema for scene/config; scene + render split | [0003](adr/0003-jsonc-scene-config.md) |
| D11 | Shader hot-reload staged; compile-as-repeatable from day 1; manual trigger in v1 | [0004](adr/0004-staged-shader-hot-reload.md) |
| D12 | RGB rendering; `Radiance` alias on BSDF/light interfaces for spectral migration | [0005](adr/0005-rgb-with-spectral-interfaces.md) |
| D13 | One lightweight ordered-pass `Pipeline`; explicit barriers/resources; graduation seams baked in | [0006](adr/0006-lightweight-pipeline.md) |
| D14 | Concept + `AnyPass` (type-erased) for passes; no virtual | [0007](adr/0007-concept-anypass.md) |
| D15 | Mixin/composition default; CRTP only when static dispatch needed; virtual only by ADR | [0008](adr/0008-mixin-composition-default.md) |
| D16 | `docs/coding-standards.md` referenced by `CLAUDE.md` / `AGENTS.md`; living document | — |
| D17 | Reference PT is a runtime-switchable peer pipeline (in-window accumulation + Save-EXR); headless = runner over same pipelines | [0009](adr/0009-reference-pt-peer-pipeline.md) |
| D18 | v1 PT is megakernel; BSDF/Integrator/Sampler/Rng behind Slang interfaces; future wavefront PT reuses them | [0010](adr/0010-megakernel-pt-with-wavefront-future.md) |

---

## 15. Glossary

See [`glossary.md`](glossary.md).
