# Contributing

Thank you for helping improve JAMB CBT Question Checker.

## Good first contributions

- A question-bank format from a real school, tutor, or CBT platform that the
  checker should understand
- A new validation rule with a small example showing why it matters
- Clearer error messages for non-technical teachers
- Documentation fixes and examples

## Before opening a pull request

1. Keep the tool dependency-free unless there is a strong reason to change
   that.
2. Add or update a test in `tests/test_checker.py`.
3. Run:

   ```bash
   python3 -m unittest discover -s tests -v
   python3 cbt_question_checker.py examples/questions.json
   ```

4. Do not add copied examination questions. Examples must be original or
   clearly licensed for open-source use.

## Reporting a problem

Please include:

- The command you ran
- A small sample file that shows the problem, with private student or school
  data removed
- What you expected
- What happened instead
