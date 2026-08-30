from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Question:
    """
    Represents one extracted question from the question paper.
    """

    question_number: str

    text: str

    page_numbers: list[int] = field(
        default_factory=list
    )

    marks: Optional[float] = None

    visual_region_ids: list[str] = field(
        default_factory=list
    )

    metadata: dict = field(
        default_factory=dict
    )