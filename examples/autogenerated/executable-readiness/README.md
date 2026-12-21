# Executable readiness intent — review fixture

Proposed for [Idriç #164](https://github.com/isomorphisms/Idric/issues/164), following the ordinary module pattern in [#75](https://github.com/isomorphisms/Idric/issues/75). No parser, scheduler, process or compiler changes.

`ReaderFirst`, `ReaderLater`, `CliFirst`, and `CliLater` are narrow imports rather than a universal initialization module. `Readiness.plan` validates ordinary finite named declarations. It is intended to run during a build, not on the production startup path. The graph explicitly models prerequisites; it does not automatically discover them. `PlanMain` exercises the library contract. `CliMain` is a separate real executable source: increment an integer, write the answer, and read diagnostics only when requested. Its first-result contract is a successful stdout write, not receipt by another process (stdio buffering may remain).

The declared graph is finite; for a graph of N jobs the closure needs at most N expansions. Stable topological ordering scans declaration order and chooses the first job whose prerequisites have completed. Explicit `After_first_result` roots and their prerequisites are the second phase; all remaining jobs default to demand. `On_demand` is a constraint, not a low-priority suggestion. Contradictory preferences, cycles including unreachable cycles, duplicate work names and unknown names are rejected. An override explicitly changes the first result and removes any conflicting preference. No semantic reordering of arbitrary effects is authorized.

For Tablature, `font` denotes text resources on the chosen presentation path, not necessarily a new font loader. The digit-only bitmap experiment is separate. A shell with offline instructions does not assert that a stored chart has been validated. If the first result is the checked chart and working actions, all of its prerequisites move into the first phase and the shell is optional. The graph is an initial model: existing eager `app.new` and static initialization must be audited before realizing these edges in an executable.

## Reproduce

Host independent reference (Python is an oracle only):

```
python3 oracle.py /tmp/readiness-explanations.json
python3 runtime_model.py
```

Compiler execution with the startup attempt's known compiler pin `e7e03fdc896d3740c735c603b5fed792e6172d83` and a prepared maintained Chez environment:

```
export IDRIC_REPO=/absolute/path/Idric
export IDRIC="$IDRIC_REPO/_/build/exec/idris2"
export CHEZ="$IDRIC_REPO/_/.tools/bin/scheme"
export PATH="$IDRIC_REPO/_/.tools/bin:$PATH"
export LD_LIBRARY_PATH="$IDRIC_REPO/_/build/exec/idris2_app${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export IDRIS2_INC_CGS=chez
./run-idric.sh /tmp/readiness-idric-fresh
```

The negative typechecking fixture `RejectConstructed.idric` must fail with both `Constructed` and `Observed` in its diagnostic; `DisplayBoundary` must first check independently. This distinguishes a constructed View from an observed display at the type level. The public `Display_observed` constructor is only a modeling witness; a production adapter must own/hide witness construction and define an actual measured boundary. It does not prove physical visibility.

The oracle's paths explain phase selection; its runtime transition model rejects actions before completion, duplicate observation and stale Activity generation completion. Neither proves Android scheduling. No compiler run was available when preparing this review; all `.idric` checks and execution remain pending. Do not add language syntax to repair an unverified fixture.

## Future compiler integration, only after host acceptance

Reuse `Compiler/ANF.idr` and backend checked export/reachability rather than a separate parser. At Idriç `b2f4c2488d0aa55cd947535eb9b61ff0e6bba963`, see `Compiler/ANF.idr` and `notes/lowering-decision-locations.md`. At android-NDK `56aafb1dbaa6bf909474c9f5e2e264c9fc0781c5`, `Backend/DEX/Codegen.idr` defines `lookup_anf_definition`, `reachable_functions`, `compile_dex` and managed plan functions. Existing reachability concerns inclusion, not first-result order.

Extend its *report* first: associate named phase roots with checked definitions; emit actual transitive known calls and locations from checked ANF, include all conservative branch targets, and preserve the explicit requirements for effectful foreign calls, callbacks and class initialization. Unknown dynamic call targets, import-time work and `<clinit>` effects must be explained as unknown or mandatory, never assumed deferrable. Do not hoist/sink work across I/O, failure, exceptions, or observation boundaries based on reachability alone. A discrepancy between declared and actual reachable calls refuses the optimization; an omitted preference defaults to the earliest required phase or demand only if it has no effect that is semantically required. Artifacts: checked ANF, selected roots, dependency path, owner/pass, reason, override, emitted plan, disassembly and separate runtime evidence. Narrow imports are a source organization mechanism, not a guarantee of separate loading, DEX verification, lazy initialization or code size reduction.
