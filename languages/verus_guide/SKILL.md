---
name: verus
description: >
  Verus (formal verification for Rust): verus! macro, spec/proof/exec modes,
  requires/ensures/invariants, spec functions (open/closed/uninterp), triggers and
  quantifiers, ghost/tracked code, vstd (Seq/Set/ISet/Map/IMap, Vec, View),
  SMT debugging (nonlinear_arith, bit_vector, integer_ring, fuel),
  performance (rlimit, profiling, opaque/reveal, assert-by, calc, spinoff),
  mutable references, traits, type invariants, interior mutability, concurrency,
  cargo verus, ghost erasure, TCB and no-cheating mode.
  Load when writing, verifying, debugging or reviewing Verus code or proofs.
category: languages
version: "0.0.0-2026-12-13-1030"
tags: [verus, rust, formal-verification, smt, z3, vstd, proof, specifications, invariants, triggers]
license: MIT
---

# Verus (formal verification for Rust)

## Use When
- Writing or reviewing Rust code annotated with the `verus!` macro (or `#[verus_spec]`)
- Proving functional correctness, memory safety or absence of overflow/panics
- Debugging a failing proof: assertion, precondition, postcondition, invariant, trigger, rlimit
- Designing specs: `requires`/`ensures`, `spec fn`, invariants, `View` implementations
- Tuning SMT performance: `opaque`/`reveal`, `assert ... by`, `spinoff_prover`, rlimit
- Working with `vstd` collections, mutable references, traits, interior mutability, concurrency

## Core Rules
- One language, three modes: `spec` (pure math), `proof` (ghost proofs), `exec` (compiled Rust).
  `exec` is the default; every value crossing an exec API must be `exec` mode (use `Ghost`/`Tracked`).
- Specs are contracts: `requires` is assumed in the callee and checked at the caller;
  `ensures` is checked in the callee and assumed at the caller. Weak specs verify nothing useful.
- `assert` is a proof obligation checked by Z3; `assume` is an unchecked axiom. No finished proof
  should contain `assume` outside trusted code. `admit()` is an explicit proof hole.
- Spec arithmetic never overflows: Verus widens `+`, `-`, `*` to `int` (except `nat` op `nat`).
  Exec arithmetic must be proved overflow-free; division/mod by zero must be proved impossible.
- `int` and `nat` are ghost-only, unbounded mathematical integers; `usize`/`isize` may be 32 or 64 bits.
- Triggers program quantifier instantiation. Bad triggers cause matching loops and timeouts.
  Prefer triggers that mention every quantified variable and the data being reasoned about.
- Recursive spec/proof functions must terminate (`decreases`); spec functions get 1 unit of fuel
  by default, so recursive facts usually need `reveal_with_fuel` or an inductive lemma.
- `open` exposes a spec body to all callers, `closed` hides it outside the module, `opaque` hides it
  even inside the module until `reveal`. Use `closed`/`opaque` deliberately for performance.
- Collections are extensional: `==` may need `assert(a =~= b)` (auto-promoted inside
  `assert`/`ensures`/`invariant`); nested collections need `=~~=` or `#[verifier::ext_equal]`.
- Every exec value has a `View` (`x@`) when a spec abstraction exists: `Vec<T>` → `Seq<T>`,
  `HashMap` → `Map`. Implement `View` for custom types instead of leaking internals.
- Keep the trusted computing base tiny: `external_body`, `assume_specification`, axioms,
  `external` are assumptions. Use `--no-cheating` and `#[verus::trusted]` to confine them.
- Verify incrementally: `--verify-function`, `--verify-module`, `cargo verus focus`; never trust
  a green run made with `--no-verify` or partial flags.
- Prefer short functions and small SMT contexts: split proofs into lemmas, use `assert(F) by { ... }`.

## Core Patterns
```rust
use vstd::prelude::*;

verus! {

// Recursive spec function: must terminate (decreases) and costs fuel to unfold
spec fn triangle_spec(n: nat) -> nat
    decreases n,
{
    if n == 0 { 0 } else { n + triangle_spec((n - 1) as nat) }
}

// Spec contract + exec implementation
fn add_one(x: u8) -> (r: u8)
    requires x < 255,
    ensures r == x + 1,
{
    x + 1
}

// Pure math function (visible in this module; `open` to expose to callers)
pub open spec fn min(a: int, b: int) -> int {
    if a <= b { a } else { b }
}

// Lemma: proof function, must terminate
proof fn lemma_min_le(a: int, b: int)
    ensures min(a, b) <= a, min(a, b) <= b,
{
}

// Loop with invariants: the invariant must hold before, during and after the loop
fn triangle(n: u32) -> (sum: u32)
    requires triangle_spec(n as nat) <= u32::MAX,
    ensures sum == triangle_spec(n as nat),
{
    let mut i: u32 = 0;
    let mut s: u32 = 0;
    while i < n
        invariant
            i <= n,
            s == triangle_spec(i as nat),
            triangle_spec(n as nat) <= u32::MAX,
        decreases n - i,
    {
        i = i + 1;
        s = s + i;
    }
    s
}

// Quantifier with an explicit trigger
proof fn all_even_implies_even(s: Seq<u64>)
    requires forall|i: int| 0 <= i < s.len() ==> #[trigger] s[i] % 2 == 0,
    ensures forall|i: int| 0 <= i < s.len() ==> s[i] % 2 == 0,
{
}

} // verus!
```

## File Map
| File | Content |
|---|---|
| `00-introduction.md` | What Verus is, architecture, guarantees, modes, supported subset |
| `01-installation-toolchain.md` | Releases, rustup toolchain, Z3/Singular, CLI, `cargo verus`, building from source |
| `02-specifications.md` | `verus!`, requires/ensures, integer types, spec vs exec arithmetic, equality |
| `03-modes-and-functions.md` | spec/proof/exec modes, spec fn openness, recommends, proof blocks, consts |
| `04-recursion-loops-induction.md` | decreases, fuel, induction, while/for, invariants, break, iterators |
| `05-datatypes-vstd.md` | structs/enums, `View`, Seq/Set/ISet/Map/IMap, exec collections |
| `06-quantifiers-triggers.md` | forall/exists/choose, triggers, matching loops, assert-forall, broadcast |
| `07-proof-development.md` | assert/assume methodology, invariant discovery, overflow, extensionality |
| `08-smt-debugging.md` | Why proofs fail, nonlinear, bit vectors, fuel, axiom gaps, error triage |
| `09-performance.md` | rlimit, timing, profiler, opaque/reveal, assert-by, calc, compute, spinoff |
| `10-references-traits-invariants.md` | Mutable refs (`old`/`final`), traits, type invariants, external trait specs |
| `11-interior-mutability-concurrency.md` | Cell/InvCell/PCell, tracked permissions, raw pointers, VerusSync, logatom |
| `12-container-case-study.md` | Binary search tree: spec-first design, type invariants, generics, Clone, get_mut |
| `13-tooling-and-integration.md` | cargo verus, verusdoc, erasure, IDE, CI, unverified interop, TCB |
| `14-reference.md` | Signature clauses, attributes, operators, prover modes, CLI flag reference |
| `15-project-practical.md` | Layering specs, proof engineering rules, anti-patterns, checklist |
| `16-coverage-and-limits.md` | Coverage matrix vs the official guide, mechanical concept check, limits |

## Read Order
Linear for learning (`00`→`15`). For a failing proof jump to `07`/`08`/`09`; for API design
start at `02`/`03`; for SMT timeouts go to `06` (triggers) then `08`/`09`.

## Prereqs
Solid Rust (ownership, traits, generics, iterators). No prior formal-methods background assumed;
basic first-order logic helps. Verus toolchain pinned to Rust 1.100.1, Z3 4.16.0.
