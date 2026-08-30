import re


HEADER_PATTERNS = [

    r"Class\s+\d+\s+.*Examination.*",

    r"Page\s+\d+\s+of\s+\d+",

    r"^\s*SECTION\s+[A-Z]+\s*$",

    r"Board Examination",

]


def normalize_whitespace(
    text: str
) -> str:

    text = text.replace(
        "\r",
        "\n"
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    return text.strip()


def remove_headers_and_footers(
    text: str
) -> str:

    lines = text.splitlines()

    cleaned = []

    for line in lines:

        stripped = line.strip()

        if not stripped:
            cleaned.append("")
            continue

        is_header = False

        for pattern in HEADER_PATTERNS:

            if re.search(
                pattern,
                stripped,
                re.IGNORECASE
            ):
                is_header = True
                break

        if not is_header:
            cleaned.append(stripped)

    return "\n".join(cleaned)


def clean_text(
    text: str
) -> str:

    text = remove_headers_and_footers(
        text
    )

    text = normalize_whitespace(
        text
    )

    return text