# ADR-0001: Vulkan-only RHI (no D3D12 / Metal backend)

- **Status:** Accepted
- **Date:** 2026-05-19
- **Related:** [ADR-0011](0011-non-goals.md), [architecture §4](../architecture.md#4-rhi-layer-srcrhi)

## Context

icygine targets Linux + Windows. Both support Vulkan with hardware ray tracing extensions (`VK_KHR_ray_tracing_pipeline`, `VK_KHR_ray_query`, `VK_KHR_acceleration_structure`). The project's purpose is rapid prototyping of RT algorithms; not portability.

NVIDIA is the primary vendor, with AMD as a best-effort target. Mainstream KHR extensions are sufficient for the target algorithms.

## Decision

The RHI layer is a **thin, opinionated Vulkan wrapper**. There will be no D3D12, Metal, or any other backend. The RHI is not designed as a multi-API abstraction.

NVIDIA-only extensions (e.g., `VK_NV_*`) are permitted only in opt-in code paths, never in the hot rendering loop.

## Alternatives considered

- **Multi-API RHI (Vulkan now, D3D12 later).** Rejected: significant up-front design tax on descriptor models, AS handles, and synchronization. The portability is hypothetical; the cost is real and ongoing.
- **NVIDIA-only Vulkan.** Rejected: small marginal cost to stay vendor-portable on Vulkan; ruling AMD out makes a future hardware choice irreversible.
- **WebGPU.** Rejected: no hardware ray tracing in WebGPU at the time of decision.

## Consequences

- **Positive:** simpler abstractions, faster development, smaller surface area for agents to learn.
- **Negative:** no path to D3D12 / Metal without a substantial rewrite of the RHI and shader layers.
- **Follow-ups:** required device features fixed in code (see architecture §4); fail-fast on missing extensions at startup.

## Trigger to reopen

A research target requires a feature only exposed on D3D12 or Metal (e.g., a vendor-specific RT extension on a non-Vulkan platform). Or NVIDIA + AMD Vulkan RT support degrades such that another API becomes the only practical option.
