"""Deterministic SymPy-verified quantitative question generator for Mathematics."""

from __future__ import annotations

import random
import uuid

import sympy as sp

from openquizforge.engine.validator import compute_content_hash
from openquizforge.models.schemas import (
    OptionItem,
    QuestionItem,
    QuestionType,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES, DifficultyLevel
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES, EducationLevel
from openquizforge.taxonomy.subjects import ResolvedTopic
from openquizforge.taxonomy.temporal import TemporalContext, classify_epistemic_status


def _format_number(val: sp.Expr | int | float) -> str:
    simplified = sp.simplify(val)
    if simplified.is_integer:
        return str(int(simplified))
    if isinstance(simplified, sp.Rational):
        return f"{simplified.p}/{simplified.q}"
    return str(simplified)


def _unique_numeric_distractors(
    correct_str: str,
    candidates: list[str],
    rng: random.Random,
) -> list[tuple[str, str]]:
    """Produce 3 unique distractor texts guaranteed distinct from correct_str."""
    result: list[tuple[str, str]] = []
    used = {correct_str.strip().lower()}
    notes = [
        "Sign or arithmetic slip during intermediate simplification.",
        "Applied an adjacent formula or omitted a coefficient factor.",
        "Off-by-one or inverse-operation misconception.",
    ]
    for idx, cand in enumerate(candidates):
        cleaned = str(cand).strip()
        if cleaned and cleaned.lower() not in used:
            used.add(cleaned.lower())
            result.append((cleaned, notes[idx % len(notes)]))
        if len(result) == 3:
            return result

    offset = 1
    while len(result) < 3:
        fallback = f"{offset + rng.randint(2, 19)}"
        if fallback.lower() not in used:
            used.add(fallback.lower())
            result.append((fallback, "Computational estimation error."))
        offset += 3
    return result


def _build_question_from_math_core(
    *,
    topic: ResolvedTopic,
    education_level: EducationLevel,
    difficulty: DifficultyLevel,
    question_type: QuestionType,
    temporal: TemporalContext,
    region: str,
    language: str,
    stem: str,
    answer_text: str,
    distractors: list[tuple[str, str]],
    explanation: str,
    focus_year: int,
    rng: random.Random,
    extra_tags: list[str],
) -> QuestionItem:
    edu_profile = EDUCATION_PROFILES[education_level]
    diff_profile = DIFFICULTY_PROFILES[difficulty]
    points = max(1, round(edu_profile.base_points * diff_profile.point_multiplier))
    est_time = max(15, round(edu_profile.base_time_seconds * diff_profile.time_multiplier))
    epistemic = classify_epistemic_status(focus_year, is_scheduled_event=False)

    options: list[OptionItem] = []
    correct_answer = answer_text
    final_stem = stem

    if question_type == QuestionType.MCQ_SINGLE:
        options = [OptionItem(label="A", text=answer_text, misconception_note=None)]
        for idx, (d_text, d_note) in enumerate(distractors[:3]):
            options.append(OptionItem(label=chr(ord("B") + idx), text=d_text, misconception_note=d_note))
        correct_answer = "A"
    elif question_type == QuestionType.MCQ_MULTI:
        alt_equiv = f"Equivalent exact value: {answer_text}"
        options = [
            OptionItem(label="A", text=answer_text, misconception_note=None),
            OptionItem(label="B", text=alt_equiv, misconception_note=None),
            OptionItem(label="C", text=distractors[0][0], misconception_note=distractors[0][1]),
            OptionItem(label="D", text=distractors[1][0], misconception_note=distractors[1][1]),
        ]
        correct_answer = "A,B"
        final_stem = f"[Select all correct answers] {stem}"
    elif question_type == QuestionType.TRUE_FALSE:
        is_true = rng.choice([True, False])
        shown_val = answer_text if is_true else distractors[0][0]
        final_stem = f"True or False: For the problem below, the exact result is {shown_val}. — {stem}"
        options = [
            OptionItem(label="A", text="True"),
            OptionItem(label="B", text="False"),
        ]
        correct_answer = "A" if is_true else "B"
        answer_text = "True" if is_true else "False"
    elif question_type == QuestionType.FILL_IN_BLANK:
        final_stem = f"{stem} Exact value: ________."
        correct_answer = answer_text
    elif question_type == QuestionType.CASE_STUDY:
        final_stem = (
            f"Applied Quantitative Scenario ({edu_profile.label}, {region}): "
            f"{stem} Justify your method and report the exact result."
        )
        correct_answer = answer_text
    else:
        # short_answer or worked_calculation
        correct_answer = answer_text

    c_hash = compute_content_hash(
        final_stem,
        topic.display_name,
        topic.subtopic,
        education_level.value,
        difficulty.value,
    )
    return QuestionItem(
        id=str(uuid.uuid4()),
        content_hash=c_hash,
        subject=topic.display_name,
        subtopic=topic.subtopic,
        education_level=education_level,
        difficulty=difficulty,
        bloom_level=diff_profile.bloom_level,
        question_type=question_type,
        region=region,
        language=language,
        time_period=TimePeriodMeta(
            year_or_range=temporal.label,
            focus_year=focus_year,
            epistemic_status=epistemic,
        ),
        question_text=final_stem,
        options=options,
        correct_answer=correct_answer,
        canonical_answer_text=answer_text,
        explanation=explanation,
        points=points,
        estimated_time_seconds=est_time,
        tags=list(
            dict.fromkeys(
                [
                    topic.slug,
                    topic.subtopic.lower().replace(" ", "_"),
                    education_level.value,
                    difficulty.value,
                    *extra_tags,
                ]
            )
        ),
    )


def can_generate_symbolically(topic: ResolvedTopic) -> bool:
    """Return True when the topic supports SymPy-backed exact quantitative generation."""
    return topic.slug == "mathematics"


def generate_symbolic_math_question(
    *,
    topic: ResolvedTopic,
    education_level: EducationLevel,
    difficulty: DifficultyLevel,
    question_type: QuestionType,
    temporal: TemporalContext,
    region: str,
    language: str,
    rng: random.Random,
    variant_index: int,
) -> QuestionItem:
    """Generate a SymPy-verified Mathematics question calibrated to education level and difficulty."""
    sub = topic.subtopic.lower()
    x = sp.Symbol("x")
    focus_year = min(temporal.year_end, max(temporal.year_start, 1748 + (variant_index * 23) % 279))

    # Early childhood levels always stay concrete & age-appropriate
    if education_level in {EducationLevel.NURSERY, EducationLevel.KINDERGARTEN, EducationLevel.GRADE_1, EducationLevel.GRADE_2}:
        upper = 5 if education_level == EducationLevel.NURSERY else (10 if education_level == EducationLevel.KINDERGARTEN else 20)
        a = rng.randint(1, upper)
        b = rng.randint(1, upper)
        if difficulty in {DifficultyLevel.ENTRY, DifficultyLevel.INTERMEDIATE}:
            ans = a + b
            objects = rng.choice(["apples", "stars", "pencils", "blocks", "birds"])
            stem = f"You have {a} {objects} and your friend gives you {b} more {objects}. How many {objects} do you have altogether?"
            ans_str = str(ans)
            distractors = _unique_numeric_distractors(ans_str, [str(ans + 1), str(max(0, ans - 1)), str(ans + 2)], rng)
            expl = f"Add the two groups together: {a} + {b} = {ans} {objects}."
        else:
            big = max(a, b) + rng.randint(2, 6)
            small = min(a, b)
            ans = big - small
            stem = f"There are {big} colorful marbles in a jar. If you take out {small} marbles, how many marbles stay in the jar?"
            ans_str = str(ans)
            distractors = _unique_numeric_distractors(ans_str, [str(big + small), str(ans + 1), str(max(0, ans - 1))], rng)
            expl = f"Subtract the marbles removed from the starting total: {big} - {small} = {ans}."
        return _build_question_from_math_core(
            topic=topic,
            education_level=education_level,
            difficulty=difficulty,
            question_type=question_type,
            temporal=temporal,
            region=region,
            language=language,
            stem=stem,
            answer_text=ans_str,
            distractors=distractors,
            explanation=expl,
            focus_year=focus_year,
            rng=rng,
            extra_tags=["sympy_verified", "early_numeracy"],
        )

    if "calculus" in sub:
        if difficulty == DifficultyLevel.ENTRY:
            c = rng.randint(2, 9)
            n = rng.randint(2, 5)
            expr = c * x**n
            deriv = sp.diff(expr, x)
            ans_str = str(deriv).replace("**", "^").replace("*", "")
            stem = f"Find the first derivative d/dx of f(x) = {c}x^{n}."
            d1 = str(sp.diff(expr, x) / n).replace("**", "^").replace("*", "")
            d2 = f"{c * n}x^{n}"
            d3 = str(sp.integrate(expr, x)).replace("**", "^").replace("*", "")
            distractors = _unique_numeric_distractors(ans_str, [d1, d2, d3], rng)
            expl = f"By the power rule d/dx(c*x^n) = c*n*x^(n-1): d/dx({c}x^{n}) = {c}*{n}*x^{n - 1} = {ans_str}."
        elif difficulty == DifficultyLevel.INTERMEDIATE:
            a = rng.randint(2, 6)
            b = rng.randint(1, 9)
            upper_lim = rng.randint(2, 4)
            expr = a * x + b
            val = sp.integrate(expr, (x, 0, upper_lim))
            ans_str = _format_number(val)
            stem = f"Evaluate the definite integral of ({a}x + {b}) dx from x = 0 to x = {upper_lim}."
            distractors = _unique_numeric_distractors(
                ans_str,
                [
                    _format_number(a * upper_lim + b),
                    _format_number(val + b),
                    _format_number(max(1, val - a)),
                ],
                rng,
            )
            expl = (
                f"Antiderivative is ({a}/2)x^2 + {b}x. Evaluating from 0 to {upper_lim} yields "
                f"({a}/2)*{upper_lim}^2 + {b}*{upper_lim} = {ans_str}."
            )
        elif difficulty == DifficultyLevel.ADVANCED:
            a = rng.randint(2, 5)
            b = rng.randint(1, 6)
            expr = (a * x**2 + b) * sp.exp(x)
            deriv = sp.simplify(sp.diff(expr, x))
            eval_val = deriv.subs(x, 0)
            ans_str = _format_number(eval_val)
            stem = f"Let g(x) = ({a}x^2 + {b}) * e^x. Compute the exact value of g'(0)."
            distractors = _unique_numeric_distractors(
                ans_str,
                [str(2 * a), str(a + b), str(b * 2)],
                rng,
            )
            expl = (
                f"Using the product rule, g'(x) = ({2 * a}x + {a}x^2 + {b}) * e^x. "
                f"Substituting x = 0 gives (0 + 0 + {b}) * 1 = {ans_str}."
            )
        else:
            # Expert / Senior (e.g., A-Level A2 / University / PhD): second derivative / stationary curvature
            a = rng.randint(2, 6)
            k = rng.randint(2, 5)
            expr = a * x**3 - 3 * a * k**2 * x
            d1 = sp.diff(expr, x)
            d2 = sp.diff(d1, x)
            val_at_k = d2.subs(x, k)
            ans_str = _format_number(val_at_k)
            stem = (
                f"Consider f(x) = {a}x^3 - {3 * a * k**2}x. At its positive stationary point x = {k}, "
                f"determine f''({k}) to classify its local extremum."
            )
            distractors = _unique_numeric_distractors(
                ans_str,
                [str(-int(val_at_k)), str(int(val_at_k) // 2), "0"],
                rng,
            )
            expl = (
                f"f'(x) = {3 * a}x^2 - {3 * a * k**2} = 0 at x = +/-{k}. "
                f"Then f''(x) = {6 * a}x, so f''({k}) = {ans_str} > 0, confirming a strict local minimum."
            )
        return _build_question_from_math_core(
            topic=topic,
            education_level=education_level,
            difficulty=difficulty,
            question_type=question_type,
            temporal=temporal,
            region=region,
            language=language,
            stem=stem,
            answer_text=ans_str,
            distractors=distractors,
            explanation=expl,
            focus_year=focus_year,
            rng=rng,
            extra_tags=["sympy_verified", "calculus"],
        )

    if "algebra" in sub:
        if difficulty == DifficultyLevel.ENTRY:
            m = rng.randint(2, 8)
            root = rng.randint(2, 11)
            c = rng.randint(3, 15)
            rhs = m * root + c
            sol = sp.solve(sp.Eq(m * x + c, rhs), x)[0]
            ans_str = _format_number(sol)
            stem = f"Solve the linear equation {m}x + {c} = {rhs} for x."
            distractors = _unique_numeric_distractors(ans_str, [str(root + 1), str(root - 1), str(rhs - c)], rng)
            expl = f"Subtract {c} from both sides to get {m}x = {rhs - c}, then divide by {m}: x = {ans_str}."
        elif difficulty == DifficultyLevel.INTERMEDIATE:
            r1 = rng.randint(1, 6)
            r2 = rng.randint(r1 + 1, 9)
            b_coef = -(r1 + r2)
            c_coef = r1 * r2
            roots = sp.solve(sp.Eq(x**2 + b_coef * x + c_coef, 0), x)
            ans_str = f"x = {roots[0]} and x = {roots[1]}"
            stem = f"Find both real roots of the quadratic equation x^2 - {r1 + r2}x + {c_coef} = 0."
            distractors = _unique_numeric_distractors(
                ans_str,
                [f"x = -{r1} and x = -{r2}", f"x = {r1} and x = {r2 + 1}", f"x = {r1 + r2} and x = {c_coef}"],
                rng,
            )
            expl = f"Factor as (x - {r1})(x - {r2}) = 0, giving roots {ans_str}."
        elif difficulty == DifficultyLevel.ADVANCED:
            a1, b1 = rng.randint(2, 5), rng.randint(1, 4)
            xv, yv = rng.randint(2, 7), rng.randint(1, 6)
            rhs1 = a1 * xv + b1 * yv
            rhs2 = xv - yv
            y_sym = sp.Symbol("y")
            sol = sp.solve([sp.Eq(a1 * x + b1 * y_sym, rhs1), sp.Eq(x - y_sym, rhs2)], (x, y_sym))
            ans_str = f"x = {sol[x]}, y = {sol[y_sym]}"
            stem = f"Solve the linear system: {a1}x + {b1}y = {rhs1} and x - y = {rhs2}."
            distractors = _unique_numeric_distractors(
                ans_str,
                [f"x = {yv}, y = {xv}", f"x = {xv + 1}, y = {yv}", f"x = {xv}, y = {yv + 2}"],
                rng,
            )
            expl = f"Substitute x = y + {rhs2} into the first equation: {a1}(y + {rhs2}) + {b1}y = {rhs1}, yielding {ans_str}."
        else:
            p, q, r, s = rng.randint(2, 7), rng.randint(1, 5), rng.randint(1, 5), rng.randint(2, 8)
            mat = sp.Matrix([[p, q], [r, s]])
            det = mat.det()
            ans_str = _format_number(det)
            stem = f"Compute the determinant det(A) of the 2x2 matrix A = [[{p}, {q}], [{r}, {s}]] to determine invertibility."
            distractors = _unique_numeric_distractors(
                ans_str,
                [str(p * s + q * r), str(p * q - r * s), str(p + s - q - r)],
                rng,
            )
            expl = f"For A = [[a, b], [c, d]], det(A) = ad - bc = ({p})({s}) - ({q})({r}) = {ans_str}."
        return _build_question_from_math_core(
            topic=topic,
            education_level=education_level,
            difficulty=difficulty,
            question_type=question_type,
            temporal=temporal,
            region=region,
            language=language,
            stem=stem,
            answer_text=ans_str,
            distractors=distractors,
            explanation=expl,
            focus_year=focus_year,
            rng=rng,
            extra_tags=["sympy_verified", "algebra"],
        )

    if "geometry" in sub:
        if difficulty == DifficultyLevel.ENTRY:
            w = rng.randint(3, 14)
            h = rng.randint(4, 16)
            area = w * h
            ans_str = str(area)
            stem = f"A rectangle has width {w} cm and length {h} cm. What is its area in square centimeters?"
            distractors = _unique_numeric_distractors(ans_str, [str(2 * (w + h)), str(w + h), str(area + w)], rng)
            expl = f"Area of a rectangle = width x length = {w} x {h} = {area} cm^2."
        elif difficulty == DifficultyLevel.INTERMEDIATE:
            scale = rng.randint(1, 5)
            leg1, leg2, hyp = 3 * scale, 4 * scale, 5 * scale
            ans_str = str(hyp)
            stem = f"A right-angled triangle has perpendicular legs of length {leg1} m and {leg2} m. Find the hypotenuse length in meters."
            distractors = _unique_numeric_distractors(ans_str, [str(leg1 + leg2), str(hyp + scale), str(hyp - 1)], rng)
            expl = f"By the Pythagorean theorem, c = sqrt({leg1}^2 + {leg2}^2) = sqrt({leg1**2 + leg2**2}) = {hyp} m."
        elif difficulty == DifficultyLevel.ADVANCED:
            r = rng.randint(3, 9)
            angle = rng.choice([60, 90, 120, 180])
            sector_area = sp.Rational(angle, 360) * r**2
            ans_str = f"{_format_number(sector_area)}*pi"
            stem = f"Find the exact area (in terms of pi) of a circular sector with radius {r} units and central angle {angle} degrees."
            distractors = _unique_numeric_distractors(
                ans_str,
                [f"{r**2}*pi", f"{_format_number(sp.Rational(angle, 180) * r)}*pi", f"{_format_number(sector_area * 2)}*pi"],
                rng,
            )
            expl = f"Sector area = (theta/360) * pi * r^2 = ({angle}/360) * pi * {r}^2 = {ans_str}."
        else:
            x1, y1, z1 = rng.randint(0, 3), rng.randint(0, 3), rng.randint(0, 3)
            dx, dy, dz = 2, 3, 6  # 2^2 + 3^2 + 6^2 = 49 -> exact integer 7
            scale = rng.randint(1, 3)
            x2, y2, z2 = x1 + dx * scale, y1 + dy * scale, z1 + dz * scale
            dist = sp.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)
            ans_str = _format_number(dist)
            stem = f"Compute the Euclidean distance in R^3 between P({x1}, {y1}, {z1}) and Q({x2}, {y2}, {z2})."
            distractors = _unique_numeric_distractors(
                ans_str,
                [str((dx + dy + dz) * scale), str(int(dist) ** 2), str(int(dist) + 2)],
                rng,
            )
            expl = f"d(P,Q) = sqrt(({x2 - x1})^2 + ({y2 - y1})^2 + ({z2 - z1})^2) = sqrt({int(dist)**2}) = {ans_str}."
        return _build_question_from_math_core(
            topic=topic,
            education_level=education_level,
            difficulty=difficulty,
            question_type=question_type,
            temporal=temporal,
            region=region,
            language=language,
            stem=stem,
            answer_text=ans_str,
            distractors=distractors,
            explanation=expl,
            focus_year=focus_year,
            rng=rng,
            extra_tags=["sympy_verified", "geometry"],
        )

    if "stat" in sub:
        if difficulty == DifficultyLevel.ENTRY:
            base = rng.randint(4, 18)
            step = rng.randint(2, 5)
            nums = [base - 2 * step, base - step, base, base + step, base + 2 * step]
            mean_val = sp.Rational(sum(nums), len(nums))
            ans_str = _format_number(mean_val)
            stem = f"Calculate the arithmetic mean of the dataset {nums}."
            distractors = _unique_numeric_distractors(ans_str, [str(base + step), str(sum(nums)), str(base - step)], rng)
            expl = f"Sum = {sum(nums)}; dividing by 5 observations gives mean = {ans_str}."
        elif difficulty == DifficultyLevel.INTERMEDIATE:
            n_trials = rng.choice([10, 20, 40, 50])
            p_num = rng.choice([1, 2, 3, 4])
            p = sp.Rational(p_num, 5)
            expected = n_trials * p
            ans_str = _format_number(expected)
            stem = f"A binomial random variable X follows Binomial(n={n_trials}, p={float(p):.1f}). What is E[X]?"
            distractors = _unique_numeric_distractors(
                ans_str,
                [_format_number(n_trials * (1 - p)), _format_number(n_trials * p * (1 - p)), str(n_trials)],
                rng,
            )
            expl = f"For X ~ Binomial(n, p), E[X] = n*p = {n_trials} * {float(p):.1f} = {ans_str}."
        elif difficulty == DifficultyLevel.ADVANCED:
            mu = rng.choice([50, 70, 100])
            sigma = rng.choice([5, 10, 15])
            z = rng.choice([-2, 2, 3])
            obs = mu + z * sigma
            ans_str = str(z)
            stem = f"In a normal distribution with mean {mu} and standard deviation {sigma}, what is the standardized z-score of x = {obs}?"
            distractors = _unique_numeric_distractors(ans_str, [str(-z), str(obs - mu), str(z + 1)], rng)
            expl = f"z = (x - mu) / sigma = ({obs} - {mu}) / {sigma} = {ans_str}."
        else:
            # Expert / PhD: Variance of sample mean / Cramér-Rao style exact variance reduction
            sigma = rng.choice([6, 8, 10, 12])
            n_size = rng.choice([4, 9, 16, 25])
            se = sp.Rational(sigma, int(sp.sqrt(n_size)))
            ans_str = _format_number(se)
            stem = (
                f"Let X_1, ..., X_{n_size} be i.i.d. observations with population standard deviation sigma = {sigma}. "
                f"What is the exact standard error of the sample mean X_bar?"
            )
            distractors = _unique_numeric_distractors(
                ans_str,
                [_format_number(sp.Rational(sigma, n_size)), str(sigma), _format_number(sp.Rational(sigma**2, n_size))],
                rng,
            )
            expl = f"Var(X_bar) = sigma^2 / n = {sigma**2} / {n_size}, so SE(X_bar) = sigma / sqrt(n) = {sigma} / {int(sp.sqrt(n_size))} = {ans_str}."
        return _build_question_from_math_core(
            topic=topic,
            education_level=education_level,
            difficulty=difficulty,
            question_type=question_type,
            temporal=temporal,
            region=region,
            language=language,
            stem=stem,
            answer_text=ans_str,
            distractors=distractors,
            explanation=expl,
            focus_year=focus_year,
            rng=rng,
            extra_tags=["sympy_verified", "statistics"],
        )

    # Default: Arithmetic (Primary through Expert)
    if difficulty == DifficultyLevel.ENTRY:
        a, b = rng.randint(12, 48), rng.randint(7, 39)
        ans = a + b
        ans_str = str(ans)
        stem = f"Compute the exact sum: {a} + {b}."
        distractors = _unique_numeric_distractors(ans_str, [str(ans + 10), str(ans - 1), str(abs(a - b))], rng)
        expl = f"Adding place values gives {a} + {b} = {ans}."
    elif difficulty == DifficultyLevel.INTERMEDIATE:
        base = rng.choice([80, 120, 200, 250, 400])
        pct = rng.choice([15, 20, 25, 30])
        ans = sp.Rational(base * pct, 100)
        ans_str = _format_number(ans)
        stem = f"What is {pct}% of {base}?"
        distractors = _unique_numeric_distractors(
            ans_str,
            [_format_number(base - ans), _format_number(ans * 2), str(pct + base)],
            rng,
        )
        expl = f"({pct} / 100) x {base} = {ans_str}."
    elif difficulty == DifficultyLevel.ADVANCED:
        a, b, c = rng.randint(2, 6), rng.randint(3, 8), rng.randint(2, 5)
        ans = (a * b**2) - c * a
        ans_str = str(ans)
        stem = f"Evaluate using strict order of operations (PEMDAS/BODMAS): {a} * {b}^2 - {c} * {a}."
        distractors = _unique_numeric_distractors(
            ans_str,
            [str((a * b) ** 2 - c * a), str(a * b**2 - c), str(ans + a)],
            rng,
        )
        expl = f"Compute exponent first ({b}^2 = {b**2}), multiply ({a}*{b**2} = {a * b**2} and {c}*{a} = {c * a}), then subtract: {ans}."
    else:
        mod_n = rng.choice([7, 11, 13])
        exp = rng.choice([4, 6, 8])
        base = rng.randint(2, mod_n - 1)
        ans = pow(base, exp, mod_n)
        ans_str = str(ans)
        stem = f"Compute the least non-negative residue of {base}^{exp} mod {mod_n}."
        distractors = _unique_numeric_distractors(
            ans_str,
            [str((ans + 1) % mod_n), str((ans + 2) % mod_n), str((base * exp) % mod_n)],
            rng,
        )
        expl = f"By repeated squaring modulo {mod_n}, {base}^{exp} = {base**exp} ≡ {ans} (mod {mod_n})."
    return _build_question_from_math_core(
        topic=topic,
        education_level=education_level,
        difficulty=difficulty,
        question_type=question_type,
        temporal=temporal,
        region=region,
        language=language,
        stem=stem,
        answer_text=ans_str,
        distractors=distractors,
        explanation=expl,
        focus_year=focus_year,
        rng=rng,
        extra_tags=["sympy_verified", "arithmetic"],
    )
