"""OpenCV image quality inspection, CLAHE contrast enhancement, and denoising."""

from __future__ import annotations

import cv2
import numpy as np

MIN_DIMENSION_PX = 800
BLUR_LAPLACIAN_THRESHOLD = 100.0


def preprocess_page(bgr_image: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Assess image quality and enhance contrast/noise in RAM for OCR."""
    warnings: list[str] = []
    height, width = bgr_image.shape[:2]
    if min(height, width) < MIN_DIMENSION_PX:
        warnings.append("LOW_RESOLUTION")

    gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_score < BLUR_LAPLACIAN_THRESHOLD:
        warnings.append("BLURRY_SCAN")

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    denoised = cv2.fastNlMeansDenoising(
        enhanced, None, h=10, templateWindowSize=7, searchWindowSize=21
    )
    return denoised, warnings
