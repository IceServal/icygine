# Spec template

> Copy this file to `docs/specs/<algorithm-name>.md` when an algorithm earns golden-image regression. A spec describes the algorithm precisely enough that a future reader (or agent) can reimplement it from the spec alone, and precisely enough that a golden test can validate it.

---

## Spec: <Algorithm name>

- **Status:** Draft | Accepted | Superseded
- **Date:** YYYY-MM-DD
- **Pipeline:** which `Pipeline` hosts this algorithm (e.g., `RealtimeReSTIRPipeline`)
- **Slang interfaces touched:** which interfaces this algorithm provides or consumes (e.g., `Integrator`, `BSDF`)
- **Golden test:** path to `tests/golden/<scene>.exr` and the `compare_exr.py` tolerance setting

## 1. Summary

One paragraph: what this algorithm does, and what variance / quality / cost trade-off it makes vs. its alternatives.

## 2. References

Papers, public reference implementations, blog posts. Cite specific equations where applicable.

## 3. Inputs and outputs

| Name | Type | Source / sink | Notes |
|---|---|---|---|
| (e.g.) gbufferDepth | `Texture2D<float>` | `RTGBuffer` pass | linear depth, near plane = 0 |
| (e.g.) outRadiance | `RWTexture2D<float4>` | written by this pass | premultiplied alpha = 1 |

## 4. Algorithm

Steps in pseudocode or precise prose. Refer to equations from §2 by number.

## 5. Knobs

Each user-facing parameter (in ImGui and / or JSONC config):

| Knob | Type | Default | Range | Effect |
|---|---|---|---|---|
| spp | int | 1 | [1, …] | samples per pixel per frame |

## 6. Edge cases

- What happens on first frame (no history)?
- What happens on swapchain resize?
- What happens when a knob is set to a boundary value?
- What happens when the scene reloads?

## 7. Reset semantics

When does `Pipeline::resetHistory()` need to be called? (Camera change, setting change, scene reload, …)

## 8. Performance notes

Expected GPU time on a reference scene (Bistro/Sponza) at 1080p on an RTX 40-series. Memory: how much `History` storage per pixel?

## 9. Golden test plan

Which scene, how many samples / frames to accumulate before capture, what tolerance, and what to inspect when the diff fails.

## 10. Decision log (algorithm-local)

Trade-offs made during implementation that are not load-bearing enough for an ADR.
