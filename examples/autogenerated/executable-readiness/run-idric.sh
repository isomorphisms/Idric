#!/bin/sh
# Use the compiler for this checkout. No fallback.
set -eu
src=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
: "${IDRIC_REPO:?path to compiler checkout}" "${IDRIC:?absolute executable path}"
out=${1:?absolute fresh output directory}
mkdir "$out"
expected_ref=${IDRIC_EXPECTED_REF:?expected compiler source revision}
test "$(git -C "$IDRIC_REPO" rev-parse HEAD)" = "$expected_ref"
ithon=${ITHON:-$IDRIC_REPO/runtime/ithon/ithon}
test -x "$ithon"
export ITHON_CHECK_RECEIPT="$out/ithon-checks.jsonl"
# Record identity; the environment must already have the maintained Chez toolchain.
"$IDRIC" --version > "$out/compiler-version.txt"
git -C "$IDRIC_REPO" rev-parse HEAD > "$out/compiler-commit.txt"
support=${IDRIC_SUPPORT:-$IDRIC_REPO/_/build/exec/idris2_app/libidris2_support.so}
for fixture in PlanMain CliMain DisplayBoundary; do
  "$IDRIC" -Werror --check --source-dir "$src" --build-dir "$out/checked" "$src/$fixture.idric"
done
for fixture in PlanMain CliMain; do
  "$IDRIC" -Werror --source-dir "$src" --build-dir "$out/checked" --output-dir "$out" "$src/$fixture.idric" -o "$fixture"
  cp "$support" "$out/${fixture}_app/"
done
"$out/PlanMain" > "$out/actual.tsv"
cmp "$src/expected.tsv" "$out/actual.tsv"
"$ithon" "$src/oracle.pi" "$out/explanations.json" > "$out/oracle.tsv"
cmp "$out/oracle.tsv" "$out/actual.tsv"
# Positive import/type control above; only this one mismatched receipt must fail.
if "$IDRIC" -Werror --check --source-dir "$src" --build-dir "$out/checked" "$src/RejectConstructed.idric" > "$out/negative.log" 2>&1; then
  echo 'contradictory boundary declaration accepted' >&2; exit 1
fi
grep -E 'Mismatch between:.*(Constructed.*Observed|Observed.*Constructed)' "$out/negative.log"
grep -F 'RejectConstructed:5:' "$out/negative.log"
printf '42\n' > "$out/cli.expected"
"$out/CliMain" 41 > "$out/cli.out" 2> "$out/cli.err"
cmp "$out/cli.expected" "$out/cli.out"; test ! -s "$out/cli.err"
printf 'diagnostic fixture' > "$out/diagnostics.txt"
"$out/CliMain" 41 --diagnostics "$out/diagnostics.txt" > "$out/cli.out" 2> "$out/cli.err"
cmp "$out/cli.expected" "$out/cli.out"
printf 'diagnostic fixture\n' > "$out/diagnostic.expected"
cmp "$out/diagnostic.expected" "$out/cli.err"
if "$out/CliMain" 41 --diagnostics "$out/nonexistent" > "$out/cli.out" 2> "$out/cli.err"; then exit 1; fi
cmp "$out/cli.expected" "$out/cli.out"
"$ithon" "$src/runtime_model.pi" "$out/CliMain"
test -s "$ITHON_CHECK_RECEIPT"
printf 'graph\tPASS\ncontradictory-receipt-typecheck\tREFUSED\ncli\tPASS\n' > "$out/receipt.tsv"
