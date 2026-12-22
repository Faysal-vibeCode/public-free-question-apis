---
name: openquiz-generator
description: >-
  Use this skill when the user wants to generate quiz questions with answers
  across any subject, educational level (Nursery to PhD, O-Level, A-Level, MBA),
  all four difficulty levels (entry, intermediate, advanced, expert), or export
  ready-to-use PDF and CSV quiz files via OpenQuizForge.
---

# OpenQuizForge Question & Assessment Generator

Generate validated, curriculum-aligned questions (1701–2027) and export print-ready PDF and quiz-app-ready CSV files.

## Workflow

1. **Discover Taxonomy (Optional)**: Call `list_supported_taxonomy` (or run `openquiz taxonomy`) to confirm exact subject slugs, subtopics, educational levels, and difficulty tiers. Any arbitrary global subject works via custom topic fallback.
2. **Generate Questions**: Call `generate_quiz_questions` (or `openquiz generate`) specifying:
   - `subject` and optional `subtopic` / `custom_topic`
   - `education_level`: `nursery`, `kindergarten`, `grade_1`..`grade_10`, `o_level`, `a_level`, `intermediate`, `university`, `mba`, `masters`, `phd`
   - `difficulty`: `entry`, `intermediate`, `advanced`, `expert`, or `all_four`
   - `year_start` (default `1701`) and `year_end` (up to `2027`)
   - `region` and `language`
3. **Export Ready-to-Use Files**:
   - **PDF**: Call `export_quiz_pdf` with `mode="combined_booklet"` (both student quiz and answer key), `"student_quiz"`, or `"answer_key"`.
   - **CSV**: Call `export_quiz_csv` with `include_bom=True` for direct Excel and quiz-app import.
   - **CLI Equivalent**:
     `openquiz generate --subject "Mathematics" --subtopic "Calculus" --education-level a_level --difficulty all_four --count 8 --pdf quiz.pdf --csv quiz.csv`
4. **Verify Outputs**: Confirm returned `question_count`, `difficulty_summary`, and non-empty `.pdf` / `.csv` paths on disk before responding.
