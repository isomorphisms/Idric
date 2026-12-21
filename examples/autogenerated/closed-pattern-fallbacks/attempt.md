# Runtime matching of closed values and tags

## Purpose

Tablature's scale table mixes mode-specific and mode-independent rules.
Inspecting mode first makes each mismatch of a degree repeat later rules.
The original table had 1,751 constant alternatives before DEX lowering.

## Type-system sketch

`degree_semitones : key_mode → Number → Maybe Integer` accepts the seven
degrees of a major or natural minor scale. Zero and values above seven return
`Nothing`. The first matching row wins even for overlapping patterns.
`main : IO ()` prints both tables, checks a bound wildcard, overlapping IO
actions, an erased index and a delayed input. It also inspects the runtime
case dump for excess alternatives. The public
types, clause order and compile-time reduction must stay intact. The
transformation should not inspect a delayed value, force an erased argument
or use a scrutinee with a dependent type earlier than before.

## Idriç attempt

The test lives in the compiler's existing golden suite under
`_/tests/idris2/casetree/casetree006`. The suite invokes its `run` entry
through `sh` by contract. The test program and checks are in `Main.idric`.
The output comparison targets the Chez compiler and runtime.

## Result and scope

The new rule applies only at runtime, with exactly two known unrestricted
plain data types. One column alternates between variables and nullary tags.
The other contains fully applied, closed constructor patterns, with an
optional final catch-all in both columns. Prioritize the closed values and
run the existing viability check. Outside this case the existing policy
still applies, including when the experimental heuristics are requested.

On the unchanged Tablature `KeyRows` program, the pinned compiler at
`e7e03fdc896d3740c735c603b5fed792e6172d83` emitted 1,751 constant
alternatives in `Key.degree_semitones`. Its experimental `-Xcase-tree-opt`
emitted 88. This patch on the default path emits 14 across 11 case nodes.
All three Chez outputs match the same 2,142 key and interval rows.
The other definitions in the default case dump were unchanged.
These checks establish code shape and host behavior. DEX loading and Android
display require separate tests.
