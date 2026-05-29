# Implementation roadmap

> A "letter to the next session." Captures what isn't quite worth an ADR but would be lost across a session boundary: the order I'd bring subsystems up, the implementation-level choices I'd pre-bias (with reasoning, so future-me can disagree), and the open questions worth surfacing before code lands.
>
> Nothing here is ratified. Anything here can be overridden by a fresh decision during implementation — that is the point.

---

## 1. Implementation order

Each phase ends with a runnable artifact. Don't move on until the artifact works.

| Phase | Deliverable | Notes |
|---|---|---|
| 1. Build skeleton | `icygine` executable that prints version + Vulkan device info, exits | CMake root, CPM bootstrap, `find_package(Vulkan)`, Slang link target, hygiene |
| 2. RHI bring-up | `Device` selects a physical device with required features, validation on, exits cleanly | volk, VMA, fail-fast feature checks, three-severity logger |
| 3. Window + clear | Window opens, swapchain presents a solid color via a compute pass | GLFW, `Frame::acquire/submit/present`, minimal `CommandEncoder`, ImGui not yet wired |
| 4. Shader layer | A compute shader written in Slang draws a procedural pattern; reload button rebuilds it | SlangSession, `compile(ShaderRequest)`, disk cache, reflection → descriptor layout, manual reload trigger |
| 5. Scene layer (no RT yet) | Loads a glTF + JSONC config, holds tables in GPU memory, but doesn't render them | cgltf, JSONC parser + JSON Schema validation, `Scene::sync()`, GPU tables |
| 6. RT bring-up in RHI | Build a trivial BLAS + TLAS for one mesh; ray-query'd compute draws barycentric colors | `AccelStructure` API, `vkBuild*`, `traceRays` minimal |
| 7. Render-layer scaffold | `Pipeline` + `AnyPass` work; an empty Pipeline executes barriers correctly | `PassLike`, `PassFnTable`, `ResourceRegistry`, `Pipeline::execute`, `FrameContext` |
| 8. First real Pipeline: ReferencePathTracer | Megakernel PT renders a Cornell box; in-window accumulation; Save-EXR works | Slang `Integrator` / `BSDF` / `Sampler` / `Rng` / `Light` / `ToneMapper` interfaces; one impl each |
| 9. ImGui overlay | Pipeline switcher (one option), pass list with `onGui()`, perf HUD, Reset, Save-EXR | One ImGui-docked viewer |
| 10. Headless runner | Same Pipeline driven from CLI, writes EXR + sidecar JSON | `HeadlessRunner` over the same `Pipeline::execute` |
| 11. First golden test | Cornell box at N spp; `compare_exr.py` passes against a checked-in EXR | Tests the spec-to-test pipeline end-to-end |
| 12. Realtime ReSTIR pipeline | RT G-buffer → ReSTIR DI (initial/temporal/spatial) → Shade → SVGF (temporal/atrous) → Tonemap → Present | First "real" research deliverable |

Phases 8 and 12 are the points where the architecture is truly tested. Expect to revisit ADRs as friction shows up.

---

## 2. Implementation pre-biases (mine, to be challenged)

### Dependencies

| Dep | Lean | Why |
|---|---|---|
| Vulkan SDK | `find_package(Vulkan)`, document `VULKAN_SDK` env var requirement | The SDK is non-trivial to vendor; expecting it installed is standard. |
| Slang | CPM-fetch a prebuilt Slang release tarball + small wrapper target; or `find_package` if installed | Building Slang from source is long; binary release is the supported path. Confirm the tarball URL pattern at impl time. |
| volk | CPM | Header + a single .c; trivial. |
| VulkanMemoryAllocator | CPM, header-only | Standard. |
| GLFW | CPM, static lib | Standard. |
| Dear ImGui | CPM, **docking branch** | Dockspace overlay needs docking. Vendor the Vulkan + GLFW backends. |
| cgltf | CPM, header-only | Standard for glTF v2. |
| tinyexr | CPM, header-only | Carries miniz; verify it doesn't symbol-collide with anything else we pull in. |
| nlohmann::json | CPM, header-only | JSONC: parse-with-comments mode is available; if not sufficient, do a small comment/trailing-comma stripping pass before parse. |
| valijson (or json-schema-validator) | CPM, header-only | For JSON Schema enforcement; pick whichever has cleaner integration with nlohmann. |
| glm | CPM | Standard math. |
| spdlog | CPM | Three severities; in-memory ring sink feeds the ImGui error panel. |
| GoogleTest | CPM (test build only) | Standard. |

If any of the above pulls a transitive surprise, write an ADR.

### CMake structure

- Single root `CMakeLists.txt`, with one `add_subdirectory()` per layer.
- Per-layer static libs: `icy_rhi`, `icy_shader`, `icy_scene`, `icy_render`, `icy_app`.
- One executable target: `icygine` linking `icy_app`.
- Strict downward dependency via `target_link_libraries` chain — a layer cannot link a layer above it; CMake enforces by construction.
- Warnings-as-errors in Debug for project targets; relaxed for third-party.
- C++20 standard required; C++ modules off (toolchain support uneven across MSVC/Clang/GCC as of decision time).
- A `icy_check_layers` CMake helper that lints the `#include` graph if it's cheap; otherwise reviewer discipline at first.

### AnyPass implementation detail

- `PassFnTable` is `struct { void(*declare)(void*, PassBuilder&); void(*compile)(void*, ShaderRegistry&); … void(*destroy)(void*); }`.
- `AnyPass` is move-only; holds `void* state` (heap-allocated by template construction adapter) + `const PassFnTable* fns`.
- No small-buffer optimization in v1 — keep the type a primitive bag of two pointers.

### Bindless table layout

- One descriptor set, two main bindings: a texture array (sampled images) and a storage-buffer array.
- Index space: 16-bit texture id (~64k textures), 16-bit buffer id. Document the limits in the bindless header.
- Vendor-specific tuning (single set vs split sets) deferred to profiling.

### Per-frame constant buffer

- Per-pass slots in one ring buffer (frames-in-flight = 2). Each pass writes its own slot pre-record.
- One pass = one slot; never multiple passes contend.

### Synchronization

- timeline semaphores for frame fencing.
- A deferred-deletion queue keyed on timeline values for shader-reload safety: do not destroy a `Pipeline` until its last-using submission has retired.
- Window resize: rebuild swapchain, invalidate `SwapchainSized` resources, call `Pipeline::resetHistory()`.

### Logging

- spdlog with three sinks: stdout, rotating file under `logs/`, and an in-memory ring buffer the ImGui error panel reads.
- Three severities (`info`, `warn`, `error`) — no `debug` / `trace` in v1.

### Shader payload (v1 reference PT)

- 32 bytes: `Radiance` (12) + `Throughput` (12) + `RngState` (8 — opaque). Expansion via Slang `interface`-driven payload composition; revisit before the first non-PT integrator.

---

## 3. Open implementation questions

These are NOT pre-decided. Surface them in the relevant phase.

- **JSONC parsing strategy.** nlohmann's `parse(input, nullptr, true, true)` skips `//` but not `/* */` and not trailing commas. Decide between (a) a pre-pass stripper, (b) a JSON5 native parser. Tradeoff: pre-pass keeps nlohmann's pleasant API; JSON5 parsers are smaller communities. Bench the pre-pass on a 100KB config — likely free.
- **Bindless: single set vs split.** Some drivers prefer split sets (textures vs storage buffers). Stay single-set in v1; revisit on profiling.
- **Per-frame CB layout.** Per-pass slots vs one large SoA. Lean per-pass slots; one SoA is simpler but couples passes through alignment.
- **TLAS build flags.** Start `FAST_BUILD` per the architecture; revisit if profiling shows TLAS as a hotspot.
- **Slang generic-binding → descriptor mapping.** Verify Slang reflection's behavior with a small standalone test before building reflection-driven binding inference at scale.
- **Shader-reload safety.** Confirm exact frame-boundary semantics: between `acquire` and the first pass's `record`, vs between `submit` and the next `acquire`. The deferred-deletion queue handles either, but the swap point matters for the ImGui "reloaded" notification.
- **glTF normal/tangent generation.** If glTF lacks tangents (common), generate via MikkTSpace at import. Decide whether MikkTSpace gets CPM'd or vendored.
- **Headless mode and validation layers.** Validation noise in headless batch sweeps can be enormous if a config triggers it; consider routing validation to a single warning summary in non-interactive runs.

---

## 4. What the next session should do first

1. Read [`CLAUDE.md`](../CLAUDE.md), [`docs/architecture.md`](architecture.md), and this file in that order.
2. Skim the 11 ADRs in `docs/adr/` — don't read in full unless touching their topic.
3. Confirm the immediate goal (almost certainly phase 1: build skeleton).
4. Start CMake. Don't fetch dependencies yet beyond CPM itself; bring them in as each phase needs them.

If anything in this roadmap disagrees with an ADR, the ADR wins. If anything here disagrees with reality discovered during implementation, the reality wins — update this file (or supersede it via ADR if load-bearing).
