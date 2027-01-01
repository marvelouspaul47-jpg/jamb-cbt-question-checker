#!/usr/bin/env python3
"""Validate multiple-choice question banks for CBT platforms.

The checker is deliberately dependency-free so teachers, tutors, and small
learning platforms can run it anywhere Python 3.9+ is available.

Supported inputs
----------------
JSON: a list of questions, or an object with a ``questions`` list.
CSV:  columns such as question, option_a, option_b, option_c, option_d,
      answer, explanation, subject, and topic.

Each question needs a question, four options (A-D), and one correct answer.
The answer may be a letter (``A``), a label (``Option A``), or the exact
text of the correct option.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

LETTERS = ("A", "B", "C", "D")


@dataclass(frozen=True)
class Issue:
    severity: str  # "error" or "warning"
    question: int | None  # 1-based question number, or None for bank-level
    code: str
    message: str


def normalize_text(value: Any) -> str:
    """Normalize text for duplicate and answer-text comparisons."""
    text = "" if value is None else str(value)
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .")


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def get_options(row: dict[str, Any]) -> dict[str, str]:
    """Read options from the common JSON/CSV shapes used by question banks."""
    options: dict[str, str] = {}
    raw_options = row.get("options")

    if isinstance(raw_options, dict):
        for letter in LETTERS:
            options[letter] = clean(
                raw_options.get(letter, raw_options.get(letter.lower(), ""))
            )
    elif isinstance(raw_options, (list, tuple)):
        for letter, value in zip(LETTERS, raw_options):
            options[letter] = clean(value)
        for letter in LETTERS:
            options.setdefault(letter, "")
    else:
        for letter in LETTERS:
            lower = letter.lower()
            options[letter] = clean(
                row.get(f"option_{lower}")
                or row.get(f"option{letter}")
                or row.get(lower)
                or row.get(letter)
                or ""
            )
    return options


def resolve_answer(row: dict[str, Any], options: dict[str, str]) -> str | None:
    """Return the answer letter A-D, or None when it cannot be resolved."""
    raw = clean(
        row.get("answer")
        or row.get("correct_answer")
        or row.get("correct")
        or row.get("answer_key")
        or ""
    )
    if not raw:
        return None

    upper = raw.upper().strip()
    if upper in LETTERS:
        return upper

    match = re.fullmatch(r"(?:OPTION\s*)?\(?([A-D])\)?[.):]?", upper)
    if match:
        return match.group(1)

    normalized = normalize_text(raw)
    matches = [
        letter
        for letter, option in options.items()
        if option and normalize_text(option) == normalized
    ]
    return matches[0] if len(matches) == 1 else None


def validate_questions(
    rows: Iterable[dict[str, Any]], require_explanation: bool = False
) -> tuple[list[Issue], Counter[str], int]:
    issues: list[Issue] = []
    answer_counts: Counter[str] = Counter()
    seen_questions: dict[str, int] = {}
    longest_correct = 0
    resolved_total = 0
    total = 0

    for index, row in enumerate(rows, start=1):
        total += 1
        if not isinstance(row, dict):
            issues.append(
                Issue("error", index, "invalid-row", "Question row is not an object.")
            )
            continue

        question = clean(row.get("question") or row.get("prompt") or row.get("stem"))
        options = get_options(row)
        explanation = clean(row.get("explanation") or row.get("solution") or "")

        if not question:
            issues.append(Issue("error", index, "missing-question", "Question text is empty."))
        else:
            key = normalize_text(question)
            if key in seen_questions:
                issues.append(
                    Issue(
                        "error",
                        index,
                        "duplicate-question",
                        f"Duplicate of question {seen_questions[key]}.",
                    )
                )
            else:
                seen_questions[key] = index

            if re.search(r"\b(NOT|EXCEPT|LEAST)\b", question):
                issues.append(
                    Issue(
                        "warning",
                        index,
                        "negative-wording",
                        "Negative wording found; make NOT/EXCEPT/LEAST visually clear to students.",
                    )
                )

        missing = [letter for letter in LETTERS if not options.get(letter)]
        if missing:
            issues.append(
                Issue(
                    "error",
                    index,
                    "missing-option",
                    f"Missing option(s): {', '.join(missing)}.",
                )
            )

        normalized_options = {
            letter: normalize_text(options.get(letter, ""))
            for letter in LETTERS
            if options.get(letter)
        }
        duplicates = [
            text for text, count in Counter(normalized_options.values()).items() if count > 1
        ]
        if duplicates:
            issues.append(
                Issue(
                    "error",
                    index,
                    "duplicate-option",
                    "Two or more options have the same text.",
                )
            )

        for letter, option in options.items():
            if normalize_text(option) in {"all of the above", "none of the above"}:
                issues.append(
                    Issue(
                        "warning",
                        index,
                        "all-none-above",
                        f"Option {letter} uses '{option}', which can make a question gameable.",
                    )
                )

        answer = resolve_answer(row, options)
        if answer is None:
            issues.append(
                Issue(
                    "error",
                    index,
                    "invalid-answer",
                    "Correct answer is missing or does not match exactly one option A-D.",
                )
            )
        else:
            answer_counts[answer] += 1
            resolved_total += 1
            lengths = {letter: len(options[letter]) for letter in LETTERS if options[letter]}
            if lengths and lengths.get(answer, 0) == max(lengths.values()):
                if list(lengths.values()).count(max(lengths.values())) == 1:
                    longest_correct += 1

        if not explanation:
            issues.append(
                Issue(
                    "error" if require_explanation else "warning",
                    index,
                    "missing-explanation",
                    "No explanation supplied for students after marking.",
                )
            )

    if total == 0:
        issues.append(Issue("error", None, "empty-bank", "No questions were found."))

    if resolved_total >= 8:
        expected = resolved_total / 4
        unbalanced = [
            letter
            for letter in LETTERS
            if answer_counts[letter] < expected * 0.5
            or answer_counts[letter] > expected * 1.5
        ]
        if unbalanced:
            counts = ", ".join(f"{letter}={answer_counts[letter]}" for letter in LETTERS)
            issues.append(
                Issue(
                    "warning",
                    None,
                    "answer-balance",
                    f"Correct answers look unbalanced ({counts}). Students may guess the pattern.",
                )
            )

        if longest_correct / resolved_total > 0.60:
            issues.append(
                Issue(
                    "warning",
                    None,
                    "longest-option-bias",
                    "The correct option is uniquely the longest in over 60% of questions.",
                )
            )

    return issues, answer_counts, total


def load_questions(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            data = data.get("questions")
        if not isinstance(data, list):
            raise ValueError("JSON must be a list or an object with a 'questions' list.")
        return data

    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError("CSV file has no header row.")
            return [
                {str(key).strip().lower(): value for key, value in row.items() if key}
                for row in reader
            ]

    raise ValueError("Unsupported file type. Use a .json or .csv question bank.")


def print_text_report(
    issues: list[Issue], answer_counts: Counter[str], total: int
) -> None:
    errors = [issue for issue in issues if issue.severity == "error"]
    warnings = [issue for issue in issues if issue.severity == "warning"]

    print("CBT Question Checker")
    print(f"Questions checked: {total}")
    print(
        "Correct-answer balance: "
        + ", ".join(f"{letter}={answer_counts[letter]}" for letter in LETTERS)
    )
    print(f"Errors: {len(errors)} | Warnings: {len(warnings)}")

    for issue in issues:
        where = f"Q{issue.question}" if issue.question else "BANK"
        print(f"[{issue.severity.upper()}] {where} ({issue.code}): {issue.message}")

    if not errors:
        print("Result: PASS - no blocking errors found.")
    else:
        print("Result: FAIL - fix the errors before publishing this question bank.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a JSON or CSV multiple-choice question bank."
    )
    parser.add_argument("file", type=Path, help="Question bank file (.json or .csv)")
    parser.add_argument("--json", action="store_true", help="Print a JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures too",
    )
    parser.add_argument(
        "--require-explanation",
        action="store_true",
        help="Treat a missing explanation as an error",
    )
    args = parser.parse_args(argv)

    try:
        rows = load_questions(args.file)
    except (OSError, ValueError, json.JSONDecodeError, csv.Error) as exc:
        print(f"Could not read question bank: {exc}", file=sys.stderr)
        return 2

    issues, answer_counts, total = validate_questions(
        rows, require_explanation=args.require_explanation
    )
    errors = sum(issue.severity == "error" for issue in issues)
    warnings = sum(issue.severity == "warning" for issue in issues)

    if args.json:
        print(
            json.dumps(
                {
                    "questions_checked": total,
                    "answer_balance": {
                        letter: answer_counts[letter] for letter in LETTERS
                    },
                    "errors": errors,
                    "warnings": warnings,
                    "issues": [asdict(issue) for issue in issues],
                    "passed": errors == 0 and not (args.strict and warnings),
                },
                indent=2,
            )
        )
    else:
        print_text_report(issues, answer_counts, total)

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
