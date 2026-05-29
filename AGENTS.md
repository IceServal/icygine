# AGENTS.md

This file exists so non-Claude coding agents (Cursor, Codex, Aider, etc.) find a known entry point.

**See [`CLAUDE.md`](CLAUDE.md) for the project's agent contract** — it covers project purpose, stack, layer map, the three cardinal invariants, rules of the road, and non-goals.

## Cross-cutting "if you change X, check Y" rules

These complement `CLAUDE.md`. Every agent should respect them.

| If you change… | Also check… |
|---|---|
| A layer's public header | That layer's `src/<layer>/README.md` (purpose + invariant + extension list) |
| A pass's declared resources | The pipeline that hosts the pass — its barriers and resource map |
| The scene/config schema | `docs/schemas/scene.schema.json` AND `docs/architecture.md` (Scene layer section) |
| A Slang `interface` (BSDF, Integrator, Sampler, Rng, Light) | All implementations of that interface AND any spec doc referencing it |
| A ratified decision | Open a new ADR in `docs/adr/` superseding the previous one; never edit a ratified ADR's verdict |
| A non-goal (in `docs/adr/0011-non-goals.md`) | Pause and ask the maintainer — non-goals are deliberate scope guards |

## Skills

Project-local agent skills live in `.claude/skills/`. See [`.claude/skills/README.md`](.claude/skills/README.md) for graduation triggers — i.e., when a repeated workflow earns being captured as a skill.
