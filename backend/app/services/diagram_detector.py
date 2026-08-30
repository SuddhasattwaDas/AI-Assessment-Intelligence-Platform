from pathlib import Path
from uuid import uuid4

import cv2

from app.core.config import settings
from app.domain.extraction import (
    BoundingBox,
    ExtractedDiagram,
)


class DiagramDetector:

    MIN_REGION_WIDTH = 100
    MIN_REGION_HEIGHT = 100
    MIN_REGION_AREA = 10_000

    def detect(
        self,
        image_path: str,
        assessment_id: str,
        page_number: int,
        document_type: str,
    ) -> list[ExtractedDiagram]:

        source_path = Path(image_path)

        if not source_path.exists():

            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        image = cv2.imread(
            str(source_path)
        )

        if image is None:

            raise ValueError(
                f"Unable to read image: {image_path}"
            )

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY,
        )

        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            31,
            15,
        )

        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT,
            (5, 5),
        )

        processed = cv2.dilate(
            binary,
            kernel,
            iterations=2,
        )

        contours, _ = cv2.findContours(
            processed,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        diagrams = []

        output_dir = (
            settings.processed_dir
            / assessment_id
            / "visual_regions"
            / document_type
            / f"page_{page_number}"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        diagram_index = 1

        for contour in contours:

            x, y, width, height = (
                cv2.boundingRect(contour)
            )

            area = width * height

            if width < self.MIN_REGION_WIDTH:
                continue

            if height < self.MIN_REGION_HEIGHT:
                continue

            if area < self.MIN_REGION_AREA:
                continue

            padding = 10

            x_start = max(
                0,
                x - padding,
            )

            y_start = max(
                0,
                y - padding,
            )

            x_end = min(
                image.shape[1],
                x + width + padding,
            )

            y_end = min(
                image.shape[0],
                y + height + padding,
            )

            cropped_region = image[
                y_start:y_end,
                x_start:x_end,
            ]

            diagram_id = (
                f"{document_type}_"
                f"page_{page_number}_"
                f"diagram_{diagram_index}_"
                f"{uuid4().hex[:8]}"
            )

            output_path = (
                output_dir
                / f"{diagram_id}.png"
            )

            cv2.imwrite(
                str(output_path),
                cropped_region,
            )

            diagram = ExtractedDiagram(
                diagram_id=diagram_id,

                page_number=page_number,

                image_path=str(
                    output_path.resolve()
                ),

                bounding_box=BoundingBox(
                    x=x_start,
                    y=y_start,
                    width=x_end - x_start,
                    height=y_end - y_start,
                ),

                diagram_type="unknown",

                description=None,

                confidence=None,
            )

            diagrams.append(
                diagram
            )

            diagram_index += 1

        diagrams.sort(
            key=lambda diagram: (
                diagram.bounding_box.y
            )
        )

        return diagrams


diagram_detector = DiagramDetector()