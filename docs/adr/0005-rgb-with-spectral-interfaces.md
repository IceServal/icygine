# ADR-0005: RGB rendering with spectral-shaped interfaces

- **Status:** Accepted
- **Date:** 2026-05-27
- **Related:** [ADR-0002](0002-slang-shader-language.md), [architecture §7](../architecture.md#7-render-layer-srcrender)

## Context

The framework's research targets — PT/MIS variants, ReSTIR (DI/GI/PT), and SVGF-style denoising — are typically formulated and benchmarked on RGB radiance in the published literature. Spectral rendering (e.g., hero-wavelength sampling) is valuable for dispersion, fluorescence, and accurate ground-truth color science, and a number of modern reference codes (pbrt-v4, Mitsuba 3) are spectral.

The ray payload's radiance/throughput type is the most-touched data structure in the codebase. Refactoring it later touches every shader.

## Decision

icygine renders in **RGB** in v1. However, the radiance/throughput type used by every shader is a **Slang `Radiance` alias** (currently `float3`), used everywhere instead of bare `float3`. BSDF and light `interface` signatures take and return `Radiance` and conceptually evaluate at "the current sample," even though wavelength state is empty.

A future spectral migration is a `Radiance` redefinition (`float3` → wavelength-sample bundle) plus interface-signature updates, not a sweep across every shader.

## Alternatives considered

- **Pure RGB everywhere (`float3` directly).** Rejected: the alias has zero runtime cost and preserves a clean migration path that pure-RGB would foreclose.
- **Build spectral from day one.** Rejected: all three target algorithms are RGB-formulated in the literature; going spectral now means either (a) translating against RGB baselines, or (b) re-deriving every algorithm in spectral. Both eat the research speed the framework exists to buy.

## Consequences

- **Positive:** RGB simplicity now, with near-zero cost, and a known migration path. New BSDFs and light models start with the right interface shape regardless of when (or whether) spectral lands.
- **Negative:** marginal: the alias adds one indirection a reader must follow when reading code.
- **Follow-ups:** all radiance-carrying variables in Slang use `Radiance` (and `Throughput`); reviewers reject bare `float3` for radiance values.

## Trigger to reopen

A research target requires wavelength-dependent effects (dispersion, fluorescence, accurate caustic colour, spectral color science benchmarks) — at which point this ADR is superseded by a "spectral rendering" ADR.
