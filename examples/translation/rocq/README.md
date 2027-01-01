# Rocq quotation and candidate Idriç emitter

**One destination: Idriç.** This tree implements the first Rocq-side translation stage described in [the Rocq→Idriç architecture](../../../notes/rocq-to-idric-proof-preserving-translation.md).

## Implementation state

The [translation job](../../../.github/workflows/rocq-translation.yml) checks five generated Idriç files. The two functions below have identical types. A translator that always selects the innermost variable can pass a typecheck and still get the first function wrong.

```coq
Polymorphic Definition first (A : Type) (outer inner : A) : A := outer.
Polymorphic Definition second (A : Type) (outer inner : A) : A := inner.
```

[qualify.pi](qualify.pi) gives these declarations fresh names on each run and checks that the equations end in `bound_1` and `bound_2` respectively. It also quotes identity, reflexivity and a proof under a shadowed name. The two handwritten files serve only as byte comparisons in this job.

In [the shadowing example](ProofTerms.v), both arguments are called `value`. The second occurs in the result type. If the emitter accidentally captures the first, the same proof body `Refl` still typechecks. Applying the proof to `True` then `False` must yield a witness of `False = False`. Both kernels check reduction to reflexivity with each input order. A separate Idriç control replaces only the result indices with the outer binder. It must typecheck on its own and fail at `inner_false` when applied.

| File | Role |
| --- | --- |
| `ProofTerms.v` | Rocq source declarations: polymorphic identity, dependent list, equality and recursion examples |
| `IdricEmitter.v` | Gallina translator from MetaRocq `Ast.term` to candidate Idriç `.idric` text, with explicit obligations/rejections |
| `QuoteIdric.v` | `MetaRocq Run` uses `tmQuoteRecTransp` with opacity respected to quote the **named** `polymorphic_identity`; looks up its real type and body in the quoted environment and prints candidate text + obligations |
| `IdricEmitterTests.v` | Rocq `Example` statements exercising candidate rendering, de Bruijn scope, and fail-closed treatment of holes, loose references, `Prop` and `SProp` |
| `expected/RocqBridge.idric` | Handwritten identity candidate, checked separately on the target side |
| `QuoteProofTerms.v` | Standalone MetaRocq quotation probe, independent of the candidate emitter |
| `QuoteReflexivity.v` | Recursive quotation of an actual Rocq reflexivity proof; expected candidate mapping to Idriç `Refl` with unresolved logical-correspondence obligations |
| `expected/reflexivity/RocqBridge.idric` | Handwritten expected candidate for the reflexivity proof, checked separately on the target side |

The candidate emission includes explicit obligations for Rocq universe sorts, binder irrelevance, and the equality constructor correspondence. It does **not** silently turn those into proved equivalences.

Current supported term shapes: locally bound variables, dependent Π-types, lambdas, typed lets, nonempty application, and **conditional candidate** rendering of the known Rocq equality family/`eq_refl`. Other MetaRocq constructors reject with named diagnostics, including free variables, existentials, opaque/unknown constants, inductive families other than the explicit equality pattern, elimination, fix/cofix, primitives, and arrays.

These are explicit **current implementation limits**, not the intended eventual scope of Idriç or the emitter.

## Reproduce the check

Use the Linux setup in [rocq-translation.yml](../../../.github/workflows/rocq-translation.yml). It builds OCaml 4.14.2, Rocq 9.1.1, Stdlib 9.0.0 (required by the Coq compatibility package), Equations 1.3.1+9.1 and the Utils, Common and Template packages from [one MetaRocq commit](https://github.com/MetaRocq/metarocq/tree/23018834b4b903a781da06b3b4db333fdc01b56a). The [package list](opam-packages.txt) fixes the dependency versions. The opam index itself is live. Use a clean checkout and the Idriç bootstrap from that checkout. The executable is named `_/build/exec/idris2`.

Set `IDRIC_ROOT` to the absolute Idriç checkout path after bootstrapping and installing the qualification switch. Set `ITHON_ROOT` to the [pinned Ithon checkout](https://github.com/isomorphisms/ithon/tree/d6e83969f82512e920fb17b44326cb54f31d015c). Both checks use Ithon’s static frontend. The output directory must be new.

```sh
bridge="${IDRIC_ROOT:?}/examples/translation/rocq"
ithon="${ITHON_ROOT:?}/ithon"
"$ithon" "$bridge/test_qualify.pi" &&
    opam exec --switch=qualification -- "$ithon" "$bridge/qualify.pi" "$(mktemp -d)/translation"
```

## Interpreting the result

1. Rocq compiles the copied declarations, emitter and Gallina examples in a fresh directory. [QuoteRejections.v](QuoteRejections.v) must successfully quote a sealed definition, an axiom, a reference to the axiom, `Prop` and `SProp`. Each must yield its exact refusal. A failed plugin invocation cannot count as a refusal.
2. Each positive quotation must produce exactly one source region and one complete unresolved-obligations region on stdout. The checker input comes directly from the source capture. Each case has its own directory and build cache. The checker must also reject a separate copy with an undefined witness and name that witness.
3. The job retains the actual inputs, raw streams, command exits, open obligations and compiler hashes. Only a complete run writes `checked.json`. The selector names vary and the retained inputs allow inspection of the exact run. This detects stale output and ordinary fixture substitution. It assumes a trusted build and runner.
4. For each polymorphic selector, Rocq checks two reductions on opposite Boolean inputs by reflexivity. Idriç checks the same reductions against the emitted bytes. A separate copy with the other bound variable must still typecheck alone and then fail specifically on the forward equality. The compiler transcripts and both programs are retained in separate directories. The universe instance must name the driver that emitted it.
5. The generated `Assumptions.v` queries Rocq about every selected declaration. Each must be closed under the global context. A control that refers to an axiom indirectly must reveal `missing_body`. The job retains the queries and the answers. This checks the selected source roots, leaving general environment transport, universe consistency, relevance, equality correspondence and semantic preservation open.

The historical `rocq001` and `rocq002` cases exercise only the target fixtures. [ai-ci #447](https://github.com/isomorphisms/ai-ci/issues/447) records how normalized output can hide a failed process. [test_qualify.pi](test_qualify.pi) checks failures independently of the inherited golden runner.

## Remaining work

Qualify universe mismatch, equality elimination, dependent pattern matching, induction and guarded recursion. A preservation claim would additionally require an interpretation of the source environment, proof of the correspondence and independent review of the evidence.
