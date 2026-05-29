# ADR-0011: Non-goals

- **Status:** Accepted
- **Date:** 2026-05-28
- **Related:** all other ADRs; [architecture §13](../architecture.md#13-non-goals)

## Context

A research framework's value depends as much on what it does *not* do as on what it does. The maintainer's working time is finite, agent attention is finite, and an open scope produces drift, half-built subsystems, and a codebase too sprawling for either humans or agents to keep in their head. Listing non-goals explicitly is a contract: agents do not "helpfully" build them, and scope-expansion proposals must go through a superseding ADR.

## Decision

The following are **non-goals** of icygine and must not be built without an ADR superseding this one for the specific item:

1. **Rasterization / hybrid raster pipeline.** Primary visibility is ray-traced. No `VkRenderPass` / `VkFramebuffer` raster passes; only dynamic rendering, used minimally (ImGui presentation only).
2. **Animation, skinning, physics, audio.** Scene motion is limited to rigid per-instance transforms ([architecture §6](../architecture.md#6-scene--acceleration-layer-srcscene)).
3. **Asset editor or scene authoring tools.** Scenes are authored in Blender (or by hand) and consumed as glTF + JSONC.
4. **Multi-API backends (D3D12, Metal, WebGPU).** The RHI is a thin Vulkan wrapper, not a multi-API abstraction ([ADR-0001](0001-vulkan-only-rhi.md)).
5. **Render-graph compiler in v1.** The Pipeline abstraction is designed to graduate to one ([ADR-0006](0006-lightweight-pipeline.md)); we do not build it preemptively.
6. **Plugin / scripting system (Lua, Python, etc.).** Algorithm variation goes through Slang interfaces; configuration goes through JSONC; not through embedded scripting.
7. **Networking, distributed rendering, IPC, remote control.** Local tool, local files.
8. **Multi-window UI.** Single window, single viewport.

## Alternatives considered

- **Leave non-goals implicit.** Rejected: implicit scope is precisely how research projects drift into engine territory. Agents and humans both benefit from a list they can quote.
- **Allow each non-goal to be re-litigated in PR review.** Rejected: makes every PR a scope discussion. ADR-superseding is a deliberately higher bar.

## Consequences

- **Positive:** clear scope guard; agents have an authoritative "do not build" reference; PR review is fast when scope is uncontroversial.
- **Negative:** any of these items requires writing an ADR before implementation — a real but appropriate friction.
- **Follow-ups:** new non-goals are added by extending this ADR (or, if they merit it, by writing focused ADRs for the specific item).

## Trigger to reopen

A research direction makes a specific non-goal necessary. The reopen path is to write a superseding ADR for that specific item only — not to reopen the whole list.
