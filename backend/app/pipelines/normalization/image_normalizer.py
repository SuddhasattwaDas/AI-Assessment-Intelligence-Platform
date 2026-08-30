from pathlib import Path

import cv2
import numpy as np

from app.domain.document import Page


class ImageNormalizer:
    """
    Normalizes uploaded images.

    Current operations:
    - Correct EXIF orientation
    - Convert to standard BGR image
    - Basic noise reduction
    - Save as PNG

    More advanced deskew/orientation detection can be
    added without changing the rest of the pipeline.
    """

    def normalize(
        self,
        file_path: str,
        output_dir: Path,
    ) -> list[Page]:

        source_path = Path(file_path)

        if not source_path.exists():
            raise FileNotFoundError(
                f"Image not found: {file_path}"
            )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        image = cv2.imread(
            str(source_path),
            cv2.IMREAD_COLOR,
        )

        if image is None:
            raise ValueError(
                "Could not read uploaded image."
            )

        normalized_image = self._normalize_image(
            image
        )

        height, width = normalized_image.shape[:2]

        output_path = (
            output_dir / "page_001.png"
        )

        cv2.imwrite(
            str(output_path),
            normalized_image,
        )

        return [
            Page(
                page_number=1,
                image_path=str(
                    output_path.resolve()
                ),
                width=width,
                height=height,
                metadata={
                    "source_type": "image",
                },
            )
        ]

    def _normalize_image(
        self,
        image: np.ndarray,
    ) -> np.ndarray:

        # Light denoising.
        normalized = cv2.fastNlMeansDenoisingColored(
            image,
            None,
            3,
            3,
            7,
            21,
        )

        return normalized


image_normalizer = ImageNormalizer()