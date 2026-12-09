import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from grounded import Result, check


class GroundedTests(unittest.TestCase):
    def test_original_examples(self):
        cases_path = Path(__file__).with_name("examples.json")
        cases = json.loads(cases_path.read_text(encoding="utf-8"))
        expected = {
            "supported": ["supported", "supported"],
            "unsupported": ["unsupported", "unsupported"],
            "mixed": ["supported", "supported", "unsupported"],
        }
        self.assertEqual(cases.keys(), expected.keys())
        for name, verdicts in expected.items():
            with self.subTest(case=name):
                reference = cases[name]["reference"]
                results = check(reference, cases[name]["answer"])
                self.assertEqual([result.verdict for result in results], verdicts)
                for result in results:
                    if result.verdict == "supported":
                        self.assertTrue(result.evidence)
                        self.assertIn(result.evidence, reference)
                    else:
                        self.assertIsNone(result.evidence)

    def test_mixed_claims_preserve_qualifications(self):
        policy = "Bookings require a library card."
        mixed = "Bookings require a library card, and each booking includes free printing."
        self.assertEqual(check(policy, mixed), [
            Result("Bookings require a library card", "supported", policy),
            Result("each booking includes free printing.", "unsupported", None),
        ])
        conditional = "If you book online, fees are waived, and bookings require a library card."
        self.assertEqual(check(policy, conditional), [Result(conditional, "unsupported", None)])
        self.assertEqual(check(mixed, mixed), [Result(mixed, "supported", mixed)])

    def test_cli_checks_amount_negation_and_conditions(self):
        reference = (
            "- The service fee\n  is $2.50.\n"
            "- Gift cards cannot be redeemed for cash.\n"
            "- Guests get a refund if the train is canceled."
        )
        answer = (
            "1. The service fee is $2.50.\n"
            "2. The service fee is $250.\n"
            "3. Gift cards can be redeemed for cash.\n"
            "4. Guests get a refund."
            " Are refunds automatic?"
        )
        with tempfile.TemporaryDirectory() as directory:
            policy_path = Path(directory, "policy.txt")
            answer_path = Path(directory, "answer.txt")
            policy_path.write_text(reference, encoding="utf-8")
            answer_path.write_text(answer, encoding="utf-8")
            run = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("grounded.py")),
                    str(policy_path),
                    str(answer_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

        self.assertEqual(
            [Result(**item) for item in json.loads(run.stdout)],
            [
                Result("The service fee is $2.50.", "supported", "The service fee\n  is $2.50."),
                Result("The service fee is $250.", "unsupported", None),
                Result("Gift cards can be redeemed for cash.", "unsupported", None),
                Result("Guests get a refund.", "unsupported", None),
            ],
        )


if __name__ == "__main__":
    unittest.main()
