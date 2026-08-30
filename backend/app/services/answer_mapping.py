import re


ANSWER_PATTERN = re.compile(
    r"(?m)^\s*(\d{1,3})[\.\):\-]\s*(.+?)\s*$"
)


def normalize_answer(answer: str):

    if answer is None:
        return None

    answer = answer.strip()

    answer = re.sub(
        r"\s+",
        " ",
        answer
    )

    return answer.lower()


def extract_answers(text: str):

    if not text:
        return {}

    answers = {}

    matches = ANSWER_PATTERN.finditer(text)

    for match in matches:

        question_number = int(
            match.group(1)
        )

        answer = match.group(2).strip()

        # Ignore empty/invalid answers
        if len(answer) < 1:
            continue

        answers[question_number] = answer

    return answers


def map_answers(
    questions,
    answer_sheet_text,
    answer_key=None
):

    student_answers = extract_answers(
        answer_sheet_text
    )

    answer_key = answer_key or {}

    mapped_answers = []

    for question in questions:

        question_number = question[
            "question_number"
        ]

        student_answer = student_answers.get(
            question_number
        )

        correct_answer = answer_key.get(
            str(question_number)
        )

        is_correct = None

        if (
            student_answer is not None
            and correct_answer is not None
        ):

            is_correct = (
                normalize_answer(student_answer)
                ==
                normalize_answer(correct_answer)
            )

        mapped_answers.append(
            {
                "question_number": question_number,
                "student_answer": student_answer,
                "correct_answer": correct_answer,
                "is_correct": is_correct
            }
        )

    return mapped_answers