import re


class TextCleaner:

    @staticmethod
    def clean(text: str) -> str:

        if not text:
            return ""

        # Normalize line endings
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # Remove repeated page headers
        text = re.sub(
            r"Class\s+\d+\s+.*?Examination.*?\n",
            "",
            text,
            flags=re.IGNORECASE
        )

        # Remove page numbers
        text = re.sub(
            r"Page\s+\d+\s+of\s+\d+",
            "",
            text,
            flags=re.IGNORECASE
        )

        # Remove excessive empty lines
        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text
        )

        # Remove isolated OCR option noise
        lines = text.split("\n")

        cleaned_lines = []

        for line in lines:

            stripped = line.strip()

            if not stripped:
                cleaned_lines.append("")
                continue

            # Skip repeated meaningless OCR artifacts
            if re.fullmatch(r"[a-dA-D]\.", stripped):
                continue

            cleaned_lines.append(line)

        return "\n".join(cleaned_lines).strip()


def clean_text(text: str) -> str:
    return TextCleaner.clean(text)


text_cleaner = TextCleaner()