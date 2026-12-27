# Rocq quotation and candidate Idriç emitter

**One destination: Idriç.** This tree implements the first Rocq-side translation stage described in [the Rocq→Idriç architecture](../../../notes/rocq-to-idric-proof-preserving-translation.md).

## Implementation state

**Source committed; compilation UNRUN.** This is not yet a proved or fully functioning Rocq→Idriç compiler.

| File | Role |
| --- | --- |
| `ProofTerms.v` | Rocq source declarations: polymorphic identity, dependent list, equality and recursion examples |
| `IdricEmitter.v` | Gallina translator from MetaRocq `Ast.term` to candidate Idriç `.idric` text, with explicit obligations/rejections |
| `QuoteIdric.v` | `MetaRocq Run` uses `tmQuoteRecTransp` with opacity respected to quote the **named** `polymorphic_identity`; looks up its real type and body in the quoted environment and prints candidate text + obligations |
| `IdricEmitterTests.v` | Rocq `Example` statements exercising candidate rendering, de Bruijn scope, and fail-closed treatment of holes, loose references, `Prop` and `SProp` |
| `expected/RocqBridge.idric` | Handwritten identity candidate, checked separately on the target side |
| `QuoteProofTerms.v` | Earlier standalone MetaRocq quotation probe (still proposed/unrun), independent of the candidate emitter |
| `QuoteReflexivity.v` | Recursive quotation of an actual Rocq reflexivity proof; expected candidate mapping to Idriç `Refl` with unresolved logical-correspondence obligations |
| `expected/reflexivity/RocqBridge.idric` | Handwritten expected candidate for the reflexivity proof, checked separately on the target side |

The candidate emission includes explicit obligations for Rocq universe sorts, binder irrelevance, and the equality constructor correspondence. It does **not** silently turn those into proved equivalences.

Current supported term shapes: locally bound variables, dependent Π-types, lambdas, typed lets, nonempty application, and **conditional candidate** rendering of the known Rocq equality family/`eq_refl`. Other MetaRocq constructors reject with named diagnostics, including free variables, existentials, opaque/unknown constants, inductive families other than the explicit equality pattern, elimination, fix/cofix, primitives, and arrays.

These are explicit **current implementation limits**, not the intended eventual scope of Idriç or the emitter.

## Building the Rocq side

The API reference is [MetaRocq 9.1 at 23018834b4](https://github.com/MetaRocq/metarocq/tree/23018834b4b903a781da06b3b4db333fdc01b56a). Use this revision with Rocq 9.1. Its Template AST represents sorts with `tUniv`. Both candidate quotations request transparent bodies only. The key for equality is the structured kernel name and inductive index, since distinct module paths can print alike. The current work has not executed the following commands in such an environment; treat them as an acceptance procedure to be qualified, not receipts.

From this directory, with MetaRocq available on Rocq's load path:

```sh
rocq compile ProofTerms.v
rocq compile IdricEmitter.v
rocq compile IdricEmitterTests.v
rocq compile QuoteIdric.v
rocq compile QuoteReflexivity.v
```

The commands must be run with a consistent `-Q`/`-R` logical load path or project file appropriate to the pinned installation. The `Require Import`s in the local files assume that this directory is mapped into Rocq's load path. If the first commands fail, record the exact failure rather than assuming compatibility.

The `QuoteIdric.v` transcript deliberately labels:

```text
IDRIC_SOURCE_BEGIN
... proposed .idric source ...
IDRIC_SOURCE_END
IDRIC_UNRESOLVED_OBLIGATIONS_BEGIN
... source/target semantic obligations ...
IDRIC_UNRESOLVED_OBLIGATIONS_END
```

**Do not treat this transcript as an automatic safe file exporter.** Before automating extraction of the marked source region, inspect Rocq's actual output framing, enforce exactly one balanced marked region, preserve all obligations as an inseparable receipt, and reject unexpected text. Forbid overwriting existing source before the transcript is validated.

## Checking the Idriç target

The `rocq001` and `rocq002` test harness cases and the existing Idriç CI build workflow also typecheck the **handwritten expected candidate** files separately. These tests may pass even while Rocq quotation and source/target preservation are blocked.

Only after quotation has actually succeeded:

1. Compare the marked Idriç source text with `expected/RocqBridge.idric` for identity or `expected/reflexivity/RocqBridge.idric` for reflexivity. If generated source differs, investigate rather than rewrite the handwritten golden just to make it pass.
2. Check the actual generated `.idric` file using the pinned **Idriç compiler** on branch `Idriç` or an explicit integration revision, not a substitute upstream Idris 2 checker.
3. Audit the quoted global context, required dependency closure, source axioms, opacity, universe polymorphism, and binder relevance. The existing emitter records obligations but **does not discharge** them.
4. Separately establish whichever semantic correspondence theorem is claimed. An Idriç typecheck of proposed output is not equivalent to preserving Rocq's kernel proof.
5. Bind every source, plugin, emitter, Idriç and output revision plus the actual stages and exits into a Flexible Pipes / ai-ci acceptance receipt.

The two handwritten targets typechecked locally with the packaged Linux x86-64 Idriç compiler at `5601ad395c852602f680c953903ddfb019b6ae7f`. Both harnesses use the compiler exit status directly. Substituting a failing command must suppress the success line and fail the case. No Rocq quotation, generated source or preservation result follows from these checks.

## Negative cases to expand

The pure emitter tests currently reject `Prop`/`SProp` sort collapse, unresolved existential holes, unmatched globals, and out-of-scope de Bruijn indices. Future qualification needs end-to-end fixtures for axioms, `Qed` opacity, incomplete dependencies, universe mismatch, equality elimination, dependent pattern matching, induction, guarded/coinductive recursion, and the larger mathematical library corpus, including Dirichlet characters and Euler-product arguments.

All source files are additional groundwork for **one** destination, Idriç. No extra Idris 2, Oodriç, Adriç or Odriç output adapters are planned.
