# icygine — Agent Contract

> **Read this first.** This is the one-page contract every agent must respect.
> Details live in [`docs/architecture.md`](docs/architecture.md). When in doubt, prefer that document over guesswork.

## What this project is

`icygine` is a **Vulkan hardware ray tracing renderer built as a research framework**. Its purpose is to let the maintainer prototype and compare state-of-the-art RT algorithms — reference path tracing / MIS variants, the ReSTIR family (DI / GI / PT), and SVGF-style real-time denoising — with minimal boilerplate.

It is **not** a commercial engine. It will never have a user-facing UI, an asset editor, a plugin system, a scripting layer, animation, physics, audio, multi-API backends, or networking. See `Non-goals` below; building any of these without an ADR is a contract violation.

## Stack at a glance

- C++20, CMake, CPM.cmake for deps
- Vulkan only (NVIDIA primary, AMD best-effort) via `volk` + VMA
- Slang shaders → SPIR-V, with reflection-driven descriptor layouts
- GLFW windowing + Dear ImGui debug overlay; headless mode is the same code path
- glTF 2.0 assets + JSONC scene/config layer, JSON-Schema-validated

## Layer map (strict downward dependencies)

```
src/app/      ──► windowing, ImGui, headless runner, config loader, main
src/render/   ──► Pipeline + Pass, integrators, ReSTIR, denoisers
src/scene/    ──► glTF import, materials, BLAS/TLAS, scene tables
src/shader/   ──► Slang compile, pipeline + SBT build, hot-reload registry
src/rhi/      ──► thin Vulkan wrapper (Device, buffers, AS, commands, bindless)
shaders/      ──► .slang source, mirrors src/render/ structure
```

A layer may include from layers below; **never** from layers above or sideways.
Each `src/<layer>/README.md` states that layer's one invariant and "to add X, do Y" list.

## Three invariants (the cardinal rules)

These are what the architecture is built to enforce. Breaking any one of them creates compounding correctness or scalability problems. If a change touches them, write an ADR first.

1. **Barriers between passes are emitted only by `Pipeline::execute`.** A pass never inserts barriers between itself and another pass; it only barriers within its own work. This is the seam that lets a future render-graph compiler take over.
2. **`Scene::sync()` is the only host→device data motion per frame.** Passes consume scene tables; they do not upload.
3. **`FrameContext` is read-only to passes** (except a pass's own slot in the per-frame constant buffer). No mutable global state.

## Rules of the road (style + behavior)

- Prefer `struct` (default-public) over `class`. Default to **composition / mixins**; use C++20 concepts + type erasure for pass-like polymorphism. **No `virtual` in core types** without an ADR.
- No comments stating *what* the code does. Comments only for non-obvious *why* — a constraint, an invariant, a subtle workaround. If removing the comment wouldn't confuse a future reader, don't write it.
- One assert macro `ICY_CHECK`. Never silent failure. Validation layers always on in Debug.
- Don't add dependencies without an ADR. The current set is intentionally small.
- Don't introduce abstractions for hypothetical futures (graph compilers, multi-API, wavefront). Hooks for those exist by design; don't pre-build them.
- Don't add features the user didn't ask for. A bug fix doesn't need surrounding cleanup.
- If you change a layer's invariant or extend its public API, update that layer's `README.md` in the same change.

## Non-goals (do not build)

- Rasterization / hybrid raster pipeline (primary visibility is RT)
- Animation, skinning, physics, audio
- Asset editor / scene authoring tools
- D3D12 / Metal backends, render-graph compiler, plugin/scripting system
- Networking, distributed rendering, multi-window, IPC

See `docs/adr/0011-non-goals.md` for the canonical list.

## Where to read next

- [`docs/architecture.md`](docs/architecture.md) — full design, frame walkthroughs, all decisions
- [`docs/implementation-roadmap.md`](docs/implementation-roadmap.md) — phased implementation order, pre-biases, open questions. **Read this if you're starting implementation work.**
- [`docs/glossary.md`](docs/glossary.md) — terminology
- [`docs/adr/`](docs/adr/) — ratified decisions; promote any reopened decision to a new ADR
- [`docs/coding-standards.md`](docs/coding-standards.md) — coding conventions (currently points back to this file)
- [`docs/specs/`](docs/specs/) — algorithm specs (each spec earns a golden-image test)
- `src/<layer>/README.md` — layer-local rules and extension points
- [`.claude/skills/README.md`](.claude/skills/README.md) — when to promote a workflow to a project-local skill

## Build & run (placeholder)

CMake project; commands will be filled in during the implementation handoff. Until then, the repo is documentation + scaffolding only.
