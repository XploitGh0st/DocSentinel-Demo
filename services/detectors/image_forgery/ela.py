"""
DocSentinel — Error Level Analysis (ELA) Module

Detects pixel-level image tampering by exploiting JPEG compression artifacts.
When a JPEG image is re-saved, unmodified regions compress uniformly, while
tampered regions (pasted text, cloned seals, edited values) show higher residual
error because they were compressed at a different quality level or contain
injected noise from a different scanner/source.

This module re-compresses the image at a known quality, computes the absolute
pixel difference, and analyses 16x16 block mean error to identify suspicious
regions with anomalously high compression residuals.
"""

from PIL import Image, ImageChops, ImageEnhance
import numpy as np
import cv2
import tempfile
import os
from pathlib import Path


def run_ela(image_path: str, quality: int = 90) -> tuple[np.ndarray, float]:
    """
    Perform Error Level Analysis on a JPEG image.

    Re-saves the image at a known JPEG quality, then computes the per-pixel
    absolute difference between the original and re-compressed versions.
    Tampered regions exhibit higher error levels due to different compression
    histories or injected scanner noise.

    Args:
        image_path: Path to the input image (JPEG, PNG, or TIFF).
        quality: JPEG quality level for re-compression (default: 90).

    Returns:
        ela_array: H x W x 3 uint8 numpy array of the amplified ELA image.
        suspicion_score: Float 0.0-1.0 indicating likelihood of tampering.
    """
    original = Image.open(image_path).convert("RGB")

    # Re-save at known quality to a temporary file
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp_fd)
    try:
        original.save(tmp_path, "JPEG", quality=quality)
        recompressed = Image.open(tmp_path).convert("RGB")
    finally:
        os.unlink(tmp_path)  # clean up temp file

    # Compute raw pixel-level difference before amplification
    ela_img = ImageChops.difference(original, recompressed)
    raw_ela = np.array(ela_img, dtype=np.float64)

    # Find maximum difference across all channels for amplitude scaling
    extrema = ela_img.getextrema()
    max_diff = max(ex[1] for ex in extrema)

    # If no difference at all, the image is perfectly uniform
    if max_diff == 0:
        return np.zeros_like(np.array(original)), 0.0

    # Amplify the difference: scale so that the max pixel value becomes 255
    scale = 255.0 / max_diff
    ela_img = ImageEnhance.Brightness(ela_img).enhance(scale)
    ela_array = np.array(ela_img)

    # Block-level analysis for suspicion scoring
    suspicion_score = compute_block_suspicion(raw_ela)

    return ela_array, suspicion_score


def compute_block_suspicion(raw_ela: np.ndarray, block_size: int = 16) -> float:
    """
    Compute a suspicion score based on the proportion of image blocks
    with anomalously high mean error.

    Clean single-compression images typically have 10-15% high-error blocks
    (from text edges and sharp transitions). Forged images with noise
    injection or multi-pass compression have 30-40%+ high-error blocks.

    Args:
        raw_ela: H x W x 3 float64 array of raw (unamplified) ELA differences.
        block_size: Size of each square analysis block (default: 16).

    Returns:
        Suspicion score in range 0.0-1.0.
    """
    h, w = raw_ela.shape[:2]
    block_means = []

    # Compute mean error per non-overlapping block
    for y in range(0, h - block_size, block_size):
        for x in range(0, w - block_size, block_size):
            block = raw_ela[y:y + block_size, x:x + block_size]
            block_means.append(float(np.mean(block)))

    if not block_means:
        return 0.0

    # Count blocks exceeding the error threshold
    error_threshold = 1.0  # raw pixel difference per block
    high_error_blocks = sum(1 for m in block_means if m > error_threshold)
    high_error_ratio = high_error_blocks / len(block_means)

    # Normalize to 0.0-1.0 range
    suspicion = (high_error_ratio - 0.10) / 0.40
    return max(0.0, min(suspicion, 1.0))


def generate_heatmap(original_path: str, ela_array: np.ndarray, output_path: str) -> str:
    """
    Generate a colourised heatmap overlay combining the original image
    with the ELA result using OpenCV's JET colour map.

    Args:
        original_path: Path to the original image file.
        ela_array: H x W x 3 uint8 numpy array from run_ela().
        output_path: Path to save the output heatmap PNG.

    Returns:
        output_path: The path where the heatmap was saved.
    """
    # Convert ELA to grayscale for colourmap application
    ela_gray = cv2.cvtColor(ela_array, cv2.COLOR_RGB2GRAY)

    # Apply JET colourmap: blue (low) -> green -> yellow -> red (high)
    heatmap = cv2.applyColorMap(ela_gray, cv2.COLORMAP_JET)

    # Load and resize original to match heatmap dimensions
    original_cv = cv2.imread(original_path)
    original_cv = cv2.resize(original_cv, (heatmap.shape[1], heatmap.shape[0]))

    # Blend: 60% original + 40% heatmap for readable overlay
    overlay = cv2.addWeighted(original_cv, 0.6, heatmap, 0.4, 0)

    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(output_path, overlay)

    return output_path
