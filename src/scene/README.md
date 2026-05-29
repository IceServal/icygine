# src/scene — Scene & Acceleration layer

Loads assets, holds scene state, builds and maintains BLAS/TLAS, exposes bindless-indexed geometry / material / light tables for shaders.

## Purpose

The scene layer is the source of all geometric and material data the renderer consumes. It owns the importer (glTF via `cgltf`), the scene/config loader (JSONC + JSON Schema), the BLAS and TLAS, and the GPU-side tables that every shader reads.

## The one invariant this layer protects

**The GPU representation is the source of truth during a frame.** The host-side `Scene` is the editable mirror; `Scene::sync()` reconciles them before render. Outside of `sync()`, the host side may diverge — passes never read it.

Why: this is Invariant 2 of the project (host→device data motion happens only via `sync()`); see [`docs/architecture.md` §10](../../docs/architecture.md#10-three-invariants-called-out).

## Public extension points

- `Scene::loadConfig(path)` — parses JSONC, validates against the schema, loads referenced glTF assets, builds BLAS per `Mesh`, allocates GPU tables.
- `Scene::sync()` — uploads dirty regions of instance / material / light tables, rebuilds TLAS, rotates `prevTransform ← currTransform`. The **only** host→device data motion per frame.
- `Mesh`, `Material`, `Instance`, `Light`, `Camera` — host-side types; their GPU mirrors are bindless-indexed.
- `SceneTables` — a read-only struct of GPU-buffer device addresses passed via `FrameContext`. Shaders bind these by name (e.g., `instanceTable`, `materialTable`, `lightTable`, `vertexBufferAddrs`, `indexBufferAddrs`).

## To add X, do Y

| To add… | Do this |
|---|---|
| A new glTF material extension support | Extend the importer to map the extension's parameters into the `Material` struct; update `docs/schemas/scene.schema.json` if it becomes user-visible; extend the bindless texture upload. |
| A new light type | Extend the GPU light table (and the host `Light` type), update the schema's `oneOf`, extend `shaders/scene_interface.slang` with sampling code for the new type. Add a spec if it earns golden testing. |
| A new per-instance attribute (e.g., motion blur trail) | Extend `Instance`, extend the GPU instance table, document the field in `docs/architecture.md` §6. |
| A new vertex attribute | Reconsider: the vertex layout is fixed (position, normal, tangent, uv0). Extra attributes go in a side buffer indexed by vertex id. |
| Animation, skinning, streaming, LOD | Stop — these are non-goals ([ADR-0011](../../docs/adr/0011-non-goals.md)). Reopen via a superseding ADR if research requires it. |

## The shader contract

The GPU-side tables and their layout are the contract this layer ships to shader authors. They are documented in:

- `shaders/scene_interface.slang` — the Slang module shaders import to access scene data
- This README (high-level)
- `docs/architecture.md` §6 (canonical reference)

Any change to GPU table layout must update all three in the same commit.

## See also

- [`docs/architecture.md` §6](../../docs/architecture.md#6-scene--acceleration-layer-srcscene)
- [`docs/schemas/scene.schema.json`](../../docs/schemas/scene.schema.json)
- [ADR-0003](../../docs/adr/0003-jsonc-scene-config.md) — scene/config format
