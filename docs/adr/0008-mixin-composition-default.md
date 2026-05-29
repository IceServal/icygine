# ADR-0008: Mixin / composition as default; virtual only by ADR

- **Status:** Accepted
- **Date:** 2026-05-29
- **Related:** [ADR-0007](0007-concept-anypass.md), [coding-standards](../coding-standards.md)

## Context

icygine's core types — passes, materials, lights, integrators, samplers — naturally invite polymorphism. The default OO answer is virtual inheritance. The maintainer's preference, and the project's stylistic stance, is composition / mixin patterns for static structure and concepts + type erasure for open-ended polymorphism (see [ADR-0007](0007-concept-anypass.md)).

## Decision

- Core types are written as **`struct`** (default-public).
- Polymorphism uses one of three patterns, in order of preference:
  1. **C++20 concepts + type erasure** for open sets (e.g., passes — [ADR-0007](0007-concept-anypass.md)).
  2. **Mixin via `[[no_unique_address]]` members or `using` type aliases** for attaching cross-cutting concerns (GUI knobs, timing, reload tracking).
  3. **CRTP** when static dispatch is genuinely needed (compile-time specialization, no heterogeneous storage).
- **`virtual` is not permitted in core types without an ADR** justifying its use case.

This stance is consistent with how Slang `interface`s already organize the shader side: BSDFs, integrators, samplers, light samplers, RNGs, and tone mappers are interface-bound generics, not OO subclasses.

## Alternatives considered

- **OO-default with virtual hierarchies.** Rejected: deeper hierarchies are harder for both humans and AI agents to navigate; the project's "agent-readability" goal favors flat, textually obvious types.
- **No discipline (mix freely).** Rejected: consistency is itself a productivity feature; an agent should be able to predict the polymorphism style without checking each file.

## Consequences

- **Positive:** flat, textually obvious types; symmetry with the Slang interface style on the shader side; easier code review when surprises are required to be ADR-justified.
- **Negative:** patterns less familiar to contributors trained on OO C++; concepts produce different error messages than virtual overrides.
- **Follow-ups:** the coding standards document (when materialized) restates this rule; reviewers reject `virtual` in core types without an ADR.

## Trigger to reopen

A core type's behavior cannot be cleanly expressed by concepts + type erasure, CRTP, or mixins — at which point an ADR introduces `virtual` for that specific case.
