import re


class MappingService:

    def extract_answers(
        self,
        text: str
    ) -> dict:

        pattern = (
            r"(?m)"
            r"^\s*"
            r"(\d+)"
            r"[.)]?"
            r"\s*"
            r"(?:answer\s*[:\-]?\s*)?"
            r"([A-D])"
            r"\s*$"
        )

        matches = re.findall(
            pattern,
            text.upper()
        )

        answers = {}

        for question_number, answer in matches:

            answers[int(question_number)] = (
                answer
            )

        return answers

    def map_answers(
        self,
        questions: list,
        answer_text: str
    ) -> dict:

        answers = self.extract_answers(
            answer_text
        )

        mapped_answers = []

        for question in questions:

            question_number = (
                question["question_number"]
            )

            answer = answers.get(
                question_number
            )

            mapped_answers.append({
                "question_number": question_number,

                "question": question[
                    "question"
                ],

                "mapped_answer": answer,

                "answer_found": (
                    answer is not None
                )
            })

        return {
            "total_questions": len(
                questions
            ),

            "mapped_answers": mapped_answers
        }


mapping_service = MappingService()