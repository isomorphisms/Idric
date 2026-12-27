"""Adversarial harness checks. No successful translation is inferred here."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import qualify


class Controls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = (qualify.HERE / "expected/RocqBridge.idric").read_bytes()
        self.declaration = "polymorphic_identity"
        self.transcript = (b"IDRIC_SOURCE_BEGIN\n" + self.source + """IDRIC_SOURCE_END
IDRIC_UNRESOLVED_OBLIGATIONS_BEGIN
Transport and validate Rocq universe sort Type(u) in the Idriç checker
Transport and validate Rocq universe sort Type(u) in the Idriç checker
Rocq named declaration: ProofTerms.polymorphic_identity
Rocq universe instance: @{u}
Rocq global and local universe constraints, opacity, and dependency closure require independent validation
Generated Idriç source must pass its own checker; translation does not certify logical preservation
IDRIC_UNRESOLVED_OBLIGATIONS_END
""".encode())

    def test_frame_and_obligations(self):
        extract = lambda data: qualify.extract(data, self.declaration)
        self.assertEqual(extract(self.transcript)[0], self.source)
        for data in (b"", self.transcript * 2, b"noise\n" + self.transcript,
                     self.transcript + b"noise", self.transcript.replace(b"_END", b""),
                     self.transcript.replace(b"require independent validation", b"proved"),
                     self.transcript.replace(b"UNRESOLVED", b"DISCHARGED"),
                     self.transcript.replace(b"polymorphic_identity", b"wrong_root"),
                     self.transcript.replace(b"Type(u)", b"")):
            with self.subTest(data=data), self.assertRaises(ValueError):
                extract(data)

    def test_canned_identity_cannot_pass_for_changed_input(self):
        with patch.object(qualify, "compile_rocq", return_value=self.transcript), \
                patch.object(qualify, "target") as target:
            with self.assertRaises(ValueError):
                qualify.candidate(self.root, "selector", "select_new", self.source)
            with self.assertRaises(ValueError):
                qualify.candidate(self.root, "wrong", self.declaration, b"different")
            target.assert_not_called()

    def test_success_text_with_failure_status(self):
        with self.assertRaises(RuntimeError):
            qualify.run(self.root, "liar", [sys.executable, "-c",
                        f"import sys; sys.stdout.buffer.write({self.transcript!r}); sys.exit(1)"])

    def test_inert_checkers(self):
        for name in ("true", "false"):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                qualify.target(self.root / name, self.source, "/usr/bin/" + name)

    def test_never_reuse_prior_output(self):
        with self.assertRaises(FileExistsError):
            qualify.qualify(self.root)
