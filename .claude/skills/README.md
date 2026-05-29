# Project-local skills

This directory holds **project-local agent skills** — Markdown-defined multi-step workflows that an agent can invoke to perform a specific repeatable task in icygine consistently.

The directory starts empty by design. Skills should be added only when they earn their keep — see "Graduation triggers" below.

## What a skill is

A skill is a short Markdown file with frontmatter and a body. The body is instructions written *for the agent that will execute the skill*, not for a human reader. It typically:

- Lists the exact files to read first for context.
- States invariants the agent must respect.
- Walks through the steps the workflow requires.
- States the verification each step needs (build green, golden test passing, etc.).
- Ends with a clear "done" condition.

Skills should be short. A skill that has grown to several pages is signaling that it is actually two skills, or that the underlying code is too complex.

## Graduation triggers

A workflow earns being captured as a skill when **any of the following** holds:

1. The same multi-step workflow has been explained to an agent **twice** within a few months — the third time, it becomes a skill.
2. The workflow has more than 3 steps where a wrong step quietly produces broken state (silent corruption of barriers, missed reset semantics, forgotten table updates).
3. The workflow crosses 2 or more layer boundaries and benefits from a single document an agent can consult before touching the first file.
4. The maintainer has noticed an agent doing the workflow in a near-correct but subtly wrong way more than once.

If a workflow does not meet any of the above, leave it as informal guidance in `CLAUDE.md` or a per-layer `README.md`.

## Candidate skills (do not write until earned)

These are not skills yet. They are listed as expected first promotions, so that when one of them earns the trigger, the maintainer knows what file to create. **Do not pre-write these.**

- `add-render-pass.md` — adding a new `Pass` to an existing `Pipeline`: declaring resources, requesting a shader, wiring barriers, exposing knobs in `onGui()`.
- `add-bsdf.md` — adding a BSDF variant: Slang interface implementation, generic binding registration, material-table wiring, optional spec + golden test.
- `add-integrator.md` — adding an Integrator variant for the reference pipeline.
- `add-light-type.md` — adding a light type: GPU table extension, shader sampling code, JSON Schema additions, scene importer updates.
- `add-pipeline.md` — adding a new `Pipeline` (e.g., `ReSTIR_GI`, `WavefrontPathTracerPipeline`): pass list, resource map, viewer switcher entry, headless wiring.
- `add-golden-test.md` — promoting an algorithm to spec + golden EXR.

## Format

Each skill file uses the standard Claude Code skill frontmatter:

```markdown
---
name: skill-name
description: one-line summary that helps the agent decide whether to invoke this skill
---

# Skill body...
```

Keep the description specific enough that an agent reading a list of skill names can tell which one applies to the task at hand.
