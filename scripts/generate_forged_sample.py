"""
DocSentinel -- Forged Sample Generator

Creates synthetic clean and forged land record images for demo and testing.
The forged sample injects random noise into tampered regions, simulating
real-world forgery where pasted content comes from a different scan source
with a different noise profile. This creates ELA-detectable block anomalies.

Usage: python scripts/generate_forged_sample.py
"""

import os
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

CLEAN_DIR = os.path.join("data", "fixtures", "clean")
FORGED_DIR = os.path.join("data", "fixtures", "forged")


def create_clean_sample() -> str:
    """Create a synthetic clean land record image saved at JPEG q=95."""
    Path(CLEAN_DIR).mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (800, 1100), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Outer border
    draw.rectangle([20, 20, 780, 1080], outline="black", width=2)

    # Header bar
    draw.rectangle([20, 20, 780, 90], fill=(200, 220, 255), outline="black")
    draw.text((30, 30), "GOVERNMENT OF INDIA", fill=(0, 0, 120))
    draw.text((30, 55), "LAND RECORDS DEPARTMENT", fill=(0, 0, 120))

    # Sub-header
    draw.line([(20, 110), (780, 110)], fill="black", width=1)
    draw.text((30, 118), "CERTIFIED EXTRACT OF LAND RECORD", fill="black")
    draw.line([(20, 145), (780, 145)], fill="black", width=1)

    # Document reference
    draw.text((30, 160), "Reference No: LR/2024/BLR/045678", fill="gray")
    draw.text((500, 160), "Date: 15-03-2024", fill="gray")

    # Main content
    fields = [
        ("Survey Number:", "SY/456/789"),
        ("Village:", "Koramangala"),
        ("Taluk:", "Bangalore South"),
        ("District:", "Bangalore Urban"),
        ("State:", "Karnataka"),
        ("", ""),
        ("Owner Name:", "RAMESH KUMAR SHARMA"),
        ("Father's Name:", "LATE SHRI MOHAN SHARMA"),
        ("", ""),
        ("Extent of Land:", "2 Acres 4 Guntas"),
        ("Patta Number:", "12345"),
        ("Classification:", "Dry Land (Bagayat)"),
        ("", ""),
        ("Registered Value:", "Rs. 45,00,000/-"),
        ("Market Value:", "Rs. 52,00,000/-"),
        ("Encumbrance:", "NIL"),
    ]

    y_pos = 200
    for label, value in fields:
        if label == "":
            y_pos += 10
            continue
        draw.text((50, y_pos), label, fill="black")
        draw.text((250, y_pos), value, fill=(0, 0, 100))
        y_pos += 30

    draw.line([(40, 750), (760, 750)], fill="gray", width=1)
    draw.text((50, 770), "Issued by:", fill="black")
    draw.text((50, 795), "Office of the Sub-Registrar", fill="black")
    draw.text((50, 820), "Koramangala, Bangalore Urban", fill="black")
    draw.text((50, 845), "Date of Issue: 15-03-2024", fill="black")

    draw.ellipse([580, 780, 750, 880], outline="blue", width=2)
    draw.ellipse([590, 790, 740, 870], outline="blue", width=1)
    draw.text((620, 810), "OFFICIAL", fill="blue")
    draw.text((630, 835), "SEAL", fill="blue")

    draw.line([(550, 920), (750, 920)], fill="black", width=1)
    draw.text((570, 925), "Sub-Registrar", fill="black")

    draw.line([(20, 1020), (780, 1020)], fill="gray", width=1)
    draw.text((30, 1035), "This is a computer-generated document from NIC e-District Portal",
              fill="gray")
    draw.text((30, 1055), "Verification: https://edistrict.karnataka.gov.in/verify/LR045678",
              fill="gray")

    output_path = os.path.join(CLEAN_DIR, "land_record_clean.jpg")
    img.save(output_path, "JPEG", quality=95)
    return output_path


def create_forged_sample() -> str:
    """
    Create a forged land record with ELA-detectable noise artifacts.

    Injects random noise (simulating a different scanner source) into
    tampered regions, then draws forged text on top. The noise creates
    blocks with anomalously high ELA error compared to the clean background,
    which is detectable via block-level statistical analysis.
    """
    Path(FORGED_DIR).mkdir(parents=True, exist_ok=True)
    clean_path = os.path.join(CLEAN_DIR, "land_record_clean.jpg")

    if not os.path.exists(clean_path):
        create_clean_sample()

    # Load clean image
    base = Image.open(clean_path).convert("RGB")
    arr = np.array(base, dtype=np.uint8).copy()

    # Inject strong noise into tampered regions
    # This simulates content pasted from a different scanner/source
    tamper_regions = [
        (190, 235, 200, 560),   # survey number area
        (300, 355, 200, 600),   # owner name area
        (420, 475, 200, 600),   # value area
        (495, 630, 35, 765),    # large forged authorization block
        (775, 895, 390, 580),   # forged seal area
    ]

    for y1, y2, x1, x2 in tamper_regions:
        region = arr[y1:y2, x1:x2].astype(np.int16)
        # Add significant Gaussian-like noise (std=15)
        noise = np.random.randint(-20, 21, region.shape, dtype=np.int16)
        arr[y1:y2, x1:x2] = np.clip(region + noise, 0, 255).astype(np.uint8)

    # Convert back to PIL for text rendering
    img = Image.fromarray(arr)
    draw = ImageDraw.Draw(img)

    # Draw forged content
    draw.text((210, 200), "Survey Number:  SY/999/FORGED", fill=(0, 0, 100))
    draw.text((210, 318), "Owner Name:  FRAUDULENT BUYER", fill=(0, 0, 100))
    draw.text((210, 438), "Registered Value:  Rs. 1,95,00,000/-", fill=(0, 0, 100))

    draw.text((55, 510), "SPECIAL RESOLUTION: Property cleared for transfer", fill=(0, 80, 0))
    draw.text((55, 545), "Authorized by: Addl. Registrar (FORGED)", fill=(0, 80, 0))
    draw.text((55, 580), "Date: 01-01-2024  |  Ref: FAKE/2024/001", fill=(0, 80, 0))

    draw.ellipse([400, 785, 570, 885], outline="blue", width=3)
    draw.text((440, 818), "NOTARY", fill="blue")
    draw.text((445, 843), "PUBLIC", fill="blue")

    # Save at same quality as clean — the noise in tampered regions
    # will compress differently under JPEG, creating ELA artifacts
    output_path = os.path.join(FORGED_DIR, "land_record_tampered.jpg")
    img.save(output_path, "JPEG", quality=95)
    return output_path


if __name__ == "__main__":
    print("[DocSentinel] Generating test fixtures...")
    print()

    clean_path = create_clean_sample()
    print(f"  Clean sample:  {clean_path}")

    forged_path = create_forged_sample()
    print(f"  Forged sample: {forged_path}")

    print()
    print("  Run ELA detection:")
    print(f"    python ela_demo.py {forged_path}")
