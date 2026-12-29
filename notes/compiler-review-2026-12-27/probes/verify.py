"""Replay checked handoffs on x86-64 Linux and the saved shaders on a surfaceless EGL host."""
import argparse
import hashlib
import os
import pathlib
import platform
import subprocess
import sys
import tempfile

root = pathlib.Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--backend", type=pathlib.Path, help="Path of the pinned backend/idric_x86.py")
parser.add_argument("--mesa", action="store_true", help="Check both saved GLSL programs with EGL")
args = parser.parse_args()
if not args.backend and not args.mesa:
    parser.error("Choose --backend, --mesa or both")
if not __debug__:
    parser.error("Enable Python assertions for these tests")
for row in (root / "SHA256SUMS").read_text().splitlines():
    digest, name = row.split("  ", 1)
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
if args.backend:
    assert (platform.system(), platform.machine()) == ("Linux", "x86_64")
    backend = args.backend.resolve(strict=True)
    for row in (root / "backend-pins.tsv").read_text().splitlines():
        name, digest = row.split("\t")
        assert hashlib.sha256((backend.parent / name).read_bytes()).hexdigest() == digest, name
    with tempfile.TemporaryDirectory() as scratch:
        for case in ["arguments/SingleList", "arguments/SingleArgument", "arguments/SingleByIndex",
                     "chain/NativeDivision", "chain-mutant/NativeDivision"]:
            source = root / (case + ".idric")
            handoff = root / (case + ".one-step")
            for target in ("linux-x86_64", "netbsd-x86_64"):
                exe = pathlib.Path(scratch) / (case.replace("/", "-") + target)
                result = subprocess.run([sys.executable, str(backend), "--source", str(source), "--target",
                                         target, str(handoff), "-o", str(exe)], capture_output=True,timeout=30)
                if case in ("arguments/SingleList", "arguments/SingleArgument"):
                    assert result.returncode and not exe.exists()
                    message = result.stderr.decode().splitlines()[-1]
                    assert "recursive_call" in message and "getArgs" in message and message.endswith(
                        "Prelude.Types.takeUntil -> Prelude.Types.takeUntil"), message
                    print(target, case, message)
                    continue
                assert result.returncode == 0, result.stderr[-500:]
                assert exe.read_bytes().startswith(b"\x7fELF")
                print(target, case, hashlib.sha256(exe.read_bytes()).hexdigest())
                if target.startswith("netbsd"):
                    continue
                if case.startswith("chain"):
                    expected = (source.parent / "native.expected").read_bytes()
                    assert expected == (source.parent / "chez.expected").read_bytes()
                    assert expected == (b"RCCCCZZ!" if case.startswith("chain/") else b"RRCCRZZ!")
                    vectors = [([], expected)]
                else:
                    vectors = [([], b"-"), (["seen"], b"Y"), (["other"], b"N"),
                               ([""], b"N"), (["seen", "two"], b"-")]
                for argv, expected in vectors:
                    result = subprocess.run([str(exe), *argv], capture_output=True, timeout=5)
                    assert (result.returncode, result.stdout, result.stderr) == (0, expected, b""), result
    print("PASS native Linux behavior, NetBSD generation and known getArgs rejection")
if args.mesa:
    for folder, frag in [("exp", "exp-primitive.frag"), ("rot", "apply-two-reflections8.frag")]:
        subprocess.run([sys.executable, "verify.py", frag], cwd=root/folder, timeout=60,
                       env=dict(os.environ, EGL_PLATFORM="surfaceless",LIBGL_ALWAYS_SOFTWARE="1"),check=True)
    print("PASS Mesa software shader checks")
