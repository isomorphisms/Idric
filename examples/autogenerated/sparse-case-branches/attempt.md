# A third distinction on one path

## Purpose and type-system sketch

Keep the mode, degree, tag argument order from
[the experiment](https://github.com/isomorphisms/Idric/issues/173).
A finite mode has two constructors. The degree is a Number so that
0 and 8 can reach the same rejection. A finite tag can have more
constructors than the number mentioned in the rules.

* `select_row : key_mode → Number → annotation → IO Number` prints the
  selected action before returning its value. Two rows may return the same
  value and emit different actions. A late rule overlaps earlier tags.
* A literal interpreter tries rows in source order, compares all three
  constraints and stops at the first match. Exhaust the small input space,
  including rejections. Check both prints and the returned result.
* Inputs that are delayed, erased or indexed need a conservative split.
  Binding an input and using it in a continuation must still work. A
  wildcard must never force a delayed computation.
* The compiler test needs the checked case dump and an actual Chez run.
  For measurements retain the original runtime tree, the one-step form,
  Chez source and compiled program separately. Code size and tests executed
  are independent observations.

## Prediction before running

Splitting on mode first passes the remaining rules as the failure arm of
successive degree tests. Put a closed degree first only when the two side
columns satisfy the runtime restrictions. Expect a distinct tag test on
minor seven and no tag test on the ordinary paths. A fully specified
matrix gives no such reason to change the order.

## What to run

[Generate.idric](Generate.idric) prints real source for each finite
experiment. The compiler first rejected a generated name `mark_0`
because the character after an underscore has to be a lowercase letter.
The generator now prints `mark0` and so on. No fallback compiler is used.
[measure.ss](measure.ss) uses the backend's own Scheme reader to visit
the emitted selector. It also runs the literal ordered interpreter.

After `./edric bootstrap`, invoke the checkout's `_/.tools/bin/scheme`
with `--script`, the absolute path of `measure.ss`, and four arguments
in order.

1. Absolute Idriç checkout containing the experiment and the bootstrapped libraries.
2. Absolute compiler program, normally `_/build/exec/idris2_app/idris2.so`.
   Its support library must be alongside it.
3. Absolute path to a fresh results directory. Retain stdout as TSV.
4. `candidate` for all checks or `baseline` to permit a larger selector
   and record its cost. Both modes check observable behavior.

Use the same checkout for the support libraries and generator with each
compiler. The source is regenerated for every trial. Compare the resulting
`Main.idric` files byte for byte across compilers. The output directory holds
the sources, compiler version, logs, unmodified compiled programs, traces
and generated Scheme, so any aggregate can be inspected.

* Fixed cases name two exceptions among 4, 32 and 64 tags. Sparse cases
  name every tag except the last, which reaches the overlapping minor
  fallback. Dense cases enumerate every triple. Each run visits major then
  minor, degrees 0 through 8, tags in ascending order. The first minor
  seventh prints `100/7`, the second `101/8`. Major seven prints `7/7`.
* The ordinary executable prints an action, slash and returned value per
  input. A probe copy adds a trace character before each `equal?` test
  inside `Main-select_row`. A vertical bar starts each call. The letters
  `m`, `d` and `t` denote the mode, degree (including predecessors) and tag.
  Replay must agree with the ordinary program. Counts describe executed
  Chez source comparisons, independent of machine instruction fusion.
* The end-to-end timer covers a fresh Chez compilation and case dump.
  A separate fresh `--check` logs runtime `match` selections, raw edge
  counts including defaults, and printed occurrences of the rejection
  with both arguments 999. `--cg idric-one-step` emits the handoff body.
  Count the selector and all its lifted lambdas. Line byte counts omit
  newlines. The complete program file includes the driver and runtime.
* The number of alternatives in `--dumpcases` must agree with the one-step
  and generated equality counts. The upper bound for this sparse fixture
  is eight degree tests plus two mode arms plus the explicit tag arms.
  The controls compile an expanded equivalent and a version missing
  just the second specific minor rule. Each must fail a different check.

## Observations, January 2, 2027

Linux x86-64, threaded Chez 10.4.1, default case strategy. The compiler
[baseline](https://github.com/isomorphisms/Idric/commit/929cb2a805c80b780cee837684d163bda7515708)
came from [the exact-head package](https://github.com/isomorphisms/Idric/actions/runs/53153241895/artifacts/18408400153).
The candidate was bootstrapped locally at
`e2b44d288335ea34913225a5a31a7cfda9f90046`. Its tree
`156c40b8e1331f8f793c02de497da03edb8f86fc` exactly matches the
[compiler commit](https://github.com/isomorphisms/Idric/commit/034f840a001ab290f5d744d59d949ec1080d6706).
Both ran via the same
local Scheme executable with the same bootstrap library prefix. The
respective compiler program SHA-256 digests were
`9da6dc654c50742bca2e975fe5502f4c2e71112e0f7b22afc3d72c0d5b95f794`
and `edb4e0de29518c979dd67109ed864382e1b9dbf8380adc86b08871cfeaeadf48`.

| Sparse, 32 tags | Baseline | Candidate |
| --- | ---: | ---: |
| Runtime column selections | 34 | 25 |
| Raw edges including defaults | 488 | 57 |
| Raw rejection occurrences | 119 | 9 |
| Case nodes after lowering | 43 | 10 |
| Constant arms, case dump and one-step | 105 | 41 |
| One-step selector and lifted lambdas, bytes | 11,136 | 4,605 |
| Chez selector source, bytes | 6,138 | 2,448 |
| Comparisons across 448 valid inputs | 3,311 | 2,863 |
| Comparisons for the 32 minor sevenths | 1,071 | 847 |
| Tag comparisons on all other inputs | 0 | 0 |

In [CaseBuilder](../../../Core/Case/CaseBuilder.idr), the first split
previously partitioned on mode. `mixture` builds the rest first and
passes it to `varRule`. The following degree tests use that tree as
the failure arm through `caseGroups.altGroups`. Copies are already visible
in the raw runtime tree. After simplification, the generated selector
references the common rejection helper 30 times and calls the rejection
directly four times. Degree first leaves two references and one direct
call. The helper remains a single definition in both. The 39 valid
leaves cover six degrees, major seven and 32 minor sevenths. The 41
constant arms comprise eight degree tests, two mode alternatives
and 31 explicit tags. The remaining tag uses the implicit default.

Both compilers passed all 3,096 inputs, including invalid degrees.
The dense 32-tag case has 466 constant arms on each and identical case
and one-step dumps. With two explicit tags, growing the type from four
to 64 leaves the candidate selector identical at 1,007 bytes. The
fully expanded control printed all 576 correct rows but had 466 arms.
Dropping mark1 left only 40 arms and changed just `101/8` to `900/99`.
The normal `./edric --emit-one-step` wrapper reproduced the sparse
32-tag handoff body SHA-256
`9c8176b4a1bb7b56850e6fcc3614e97d37cdc74cdda186cb9c46d42b907c9f03`.

The [golden test](../../../_/tests/idris2/casetree/casetree007/Main.idric)
uses both side tags and the degree in the final binding. It distinguishes
equal results with different effects, tests dependent and erased inputs,
and would crash if either unused delayed value were forced. The three
guard definitions retained identical case dumps. The default selector
went from 45 to 11 arms, while `-Xcase-tree-opt` retained its original dump.
The local `./edric test --only idris2/casetree` run passed all eight tests.
The corresponding `idris2/coverage` run passed all 36.

For [Tablature](https://github.com/dilapidated-shed/tablature/tree/e6862820babf8d6306c4469a75037b170b9f4834/examples/autogenerated/chordreader),
compile the unchanged `KeyRows.idric` with `Music.idric` and `Key.idric`
as siblings, `-Werror --cg chez --dumpcases cases.txt`. Run the executable
and pass the checkout and output paths to its
[Lua check](https://github.com/dilapidated-shed/tablature/blob/e6862820babf8d6306c4469a75037b170b9f4834/contingency/key-regression-test.lua).
Both runs retained 14 constant arms over 11 degree case nodes. Entire
case dumps matched. All 2,142 rows matched the Lua implementation and
the 76,233-byte output SHA-256 was
`e36e584818726b87ab44e4c841f6a4ca7fbee2b98debe8771e5aa7108e5a3d24`.

## Remaining boundary

The rule changes the split order for a specific sparse pattern shape.
It does not introduce continuation interning or generate indexed tables.
Any broader rule needs evidence for the bindings carried into each
continuation and the demand on delayed arguments. Keep the equal-result
effect pair, the delayed crashes and the dense control when testing it.
These are host observations. See [the companion calculation](https://github.com/walnut-burgundy/computer-science/issues/93)
for the separate native representation question.
