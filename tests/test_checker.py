import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cbt_question_checker import load_questions, resolve_answer, validate_questions


def good_question(answer="A", question="Which organ pumps blood around the body?"):
    return {
        "question": question,
        "options": {
            "A": "Heart",
            "B": "Liver",
            "C": "Lung",
            "D": "Kidney",
        },
        "answer": answer,
        "explanation": "The heart pumps blood around the body.",
    }


class CheckerTests(unittest.TestCase):
    def test_valid_question_passes(self):
        issues, counts, total = validate_questions([good_question()])
        self.assertEqual(total, 1)
        self.assertEqual(counts["A"], 1)
        self.assertEqual([i for i in issues if i.severity == "error"], [])

    def test_duplicate_option_is_an_error(self):
        row = good_question()
        row["options"]["B"] = "Heart"
        issues, _, _ = validate_questions([row])
        self.assertIn("duplicate-option", {issue.code for issue in issues})

    def test_invalid_answer_is_an_error(self):
        issues, _, _ = validate_questions([good_question(answer="E")])
        self.assertIn("invalid-answer", {issue.code for issue in issues})

    def test_answer_can_be_option_text(self):
        row = good_question(answer="Liver")
        self.assertEqual(resolve_answer(row, row["options"]), "B")

    def test_missing_explanation_can_be_required(self):
        row = good_question()
        row["explanation"] = ""
        issues, _, _ = validate_questions([row], require_explanation=True)
        self.assertTrue(
            any(
                issue.code == "missing-explanation" and issue.severity == "error"
                for issue in issues
            )
        )

    def test_duplicate_question_is_an_error(self):
        issues, _, _ = validate_questions([good_question(), good_question()])
        self.assertIn("duplicate-question", {issue.code for issue in issues})

    def test_answer_balance_warning(self):
        rows = [
            good_question(question=f"Sample question number {number}?")
            for number in range(8)
        ]
        issues, _, _ = validate_questions(rows)
        self.assertIn("answer-balance", {issue.code for issue in issues})

    def test_load_json_and_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            json_path = folder / "questions.json"
            json_path.write_text(
                json.dumps({"questions": [good_question()]}), encoding="utf-8"
            )
            self.assertEqual(len(load_questions(json_path)), 1)

            csv_path = folder / "questions.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=[
                        "question",
                        "option_a",
                        "option_b",
                        "option_c",
                        "option_d",
                        "answer",
                        "explanation",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "question": "Which gas do plants absorb?",
                        "option_a": "Oxygen",
                        "option_b": "Carbon dioxide",
                        "option_c": "Nitrogen",
                        "option_d": "Hydrogen",
                        "answer": "B",
                        "explanation": "Plants absorb carbon dioxide for photosynthesis.",
                    }
                )
            rows = load_questions(csv_path)
            issues, counts, _ = validate_questions(rows)
            self.assertEqual(counts["B"], 1)
            self.assertEqual([i for i in issues if i.severity == "error"], [])


if __name__ == "__main__":
    unittest.main()
