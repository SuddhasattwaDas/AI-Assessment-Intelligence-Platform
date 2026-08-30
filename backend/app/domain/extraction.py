from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Question:
    question_number: int
    question_text: str
    options: List[str] = field(default_factory=list)


@dataclass
class Answer:
    question_number: int
    answer: str


@dataclass
class PageExtraction:
    page_number: int
    text: str


@dataclass
class DocumentExtraction:
    pages: List[PageExtraction] = field(default_factory=list)
    full_text: str = ""


@dataclass
class ExtractionResult:
    questions: List[Question] = field(default_factory=list)
    answers: List[Answer] = field(default_factory=list)