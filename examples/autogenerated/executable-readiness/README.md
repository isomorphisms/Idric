# Executable readiness intent — review fixture

Proposed for [Idriç #164](https://github.com/isomorphisms/Idric/issues/164), following the ordinary module pattern in [#75](https://github.com/isomorphisms/Idric/issues/75). No parser, scheduler, process or compiler changes.

`Readiness.plan` checks declared prerequisites during a build. `PlanMain` exercises the contract using ordinary modules. The programmer specifies what counts as useful. In the search example the reader needs input and song titles before search works. Refresh can wait. Parsing a chart waits until someone opens it. The declarations put consumers before prerequisites so a planner that simply copies the list will fail. These are proposed dependencies, not measurements of Tablature.

`CliMain` increments a signed integer and flushes the answer before reading any requested diagnostics. The test starts the executable with an empty, open pipe for diagnostics. The parent must receive `-7` for input `-8` before it supplies the diagnostic text. Moving the read before the write still passes the finished-file tests but blocks this exchange. The timeout bounds a broken test and sets no performance target.

The declared graph is finite; for a graph of N jobs the closure needs at most N expansions. Stable topological ordering scans declaration order and chooses the first job whose prerequisites have completed. Explicit `After_first_result` roots and their prerequisites are the second phase; all remaining jobs default to demand. `On_demand` is a constraint, not a low-priority suggestion. Contradictory preferences, cycles including unreachable cycles, duplicate work names and unknown names are rejected. An override explicitly changes the first result and removes any conflicting preference. No semantic reordering of arbitrary effects is authorized.

For Tablature, `font` denotes text resources on the chosen presentation path, not necessarily a new font loader. The digit-only bitmap experiment is separate. A shell with offline instructions does not assert that a stored chart has been validated. If the first result is the checked chart and working actions, all of its prerequisites move into the first phase and the shell is optional. The graph is an initial model: existing eager `app.new` and static initialization must be audited before realizing these edges in an executable.

## Reproduce

Host independent reference (Python is an oracle only):

```
python3 oracle.py /tmp/readiness-explanations.json
python3 runtime_model.py
```

For the compiler check, use the absolute root of the checkout just built with the maintained Chez environment. Run from the example directory and supply a fresh absolute output path.

```
export IDRIC_REPO=/absolute/path/Idric
export IDRIC_EXPECTED_REF="$(git -C "$IDRIC_REPO" rev-parse HEAD)"
export IDRIC="$IDRIC_REPO/_/build/exec/idris2"
export CHEZ="$IDRIC_REPO/_/.tools/bin/scheme"
export PATH="$IDRIC_REPO/_/.tools/bin:$PATH"
export LD_LIBRARY_PATH="$IDRIC_REPO/_/build/exec/idris2_app${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export IDRIS2_PREFIX="$IDRIC_REPO/_/bootstrap-build"
export IDRIS2_PATH="$IDRIC_REPO/_/libs/prelude/build/ttc:$IDRIC_REPO/_/libs/base/build/ttc"
./run-idric.sh /tmp/readiness-idric-fresh
```

The negative typechecking fixture `RejectConstructed.idric` must fail with both `Constructed` and `Observed` in its diagnostic; `DisplayBoundary` must first check independently. This distinguishes a constructed View from an observed display at the type level. The public `Display_observed` constructor is only a modeling witness; a production adapter must own/hide witness construction and define an actual measured boundary. It does not prove physical visibility.

The oracle's paths explain phase selection. The runtime model rejects actions before completion, duplicate observation and completion from a stale Activity generation. These checks make no Android scheduling claim. The optional input can stay open indefinitely, so only `diagnostics` and its caller declare `covering`. The planner retains totality checking.

## Future compiler integration, only after host acceptance

Reuse `Compiler/ANF.idr` and backend checked export/reachability rather than a separate parser. At Idriç `b2f4c2488d0aa55cd947535eb9b61ff0e6bba963`, see `Compiler/ANF.idr` and `notes/lowering-decision-locations.md`. At android-NDK `56aafb1dbaa6bf909474c9f5e2e264c9fc0781c5`, `Backend/DEX/Codegen.idr` defines `lookup_anf_definition`, `reachable_functions`, `compile_dex` and managed plan functions. Existing reachability concerns inclusion, not first-result order.

Extend its *report* first: associate named phase roots with checked definitions; emit actual transitive known calls and locations from checked ANF, include all conservative branch targets, and preserve the explicit requirements for effectful foreign calls, callbacks and class initialization. Unknown dynamic call targets, import-time work and `<clinit>` effects must be explained as unknown or mandatory, never assumed deferrable. Do not hoist/sink work across I/O, failure, exceptions, or observation boundaries based on reachability alone. A discrepancy between declared and actual reachable calls refuses the optimization; an omitted preference defaults to the earliest required phase or demand only if it has no effect that is semantically required. Artifacts: checked ANF, selected roots, dependency path, owner/pass, reason, override, emitted plan, disassembly and separate runtime evidence. Narrow imports are a source organization mechanism, not a guarantee of separate loading, DEX verification, lazy initialization or code size reduction.
