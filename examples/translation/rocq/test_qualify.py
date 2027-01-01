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
Transport and validate Rocq universe sort Type([(lvar0)]) in the Idriç checker
Transport and validate Rocq universe sort Type([(lvar0)]) in the Idriç checker
Rocq named declaration: ProofTerms.polymorphic_identity
Rocq universe instance: @{[QuoteIdric.92]}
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
                     self.transcript.replace(b"Type([(lvar0)])", b"")):
            with self.subTest(data=data), self.assertRaises(ValueError):
                extract(data)

    def test_universe_must_come_from_current_driver(self):
        qualify.extract(self.transcript, self.declaration, "QuoteIdric")
        wrong = self.transcript.replace(b"QuoteIdric.92", b"QuoteSelector1.92")
        with self.assertRaisesRegex(ValueError, "another driver"):
            qualify.extract(wrong, self.declaration, "QuoteIdric")

    def test_swapped_selector_needs_a_specific_reduction_failure(self):
        for index in (1, 2):
            source = (f"pick = (\\bound_0 ⇒ (\\bound_1 ⇒ (\\bound_2 ⇒ bound_{index})))\n").encode()
            checks, swapped, diagnostic = qualify.selector_reduction("pick", index, source)
            self.assertEqual(qualify.selector_reduction("pick", 3-index, swapped)[1], source)
            self.assertIn(b"Bool True False = " + (b"True" if index == 1 else b"False"), checks)
            self.assertIn(b"Bool False True = " + (b"False" if index == 1 else b"True"), checks)
            directory = self.root / str(index)
            with patch.object(qualify, "run") as run:
                qualify.target(directory, source, reduction=(checks, swapped, diagnostic))
            self.assertEqual([c.kwargs.get("rejection") for c in run.call_args_list],
                             [None, b"missing_translation_witness", None, None, b"selector_forward"])
            for test, expected in (("swapped", swapped), ("reduced", source + checks),
                                   ("swapped_reduced", swapped + checks)):
                self.assertEqual((directory / test / "RocqBridge.idric").read_bytes(), expected)
            with self.assertRaisesRegex(ValueError, "missing selector"):
                qualify.selector_reduction("pick", index, swapped)

    def test_capture_changes_only_the_dependent_result(self):
        source = qualify.SHADOW_SOURCE
        proofs, captured, diagnostic = qualify.shadow_reduction(source)
        self.assertEqual(source.splitlines()[-1], captured.splitlines()[-1])
        self.assertIn(b"(bound_1 = bound_1)", captured)
        self.assertIn(b"the (False = False) (RocqBridge.shadowed_reflexivity Bool True False)", proofs)
        self.assertIn(b"the (True = True) (RocqBridge.shadowed_reflexivity Bool False True)", proofs)
        self.assertEqual(diagnostic, b"inner_false")
        with self.assertRaisesRegex(ValueError, "inner equality"):
            qualify.shadow_reduction(captured)

    def test_require_both_closed_roots_and_an_exposed_indirect_axiom(self):
        probes = [("QuoteIdric", "polymorphic_identity"), ("QuoteShadow", "shadowed_reflexivity")]
        closed = b"Closed under the global context\n"
        control = b"Axioms:\nmissing_body : forall A : Type, A -> A\n"
        with patch.object(qualify, "compile_rocq", return_value=2 * closed + control):
            self.assertEqual(qualify.check_assumptions(self.root, probes)["closed"],
                             ["polymorphic_identity", "shadowed_reflexivity"])
        self.assertIn("Print Assumptions ProofTerms.shadowed_reflexivity.",
                      (self.root / "Assumptions.v").read_text())
        for invalid in (closed + control, 3 * closed, 2 * closed + control.replace(b"missing_body", b"other")):
            with patch.object(qualify, "compile_rocq", return_value=invalid), \
                    self.assertRaisesRegex(ValueError, "source assumptions"):
                qualify.check_assumptions(self.root, probes)

    def test_equality_needs_both_interpretations_and_instances(self):
        declaration = "reflexive_for_every_type"
        correspondence = ("Rocq Corelib.Init.Logic.eq / eq_refl to Idriç (=) / Refl: "
                          "prove the constructor, elimination and reduction correspondence\n").encode()
        lines = self.transcript.replace(b"polymorphic_identity", declaration.encode()).splitlines(True)
        start = lines.index(b"IDRIC_UNRESOLVED_OBLIGATIONS_BEGIN\n") + 1
        for offset, name in ((2, b"eq_refl"), (1, b"equality")):
            lines[start + offset:start + offset] = [
                correspondence, b"Rocq " + name + b" instance: @{[(lvar0)]}\n"]
        transcript = b"".join(lines)
        qualify.extract(transcript, declaration)
        for mutation in (transcript.replace(correspondence, b"", 1),
                         transcript.replace(b"@{[(lvar0)]}", b"discharged"),
                         transcript.replace(b"eq_refl instance", b"equality instance")):
            with self.assertRaises(ValueError):
                qualify.extract(mutation, declaration)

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
