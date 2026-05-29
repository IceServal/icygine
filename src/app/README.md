# src/app — App layer (window, ImGui, headless, main)

The outer shell. The only layer that knows about windows, input, files, and the command line.

## Purpose

Tie `Device` (RHI), `ShaderRegistry`, `Scene`, and a chosen `Pipeline` together for the run. Drive the interactive event loop or the headless runner depending on mode. Own the JSONC config loader, the ImGui overlay, and the EXR / PNG writers.

## The one invariant this layer protects

**The same pipelines run in interactive and headless mode.** The app layer differs only in what surrounds them.

Why: prevents the reference renderer and the batch renderer from drifting. The Save-EXR button in the viewer and a headless `--frames N --out ...` run share the exact same `Pipeline::execute` code path; only `acquire / input / GUI / present` differ.

## Public extension points

- `App` — owns `Device`, `ShaderRegistry`, `Scene`, the active `Pipeline`, and an `AppMode`. Constructed from a parsed `Config`. One `run()`.
- `Window` — GLFW wrapper, surface creation, resize events, swapchain ownership. Skipped in headless mode.
- `InputState` — keyboard / mouse → camera; ImGui captures first.
- `GuiOverlay` — Dear ImGui setup and panels (pipeline switcher, pass list with inline `Pass::onGui()`, perf HUD, shader reload, Save EXR).
- `ConfigLoader` — JSONC → typed `Config`; validates against `docs/schemas/scene.schema.json`; reports errors with file/line and JSON path.
- `HeadlessRunner` — same `Pipeline::execute`, no window. Runs to `spp_cap` or convergence tolerance; writes EXR + sidecar JSON.
- `OutputWriter` — tinyexr (HDR), stb_image_write (LDR previews); EXR carries scene+settings metadata in attributes.

## CLI

- `icygine path/to/scene.jsonc` — interactive.
- `icygine path/to/scene.jsonc --headless --frames 4096 --out out.exr` — batch.
- `icygine path/to/scene.jsonc --pipeline reference|realtime` — runtime pipeline override.

## To add X, do Y

| To add… | Do this |
|---|---|
| A new ImGui panel | Add it to `GuiOverlay`. Per-pass knobs go in `Pass::onGui()` and are rendered inline by the pass list panel, not in `GuiOverlay`. |
| A new CLI flag | Extend the (small) CLI parser. Keep the surface small; configuration that varies in batch sweeps belongs in the JSONC config, not the CLI. |
| A new viewer camera mode | Extend the camera controller in `InputState`. ImGui always captures first. |
| A new pipeline made available in the viewer | Register it with the pipeline switcher; update the JSON Schema enum. |
| A new output format | Extend `OutputWriter`. EXR remains the canonical HDR format; PNG is for previews only. |

## Deliberately absent

- No plugin / scripting system.
- No remote control / IPC.
- No multi-window.
- No interactive scene editor.

## See also

- [`docs/architecture.md` §8](../../docs/architecture.md#8-app-layer-srcapp)
- [`docs/architecture.md` §9](../../docs/architecture.md#9-frame-walkthrough)
