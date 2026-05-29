# src/rhi — RHI (Render Hardware Interface)

A thin, opinionated Vulkan wrapper. **Not** a multi-API abstraction; see [ADR-0001](../../docs/adr/0001-vulkan-only-rhi.md).

## Purpose

Wrap Vulkan with just enough RAII, naming, and small-helper surface to let the layers above stop thinking about descriptor pools, queue ownership, allocation, and barrier construction. Everything `Vk*` lives below this line.

## The one invariant this layer protects

**No `Vk*` types appear above this layer.** Every Vulkan handle is wrapped in an `rhi::` type. Upper layers see `rhi::Buffer`, `rhi::Image`, `rhi::AccelStructure`, `rhi::CommandEncoder`, `rhi::Pipeline`, and `rhi::Device` — never `VkBuffer`, `VkImage`, `VkAccelerationStructureKHR`, `VkCommandBuffer`, `VkPipeline`, or `VkDevice`.

Why: lets the wrapper own lifetime and layout state; keeps the surface readable for both humans and agents; prevents subtle correctness bugs (image layouts, descriptor lifetimes) from leaking into renderer code.

## Public extension points

- `Device` — instance, physical/logical device, queues, VMA allocator, descriptor pools, debug labels.
- `Buffer`, `Image`, `Sampler` — RAII handles around VMA allocations. `Image` tracks its current layout.
- `AccelStructure` — wraps BLAS or TLAS (discriminated), owns scratch buffer policy.
- `CommandEncoder` — records into a `VkCommandBuffer`; exposes `traceRays`, `dispatch`, `copy`, `barrier(...)`, `beginDebugLabel`, `writeTimestamp`. The **only** place `VkImageMemoryBarrier2` is constructed.
- `Frame` — `acquire / submit / present`; per-frame command buffers, fences, timeline semaphore values, frame-indexed descriptor allocators.
- `BindlessTable` — the single descriptor-indexed set for textures and storage buffers.
- `Pipeline` — opaque to upper layers; built by the shader layer (`src/shader/`) and stored as an `rhi::Pipeline` handle.

## To add X, do Y

| To add… | Do this |
|---|---|
| A new Vulkan extension dependency | Update the required-feature constant; fail-fast on missing extensions at startup. Do not silently fall back. |
| A new resource type (e.g., another image flavor) | Wrap it as an `rhi::*` type with RAII; never expose the `Vk*` handle upward. |
| A new barrier pattern | Add it inside the barrier helper, not at the call site. Keep `VkImageMemoryBarrier2` construction confined to this layer. |
| A debug visualization probe (timestamps, markers) | Extend `CommandEncoder` — `beginDebugLabel`, `writeTimestamp`. |
| A new queue (e.g., a dedicated compute queue) | Write an ADR first. v1 deliberately uses graphics+compute on one queue and transfer queue for asset upload only. |

## Deliberately absent

- No render pass / framebuffer abstraction (dynamic rendering only).
- No descriptor-set-layout caching above the bindless table.
- No multi-queue scheduling.
- No automatic resource pooling beyond what VMA gives us.

## See also

- [`docs/architecture.md` §4](../../docs/architecture.md#4-rhi-layer-srcrhi) — design detail
- [ADR-0001](../../docs/adr/0001-vulkan-only-rhi.md) — why Vulkan-only
