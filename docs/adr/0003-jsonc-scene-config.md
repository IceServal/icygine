# ADR-0003: JSONC + JSON Schema for scene/config files

- **Status:** Accepted
- **Date:** 2026-05-19
- **Related:** [architecture §6](../architecture.md#6-scene--acceleration-layer-srcscene), `docs/schemas/scene.schema.json`

## Context

The scene/config file layers scene composition (assets, instances, lights, camera) and render settings (integrator, samples, ReSTIR/denoiser knobs, output) over glTF asset files. It must be hand-editable, machine-generatable (for batch sweeps), and consumable by AI agents.

A scene is inherently nested and array-heavy (lists of instances, each with transforms and material overrides; lists of lights with type-specific fields). The format should also be self-documenting enough that agents can synthesize valid configurations.

## Decision

The scene/config file format is **JSON with comments (JSONC) plus a JSON Schema**. The schema lives at `docs/schemas/scene.schema.json` and validates every config at load.

Top level is split into two sections:

```jsonc
{
  "scene":  { "assets": [...], "instances": [...], "lights": [...], "camera": {...} },
  "render": { "integrator": "...", "spp": 1, "restir": {...}, "denoiser": {...}, "output": {...} }
}
```

Batch sweeps vary `render` without touching `scene`, avoiding BLAS rebuilds between sweep samples.

## Alternatives considered

- **TOML.** Rejected: comments are first-class and hand-editing is pleasant, but scenes are nested and array-heavy — TOML's `[[instance]]` table arrays with nested per-instance settings become hard to read and harder to machine-generate cleanly.
- **Plain JSON (no comments).** Rejected: a research config file gets hand-edited constantly; the inability to comment a knob is a real friction point. Trailing-comma errors compound the irritation.
- **YAML.** Rejected: indentation sensitivity, ambiguous types, and historical parser security issues. Doesn't materially improve on JSONC.
- **Custom DSL.** Rejected: YAGNI.

## Consequences

- **Positive:** universal tool support; trivial machine generation; agents generate it fluently; JSON Schema doubles as machine-readable documentation of every valid field; per-field error messages on schema violation.
- **Negative:** JSONC requires a comment-stripping pass (or a JSON5/JSONC-capable parser); no inline math or expression evaluation (a TOML alternative wouldn't have had it either).
- **Follow-ups:** schema starts as a draft and evolves with the importer; schema violations report the failing JSON path.

## Trigger to reopen

A research workflow requires expression evaluation, conditional sections, or includes in the scene file — features that would be cleaner in a DSL or templating system than in JSON.
