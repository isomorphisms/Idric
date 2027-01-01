"""Qualify quotation and target checking only. All obligations remain open."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import string
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMPILER = ROOT / "_/build/exec/idris2"
FRAME = re.compile(
    rb"IDRIC_SOURCE_BEGIN\n(.+?\n)IDRIC_SOURCE_END\n"
    rb"IDRIC_UNRESOLVED_OBLIGATIONS_BEGIN\n(.+?\n)"
    rb"IDRIC_UNRESOLVED_OBLIGATIONS_END\n", re.S)
REJECTIONS = """REJECT Rocq constant lacks an accessible body (axiom or opaque): QuoteRejections.sealed_identity
REJECT Rocq constant lacks an accessible body (axiom or opaque): QuoteRejections.missing_body
REJECT Unmapped Rocq global constant QuoteRejections.missing_body
REJECT Rocq Prop cannot be silently identified with Idriç Type
REJECT Rocq SProp needs an explicit Idriç logical/irrelevance interpretation
""".encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(directory, label, command, *, rejection=None, env=None):
    result = subprocess.run(command, cwd=directory, capture_output=True, env=env)
    (directory / (label + ".stdout")).write_bytes(result.stdout)
    (directory / (label + ".stderr")).write_bytes(result.stderr)
    with (directory / "processes.jsonl").open("a") as log:
        print(json.dumps(dict(argv=list(map(str, command)), exit=result.returncode,
                              stdout=digest(result.stdout), stderr=digest(result.stderr))), file=log)
    if rejection is None:
        ok = result.returncode == 0
    else:
        ok = result.returncode == 1 and rejection in result.stdout + result.stderr
    if not ok:
        raise RuntimeError(f"{label} exited {result.returncode}\n"
                           + (result.stdout + result.stderr).decode(errors="replace"))
    return result.stdout


def extract(transcript, declaration, driver=None):
    match = FRAME.fullmatch(transcript)
    if not match or transcript.count(b"IDRIC_") != 4:
        raise ValueError("missing, repeated or contaminated quotation")
    source, obligations = match.groups()
    lines = obligations.decode().splitlines()
    universe = re.escape("Transport and validate Rocq universe sort Type([(lvar0)]) in the Idriç checker")
    patterns = [universe]
    if declaration in ("reflexive_for_every_type", "shadowed_reflexivity"):
        equality = re.escape("Rocq Corelib.Init.Logic.eq / eq_refl to Idriç (=) / Refl: "
                             "prove the constructor, elimination and reduction correspondence")
        patterns += [equality, re.escape("Rocq equality instance: @{[(lvar0)]}"), universe, equality,
                     re.escape("Rocq eq_refl instance: @{[(lvar0)]}")]
    else:
        patterns += [universe]
    patterns += [
        re.escape("Rocq named declaration: ProofTerms." + declaration),
        r"Rocq universe instance: @\{\[Quote(?:Selector[12]|Idric|Reflexivity|Shadow)\.[0-9]+\]\}",
        "Rocq global and local universe constraints, opacity, and dependency closure require independent validation",
        "Generated Idriç source must pass its own checker; translation does not certify logical preservation",
    ]
    if len(lines) != len(patterns) or any(
            not re.fullmatch(pattern, line) for pattern, line in zip(patterns, lines)):
        raise ValueError(f"unexpected unresolved obligations: {lines}")
    if driver is not None and not lines[-3].startswith("Rocq universe instance: @{[" + driver + "."):
        raise ValueError("universe instance belongs to another driver")
    return source, obligations


def target(directory, source, compiler=COMPILER, *, reduction=None):
    directory.mkdir()
    path = directory / "RocqBridge.idric"
    path.write_bytes(source)
    env = dict(os.environ, PATH=str(ROOT / "_/.tools/bin") + os.pathsep + os.environ["PATH"],
               IDRIS2_PREFIX=str(ROOT / "_/bootstrap-build"),
               IDRIS2_PATH=os.pathsep.join(str(ROOT / "_/libs" / lib / "build/ttc")
                                           for lib in ("prelude", "base", "contrib")))
    command = [compiler, "--no-color", "--check", path.name]
    run(directory, "check", command, env=env)
    if path.read_bytes() != source:
        raise ValueError("checker changed generated source")
    broken = directory / "broken"
    broken.mkdir()
    token = b"missing_translation_witness"
    (broken / path.name).write_bytes(source.rsplit(b" = ", 1)[0] + b" = " + token + b"\n")
    run(broken, "reject", command, rejection=token, env=env)
    if reduction is not None:
        statements, swapped, expected_failure = reduction
        # Compile in disjoint directories. Both the candidate and its
        # wrong-binder control must typecheck before testing the reductions.
        for label, program, expected_error in (
            ("swapped", swapped, None),
            ("reduced", source + statements, None),
            ("swapped_reduced", swapped + statements, expected_failure),
        ):
            separate = directory / label
            separate.mkdir()
            trial = separate / path.name
            trial.write_bytes(program)
            run(separate, "check", command, env=env, rejection=expected_error)
            if trial.read_bytes() != program:
                raise ValueError("checker changed reduction fixture")


def selector_reduction(name, index, source):
    """Check both input orders, so neither a constant nor a swapped binder works."""
    if index not in (1, 2):
        raise ValueError("unknown selector")
    token = f"⇒ bound_{index})))\n".encode()
    if not source.endswith(token):
        raise ValueError("missing selector body")
    swapped = source[:-len(token)] + f"⇒ bound_{3-index})))\n".encode()
    forward, backward = ("True", "False") if index == 1 else ("False", "True")
    proof = (f"\nselector_forward : (RocqBridge.{name} Bool True False = {forward})\n"
             "selector_forward = Refl\n"
             f"\nselector_backward : (RocqBridge.{name} Bool False True = {backward})\n"
             "selector_backward = Refl\n").encode()
    return proof, swapped, b"selector_forward"


SHADOW_SOURCE = (
    "module RocqBridge\n\n"
    "shadowed_reflexivity : (bound_0 : Type) → (bound_1 : bound_0) → "
    "(bound_2 : bound_0) → (bound_2 = bound_2)\n"
    "shadowed_reflexivity = (\\bound_0 ⇒ (\\bound_1 ⇒ (\\bound_2 ⇒ Refl)))\n"
).encode()


def shadow_reduction(source):
    # Refl alone also checks against the captured type. Instantiate the
    # equality at the independently known inner value before reducing it.
    inner = b"(bound_2 = bound_2)"
    if source.count(inner) != 1:
        raise ValueError("missing dependent inner equality")
    captured = source.replace(inner, b"(bound_1 = bound_1)")
    proofs = (
        "\ninner_false : (the (False = False) "
        "(RocqBridge.shadowed_reflexivity Bool True False) = Refl)\n"
        "inner_false = Refl\n"
        "\ninner_true : (the (True = True) "
        "(RocqBridge.shadowed_reflexivity Bool False True) = Refl)\n"
        "inner_true = Refl\n"
    ).encode()
    return proofs, captured, b"inner_false"


def compile_rocq(directory, name):
    return run(directory, name, ["rocq", "compile", "-q", "-color", "off", name + ".v"])


def check_assumptions(directory, probes):
    declarations = [probe[1] for probe in probes]
    # Query the Rocq kernel separately from the quotation plugin. The final
    # declaration uses the test axiom indirectly and must expose it.
    commands = ["Require Import ProofTerms QuoteRejections."]
    commands.extend(f"Print Assumptions ProofTerms.{name}." for name in declarations)
    commands.append("Print Assumptions QuoteRejections.uses_global.")
    (directory / "Assumptions.v").write_text("\n".join(commands) + "\n")
    output = compile_rocq(directory, "Assumptions")
    closed = rb"Closed under the global context\s+" * len(declarations)
    control = rb"Axioms:\s+(?:QuoteRejections\.)?missing_body\s*:\s*forall A : Type,\s*A -> A"
    if not re.fullmatch(closed + control, output.strip()):
        raise ValueError(f"unexpected source assumptions: {output!r}")
    return dict(closed=declarations, axiom_control="uses_global", transcript=digest(output))


def candidate(directory, driver, declaration, expected, selector=None):
    transcript = compile_rocq(directory, driver)
    source, obligations = extract(transcript, declaration, driver)
    if source != expected:
        raise ValueError(f"{driver} emitted unexpected source: {source!r}")
    (directory / (driver + ".open")).write_bytes(obligations)
    reduction = selector_reduction(declaration, selector, source) if selector is not None else None
    if driver == "QuoteShadow":
        reduction = shadow_reduction(source)
    target(directory / driver, source, reduction=reduction)
    record = dict(driver=driver, source=digest(source), transcript=digest(transcript),
                  open_obligations=digest(obligations))
    if reduction:
        proof, swapped, _ = reduction
        record.update(reduction=digest(source + proof), swapped=digest(swapped),
                      swapped_reduction_rejected=digest(swapped + proof))
    return record


def qualify(directory):
    directory.mkdir(parents=True)
    head = run(directory, "head", ["git", "-C", ROOT, "rev-parse", "HEAD"]).decode().strip()
    versions = run(directory, "packages", ["opam", "list", "--installed", "--short",
                                           "--columns=package"]).decode().splitlines()
    missing = set((HERE / "opam-packages.txt").read_text().splitlines()) - set(versions)
    if missing:
        raise ValueError(f"missing pinned packages: {missing}")
    pins = run(directory, "pins", ["opam", "pin", "list"]).decode()
    for package in ("utils", "common", "template"):
        if not any(line.startswith("rocq-metarocq-" + package + ".dev ")
                   and any(part.endswith("#23018834b4b903a781da06b3b4db333fdc01b56a") for part in line.split())
                   for line in pins.splitlines()):
            raise ValueError(f"unexpected MetaRocq pin: {package}")
    version = run(directory, "rocq", ["rocq", "--version"])
    if b"9.1.1" not in version:
        raise ValueError(version)
    run(directory, "idric", [COMPILER, "--version"],
        env=dict(os.environ, PATH=str(ROOT / "_/.tools/bin") + os.pathsep + os.environ["PATH"]))
    for name in ("ProofTerms", "IdricEmitter", "IdricEmitterTests", "QuoteRejections",
                 "QuoteIdric", "QuoteReflexivity"):
        shutil.copyfile(HERE / (name + ".v"), directory / (name + ".v"))
    # Same type, two different inhabitants. Fresh names expose stale transcripts.
    probes = []
    for index, binder in enumerate(("outer", "inner"), 1):
        name = "select_" + "".join(secrets.choice(string.ascii_lowercase) for _ in range(16))
        with (directory / "ProofTerms.v").open("a") as terms:
            print(f"\nPolymorphic Definition {name} (A : Type) (outer inner : A) : A := {binder}.",
                  file=terms)
            for left, right in (("true", "false"), ("false", "true")):
                chosen = left if binder == "outer" else right
                print(f"Example {name}_when_{left} : {name} bool {left} {right} = {chosen} := eq_refl.",
                      file=terms)
        driver = "QuoteSelector" + str(index)
        template = (HERE / "QuoteIdric.v").read_text()
        (directory / (driver + ".v")).write_text(
            template.replace("polymorphic_identity", name).replace("quoted_identity", name))
        expected = (f"module RocqBridge\n\n{name} : (bound_0 : Type) → (bound_1 : bound_0) → "
                    f"(bound_2 : bound_0) → bound_0\n"
                    f"{name} = (\\bound_0 ⇒ (\\bound_1 ⇒ (\\bound_2 ⇒ bound_{index})))\n")
        probes.append((driver, name, expected.encode(), index))
    for name in ("ProofTerms", "IdricEmitter", "IdricEmitterTests"):
        compile_rocq(directory, name)
    if compile_rocq(directory, "QuoteRejections") != REJECTIONS:
        raise ValueError("wrong rejection diagnostics")
    (directory / "QuoteShadow.v").write_text(
        (HERE / "QuoteReflexivity.v").read_text()
        .replace("reflexive_for_every_type", "shadowed_reflexivity")
        .replace("quoted_reflexivity", "shadowed_reflexivity"))
    probes.extend([
        ("QuoteIdric", "polymorphic_identity", (HERE / "expected/RocqBridge.idric").read_bytes()),
        ("QuoteReflexivity", "reflexive_for_every_type",
         (HERE / "expected/reflexivity/RocqBridge.idric").read_bytes()),
        ("QuoteShadow", "shadowed_reflexivity", SHADOW_SOURCE),
    ])
    assumptions = check_assumptions(directory, probes)
    cases = [candidate(directory, *probe) for probe in probes]
    receipt = dict(head=head, cases=cases, logical_preservation="UNPROVED",
                   source_assumptions=assumptions,
                   compiler={str(p.relative_to(ROOT)): digest(p.read_bytes())
                             for p in [COMPILER, *COMPILER.with_name("idris2_app").glob("*")]
                             if p.is_file()},
                   inputs={p.name: digest(p.read_bytes()) for p in directory.glob("*.v")})
    (directory / "checked.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"{len(cases)} generated candidates checked. Logical preservation UNPROVED.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    qualify(parser.parse_args().new_directory.resolve())
