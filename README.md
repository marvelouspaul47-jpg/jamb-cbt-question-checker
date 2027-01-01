# JAMB CBT Question Checker

A free, dependency-free command-line tool that helps teachers, tutors, and
small learning platforms check multiple-choice question banks before students
see them.

It was created from real question-bank quality work: one wrong answer key,
duplicated options, missing explanations, or an unbalanced A/B/C/D pattern can
make a whole CBT practice set unfair or easy to game.

> This is an independent open-source tool. It is not affiliated with or
> endorsed by JAMB.

## What it checks

- Empty question text
- Missing options A, B, C, or D
- Duplicate options inside one question
- Duplicate questions in the bank
- Missing or invalid correct answers
- Answers written as a letter, `Option A`, or the exact correct-option text
- Missing student explanations
- Negative wording such as NOT, EXCEPT, or LEAST
- “All of the above” / “None of the above” options
- Correct-answer balance across A, B, C, and D
- Longest-option bias, where the correct answer is usually the longest choice

## Quick start

You need Python 3.9 or newer. There is nothing to install.

```bash
python3 cbt_question_checker.py examples/questions.json
```

Example result:

```text
CBT Question Checker
Questions checked: 8
Correct-answer balance: A=2, B=2, C=2, D=2
Errors: 0 | Warnings: 0
Result: PASS - no blocking errors found.
```

Try the intentionally bad example:

```bash
python3 cbt_question_checker.py examples/bad-questions.json
```

## Input formats

### JSON

```json
{
  "questions": [
    {
      "subject": "Biology",
      "topic": "Transport",
      "question": "Which organ pumps blood around the human body?",
      "options": {
        "A": "Heart",
        "B": "Liver",
        "C": "Lung",
        "D": "Kidney"
      },
      "answer": "A",
      "explanation": "The heart pumps blood through the circulatory system."
    }
  ]
}
```

A plain JSON list of question objects also works. Options may also be a list
of four strings.

### CSV

Use these column names:

```csv
subject,topic,question,option_a,option_b,option_c,option_d,answer,explanation
Biology,Transport,Which organ pumps blood around the human body?,Heart,Liver,Lung,Kidney,A,The heart pumps blood through the circulatory system.
```

## Options

```bash
# Machine-readable report for another script or CI job
python3 cbt_question_checker.py questions.json --json

# Fail when warnings exist, not only errors
python3 cbt_question_checker.py questions.json --strict

# Require an explanation for every question
python3 cbt_question_checker.py questions.json --require-explanation
```

Exit codes:

- `0` — passed
- `1` — validation failed
- `2` — the file could not be read or parsed

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- Excel `.xlsx` input
- Near-duplicate question detection
- Subject and topic coverage reports
- A simple browser version for teachers who do not use a terminal
- Export of a clean, corrected question bank

## Contributing

Issues and pull requests are welcome, especially from teachers and tutors with
real question-bank formats that should be supported. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## Maintainer

Created and maintained by **Maurice Effiong**, founder of Biology Mastery.

## Licence

MIT — see [LICENSE](LICENSE). You may use, copy, modify, and share this tool,
including for commercial learning platforms, with the copyright notice kept.
