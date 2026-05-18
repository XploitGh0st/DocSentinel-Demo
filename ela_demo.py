"""
DocSentinel — ELA Forgery Detection Demo
Detects pixel-level image tampering using Error Level Analysis.
Part of the DocSentinel document integrity platform.
Usage: python ela_demo.py <image_path> [--output heatmap.png] [--quality 90]
"""

import argparse
import sys
import os
import tempfile
import numpy as np
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance


def run_ela(image_path: str, quality: int = 90) -> tuple[np.ndarray, float]:
    """
    Perform Error Level Analysis on an image.

    Re-saves the image at a known JPEG quality, computes the per-pixel
    absolute difference, amplifies it, and analyses block-level statistics
    to identify tampered regions with different compression histories.

    Returns:
        ela_array: H x W x 3 uint8 numpy array (amplified ELA image)
        suspicion_score: float 0.0-1.0 indicating likelihood of tampering
    """
    original = Image.open(image_path).convert("RGB")

    # Re-save at known quality to temporary file
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp_fd)
    try:
        original.save(tmp_path, "JPEG", quality=quality)
        recompressed = Image.open(tmp_path).convert("RGB")
    finally:
        os.unlink(tmp_path)

    # Compute raw pixel-level difference before amplification
    ela_img = ImageChops.difference(original, recompressed)
    raw_ela = np.array(ela_img, dtype=np.float64)

    # Find max difference for scaling
    extrema = ela_img.getextrema()
    max_diff = max(ex[1] for ex in extrema)

    if max_diff == 0:
        return np.zeros_like(np.array(original)), 0.0

    # Amplify: scale max pixel value to 255
    scale = 255.0 / max_diff
    ela_img = ImageEnhance.Brightness(ela_img).enhance(scale)
    ela_array = np.array(ela_img)

    # --- Suspicion scoring ---
    # Compute per-block mean error on the RAW (unamplified) ELA image
    block_size = 16
    h, w = raw_ela.shape[:2]
    block_means = []
    for y in range(0, h - block_size, block_size):
        for x in range(0, w - block_size, block_size):
            block = raw_ela[y:y + block_size, x:x + block_size]
            block_means.append(float(np.mean(block)))

    if not block_means:
        return ela_array, 0.0

    # Count proportion of blocks with mean error above the noise floor
    # Clean single-compression images have ~10-15% high-error blocks
    # (from text edges and sharp transitions)
    # Forged images with noise injection have ~30-40% high-error blocks
    # (tampered regions have fundamentally different compression residuals)
    error_threshold = 1.0  # raw pixel difference threshold per block
    high_error_blocks = sum(1 for m in block_means if m > error_threshold)
    high_error_ratio = high_error_blocks / len(block_means)

    # Normalize: map the 0.10-0.50 range to a 0.0-1.0 suspicion score
    # Below 0.15 ratio = clean, above 0.20 = suspicious, above 0.30 = tampered
    suspicion = (high_error_ratio - 0.10) / 0.40
    suspicion = max(0.0, min(suspicion, 1.0))

    return ela_array, suspicion


def generate_heatmap(original_path: str, ela_array: np.ndarray, output_path: str) -> str:
    """Generate a colourised heatmap overlay using OpenCV COLORMAP_JET."""
    import cv2

    ela_gray = cv2.cvtColor(ela_array, cv2.COLOR_RGB2GRAY)
    heatmap = cv2.applyColorMap(ela_gray, cv2.COLORMAP_JET)
    original_cv = cv2.imread(original_path)
    original_cv = cv2.resize(original_cv, (heatmap.shape[1], heatmap.shape[0]))
    overlay = cv2.addWeighted(original_cv, 0.6, heatmap, 0.4, 0)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(output_path, overlay)
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="DocSentinel -- ELA Forgery Detection Demo",
        epilog="Part of the DocSentinel document integrity platform."
    )
    parser.add_argument("image_path", help="Path to the image to analyse")
    parser.add_argument("--output", "-o", default=None,
                        help="Output path for heatmap (default: <input>_heatmap.png)")
    parser.add_argument("--quality", "-q", type=int, default=90,
                        help="JPEG re-compression quality (default: 90)")
    args = parser.parse_args()

    # Validate input
    if not os.path.isfile(args.image_path):
        print(f"[DocSentinel] Error: file not found: {args.image_path}")
        sys.exit(1)

    filename = os.path.basename(args.image_path)
    input_stem = Path(args.image_path).stem
    output_path = args.output or f"{input_stem}_heatmap.png"

    print(f"[DocSentinel] Analysing: {filename}")
    print("[DocSentinel] Running Error Level Analysis...")

    # Run ELA
    ela_array, score = run_ela(args.image_path, quality=args.quality)

    print(f"[DocSentinel] ELA suspicion score: {score:.3f}")

    # Verdict
    if score > 0.15:
        print("[DocSentinel] Verdict: !!  TAMPERED -- pixel-level anomalies detected")
    elif score > 0.08:
        print("[DocSentinel] Verdict: !!  SUSPICIOUS -- manual review recommended")
    else:
        print("[DocSentinel] Verdict: OK  CLEAN -- no anomalies detected")

    # Generate and save heatmap
    generate_heatmap(args.image_path, ela_array, output_path)
    print(f"[DocSentinel] Heatmap saved to: {output_path}")


if __name__ == "__main__":
    main()
