# ADR-0007: Concept + AnyPass (type-erased) for passes; no virtual

- **Status:** Accepted
- **Date:** 2026-05-29
- **Related:** [ADR-0006](0006-lightweight-pipeline.md), [ADR-0008](0008-mixin-composition-default.md)

## Context

`Pipeline` stores a heterogeneous, open-ended list of passes. Conventional OO would use a `class Pass { virtual ... }` base, but the maintainer's preference (consistent with the project's broader composition-over-inheritance stance — see [ADR-0008](0008-mixin-composition-default.md)) is to avoid inheritance hierarchies for core types.

The set of passes is open (research iteration creates new pass types regularly), so a `std::variant<…>` over a closed set is friction.

## Decision

A pass is **any struct satisfying the `PassLike` concept** — there is no `Pass` base class. Pipelines store passes via a small, type-erased `AnyPass` holder backed by a function-pointer table (not a vtable, not virtual dispatch).

```cpp
template <typename T>
concept PassLike = requires(T& t, PassBuilder& b, ShaderRegistry& sr,
                            CommandEncoder& cmd, const FrameContext& ctx) {
    { t.name() }           -> std::convertible_to<std::string_view>;
    { t.declare(b) }       -> std::same_as<void>;
    { t.compile(sr) }      -> std::same_as<void>;
    { t.record(cmd, ctx) } -> std::same_as<void>;
};  // onGui() detected via a trait; default no-op.

struct AnyPass {
    void*              state;
    const PassFnTable* fns;
};
```

Cross-cutting concerns (GUI knobs, reload tracking, per-pass timing) attach via **mixin helpers** — `[[no_unique_address]]` members or `using` type aliases — never via base classes.

## Alternatives considered

- **OO `class Pass { virtual ... }` base.** Rejected: inheritance hierarchy on the most frequently subclassed type in the codebase; conflicts with [ADR-0008](0008-mixin-composition-default.md).
- **CRTP (`template <class Derived> struct Pass`).** Rejected: still imposes a base; awkward for storing heterogeneous passes in `Pipeline`.
- **`std::variant<Pass1, Pass2, …>`.** Rejected: closed set, friction every time a pass type is added; the framework is supposed to make adding passes easy.
- **`std::function`-based pass.** Rejected: loses the structured contract that "every pass has these four members"; harder to extend (e.g., adding `onGui()` later).

## Consequences

- **Positive:** any struct with the right members qualifies; no inheritance baggage; mixin helpers attach as needed; performance is comparable to virtual dispatch (function-pointer indirection) with no vtable infrastructure.
- **Negative:** error messages from a struct missing a required member are concept-shaped, not "missing virtual override." Acceptable.
- **Follow-ups:** `PassFnTable` is constructed once per type via a small template (one cache line of function pointers).

## Trigger to reopen

A measurable hot-path overhead from `AnyPass` indirection (unlikely — passes record large chunks of work; the indirection is per-pass, not per-draw), or a strong ergonomic case for compile-time-known pass lists.
