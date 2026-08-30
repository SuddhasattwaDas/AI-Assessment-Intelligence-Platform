from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Answer:
    """
    Represents one extracted student answer.

    The answer may span multiple pages and may contain
    diagrams, tables, labels, or other visual regions.
    """

    answer_number: Optional[str]

    text: str

    page_numbers: list[int] = field(
        default_factory=list
    )

    visual_region_ids: list[str] = field(
        default_factory=list
    )

    metadata: dict = field(
        default_factory=dict
    )