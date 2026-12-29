# Idriç compiler repairs and checks

The four changes below were unpublished on December 27, 2026. The recovered commits are linked below. The compiler changes are independent. The x86 process exit commit includes the argument-list change.

## Compiler package

[Installed compiler API](https://github.com/isomorphisms/Idric/commit/5e18b76943b94ae2939208a6db2c43374f38cca5) targets [Idriç cfdb86b1](https://github.com/isomorphisms/Idric/commit/cfdb86b188d5c1030ec3e7066d2d1da147424842). It adds the missing imports to the public package manifest and runs an isolated consumer after installation. The installed client failed with either module omitted and succeeded with both present. The check uses a fresh directory to keep source files from satisfying an incomplete installation.

With a diagnostic build of the [actual DEX backend](https://github.com/fuego-ironworks/idric-arm-thumb/blob/765214be642172832090df038d57ac1a16c0f59f/backend.ipkg), the uncorrected API typechecked all 14 modules but failed to generate the driver. After the fix the compiler generated the driver Scheme. Optimization exceeded local memory. Through the Chez interpreter it produced the same arithmetic DEX as the older pinned API. See [ai-ci issue 449](https://github.com/isomorphisms/ai-ci/issues/449). This experiment did not change the consumer pin.

## Exact FP8 fractions

[Exact FP8 fractions](https://github.com/isomorphisms/Idric/commit/1f8e916328d0269726cce88b3c72baa1ecda6aac) is a standalone replacement for the earlier local patch for [isomorphisms/Idric PR #134, “Idriç: introduce signed OCP FP8 E4M3/E5M2 source types”](https://github.com/isomorphisms/Idric/pull/134). It applies to the same [Idriç base](https://github.com/isomorphisms/Idric/commit/cfdb86b188d5c1030ec3e7066d2d1da147424842), preserves the existing edric012 files and uses edric013 for FP8. The conversion source matches the reviewed blob `77f66669789cdaa18bf272a06737061e7b023acb`. The updated test passed the healthy case and rejected eight intentionally altered cases. The checked implementation agreed with the independent integer calculation on 3,056 exact fractions. See [ai-ci issue 450](https://github.com/isomorphisms/ai-ci/issues/450). Native binary32 promotion and the [shared acceptance process](https://github.com/isomorphisms/flexible-pipes/issues/83) remain open.

The tab-separated `idric/benchmark.tsv` columns give the case, the four arguments for `Diagnostic.idric`, and the expected unsigned byte in decimal. The first argument is the exponent width (4 or 5). The second requests a signed zero for a zero numerator when it is a minus sign. The last two are the numerator and denominator. A single minus sign in the last column means rejection. The observed bytes in `actual.txt` follow the same row order.

The two compiler patches also applied together over [the division candidate](https://github.com/isomorphisms/Idric/commit/1261289d3fdfc8e26c40cbb61146e0794654b17f) in a local checkout of the affected files. The combined compiler job parsed with 30 steps. That was a compatibility check only. The new hosting steps have not run together.

## Native x86 argument lists and exit

The base is [the x86 callback commit](https://github.com/fuego-ironworks/idric-x86-aggressive-backend/commit/45b13b73dadff87a517e1e946e77a03d54964c4b). The [file-I/O branch after integration](https://github.com/fuego-ironworks/idric-x86-aggressive-backend/commit/e45412e46af8975d09840a50eccf5ac158cb5f79) has the same tree.

1. [Argument lists](https://github.com/fuego-ironworks/idric-x86-aggressive-backend/commit/40fabac8c9b8018121f74fb5351d9c20b6731b6a) adds a bounded specialization for a checked argument list. After application, the expected Git tree is `6cb24a41d12f063b288c69b09ed8153cb03b30cb`. The ordinary and optimized Python suites each had 97 passes and one skip. All 38 altered compiler outputs were rejected. Native Linux, Chez and independent expectations agreed on 48 observations. The empty startup stack was tested separately from a process with only argv[0].
2. [Process exit](https://github.com/fuego-ironworks/idric-x86-aggressive-backend/commit/8059fa1abff33ca3a608d2fa0f35ffe86c418e97) adds the explicit checked exit operation over the first patch. The expected tree is `bba41892362b316a7adba7670931365ab894ad4f`. The two suites each had 100 passes and one skip. Twelve Linux results agreed with Chez. Both targets rejected all nine invalid exit cases. The implementation requires an erased world, the exact foreign declaration and a status from 0 through 255. It does not implement general cleanup or unwinding.

For replay with the retained compiler output from [22c55e87](https://github.com/isomorphisms/Idric/commit/22c55e878269f42c0720a9b57bdd52ab2eec9712), set `IDRIC_ARGUMENT_LIST_HANDOFFS` to the absolute location of `x86/handoffs` and run `python3 -m unittest discover -s tests -v` from the patched repository. Repeat with `python3 -O -m unittest discover -s tests -v`. The skipped R128 emitter check requires a separate producer described in [ai-ci issue 451](https://github.com/isomorphisms/ai-ci/issues/451).

The checked BinaryFilePrefix trial reached System.prim__exit with the first patch. With both patches it stops at an action-valued branch in Prelude.Interfaces.when on Linux and NetBSD. It generated no file-reading executable. The separate standalone reader cross-build does not establish checked file I/O or execution on NetBSD.

## Additional evidence

`idric/Idric-155-1261289-controls.tsv` records the healthy run and four negative controls on the [candidate compiler archive](https://github.com/isomorphisms/Idric/actions/runs/52177618232/artifacts/18004461191). The signed-division changes themselves are already on GitHub in [isomorphisms/Idric PR #155, “Model ordinary division with negative integer operands”](https://github.com/isomorphisms/Idric/pull/155).

## December 27 review history

The [initial review](Idric-compiler-drafts.html), [first integration report](Idric-PR-progress.md) and [later report](Idric-PR-progress-2.md) preserve the state at each observation. CI statuses and branch counts are historical. [The compiler probes](probes/README.md) include the retained division, argument and shader examples.
