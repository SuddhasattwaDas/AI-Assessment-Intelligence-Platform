import re


def extract_answers(ocr_text: str) -> dict[int, str]:
    """
    Extract answers from OCR text.

    Supports formats like:

    1. B
    2. Sickle cell anemia
    3. Sporozoite

    or:

    Q1. B
    Q2. Sickle cell anemia
    """

    answers = {}

    # Normalize text
    text = ocr_text.replace("\r", "\n")

    # Match question number followed by its answer
    pattern = r"(?:^|\n)\s*(?:Q(?:uestion)?\s*)?(\d{1,3})\s*[\.\):\-]\s*(.+?)(?=\n\s*(?:Q(?:uestion)?\s*)?\d{1,3}\s*[\.\):\-]|\Z)"

    matches = re.findall(
        pattern,
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    for question_number, answer in matches:

        cleaned_answer = clean_answer(answer)

        if cleaned_answer:
            answers[int(question_number)] = cleaned_answer

    return answers


def clean_answer(answer: str) -> str:
    """
    Clean OCR noise from extracted answers.
    """

    answer = answer.strip()

    # Replace multiple spaces/newlines with single spaces
    answer = re.sub(r"\s+", " ", answer)

    # Remove common OCR noise
    answer = re.sub(
        r"^(Answer|Ans)\s*[:\-]?\s*",
        "",
        answer,
        flags=re.IGNORECASE
    )

    return answer.strip()