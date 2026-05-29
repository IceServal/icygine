# icygine

A Vulkan hardware ray tracing renderer built as a **research framework**, not a commercial engine.

The goal is to prototype and compare state-of-the-art RT algorithms — reference path tracing / MIS variants, the ReSTIR family (DI / GI / PT), and SVGF-style real-time denoising — with minimal boilerplate.

## Design ethos

- **Two pipelines, peers in the viewer:** a progressive reference path tracer (with in-window accumulation + Save-EXR) and a real-time ReSTIR + denoiser pipeline. Switch at runtime.
- **Headless mode is the same code path** as the interactive viewer, just driven by CLI args for batch sweeps.
- **AI-friendly by construction.** Layer boundaries, invariants, and extension points are documented where agents read first. See `CLAUDE.md`.

## Current status

**Documentation & scaffolding only.** No build yet. The design is complete; implementation handoff is the next phase.

## Stack

- C++20, CMake, [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) for deps
- Vulkan (NVIDIA primary, AMD best-effort) via [volk](https://github.com/zeux/volk) + [VMA](https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator)
- [Slang](https://github.com/shader-slang/slang) shaders → SPIR-V
- [GLFW](https://www.glfw.org/) + [Dear ImGui](https://github.com/ocornut/imgui)
- glTF 2.0 via [cgltf](https://github.com/jkuhlmann/cgltf), JSONC scene/config

## Repository map

```
docs/        architecture, ADRs, specs, schemas, glossary
src/         rhi → shader → scene → render → app (strict layered)
shaders/     Slang source, mirrors src/render/
tests/       unit + golden image regression
tools/       compare_exr.py and friends
.claude/     project-local agent skills (graduated workflows)
```

## Where to start

- New contributor (human): [`docs/architecture.md`](docs/architecture.md)
- New contributor (AI agent): [`CLAUDE.md`](CLAUDE.md)
- Quick definitions: [`docs/glossary.md`](docs/glossary.md)

## License

TBD.
