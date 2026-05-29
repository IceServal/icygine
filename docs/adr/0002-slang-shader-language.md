# ADR-0002: Slang as the shader language

- **Status:** Accepted
- **Date:** 2026-05-19
- **Related:** [ADR-0005](0005-rgb-with-spectral-interfaces.md), [ADR-0010](0010-megakernel-pt-with-wavefront-future.md), [architecture §5](../architecture.md#5-shader--pipeline-layer-srcshader)

## Context

Algorithm research lives in shaders. The framework must let BSDFs, integrators, samplers, light samplers, RNGs, and tone mappers be swapped easily — ideally without rewriting their hosts. This calls for shader-language support for generics / interfaces and good Vulkan / SPIR-V tooling.

## Decision

**Slang** is the primary shader language. All shaders are written in Slang and compiled to SPIR-V at runtime via the Slang compiler library (also usable offline at build time). Reflection metadata produced by Slang drives descriptor set/binding generation and SBT layout.

## Alternatives considered

- **GLSL with `#include` glue.** Rejected: battle-tested but no generics; variants are simulated with `#define`, which becomes painful in a codebase with many BRDF / integrator / sampler combinations.
- **HLSL via DXC → SPIR-V.** Rejected: industry-standard syntax and good tooling, but slightly higher friction on Vulkan-specific resource bindings and no generics. Single-source for a future D3D12 backend is not a concern given [ADR-0001](0001-vulkan-only-rhi.md).
- **Mixed GLSL/Slang.** Rejected: two compilers, two reflection mechanisms, two cache stories. Not worth the marginal simplicity for trivial passes.

## Consequences

- **Positive:** Slang `interface`s express algorithm variation cleanly; reflection eliminates a class of hand-bookkeeping bugs around descriptor bindings and SBT layout; modular Slang code is reusable across passes.
- **Negative:** newer toolchain than GLSL/HLSL; less StackOverflow surface area; learning curve for contributors familiar only with GLSL.
- **Follow-ups:** shader layer wraps Slang reflection to produce `VkDescriptorSetLayout`s automatically; disk cache keyed on content hash.

## Trigger to reopen

Slang toolchain stagnation, regression in Vulkan/SPIR-V output, or a research target requires a feature Slang demonstrably cannot express.
