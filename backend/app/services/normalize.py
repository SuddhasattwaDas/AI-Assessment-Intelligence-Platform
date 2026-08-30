import re


def normalize_text(text: str) -> str:

    if not text:
        return ""

    # Remove Windows line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove repeated spaces
    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    # Remove excessive blank lines
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    # Remove spaces before newlines
    text = re.sub(
        r" +\n",
        "\n",
        text
    )

    return text.strip()