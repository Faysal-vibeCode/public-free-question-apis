# OpenQuizForge Plugin Rules

When generating quizzes, exams, or study worksheets with OpenQuizForge:

1. Use the `openquizforge-mcp` server tools (`list_supported_taxonomy`, `generate_quiz_questions`, `export_quiz_pdf`, `export_quiz_csv`, `search_question_bank`) or the `openquiz` CLI rather than hand-formatting raw CSV/PDF files.
2. Always match the user's requested educational level (`nursery` through `phd`, `o_level`, `a_level`, `intermediate`, `mba`) and difficulty (`entry`, `intermediate`, `advanced`, `expert`, or `all_four`).
3. Enforce truthful temporal tagging across `1701-2027`: label 2027 events explicitly as `scheduled_2027` or `analytical_projection_2027`.
4. Confirm exported PDF (`student_quiz`, `answer_key`, or `combined_booklet`) and CSV file paths exist and report question counts and difficulty distribution.
