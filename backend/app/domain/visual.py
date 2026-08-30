from dataclasses import dataclass
from typing import Optional


@dataclass
class BoundingBox:
    """
    Represents the position of an element
    inside a normalized page.
    """

    x: int
    y: int
    width: int
    height: int


@dataclass
class VisualElement:
    """
    Represents a non-text or visually important
    region detected on a document page.

    Examples:
    - diagram
    - table
    - graph
    - figure
    - image
    """

    element_id: str

    element_type: str

    page_number: int

    bounding_box: BoundingBox

    image_path: str

    description: Optional[str] = None

    confidence: Optional[float] = None