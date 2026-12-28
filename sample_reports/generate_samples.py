"""
Generate realistic synthetic laboratory reports (digital PDFs + scanned PNG)
for MediAssist AI hackathon demonstrations.

ALL DATA IS 100% SYNTHETIC DEMONSTRATION DATA — NOT REAL PATIENT RECORDS.
"""

from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent


def _build_pdf_report(
    filename: str,
    lab_name: str,
    panel_title: str,
    patient_name: str,
    report_date: str,
    specimen_id: str,
    rows: list,
    notes: str,
) -> None:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 portrait

    navy = (0.043, 0.122, 0.227)
    teal = (0.051, 0.580, 0.533)
    slate = (0.28, 0.34, 0.42)
    red_banner = (0.72, 0.11, 0.11)
    light_bg = (0.945, 0.965, 0.985)
    border = (0.82, 0.86, 0.90)

    # Top demonstration notice banner
    page.draw_rect(fitz.Rect(36, 26, 559, 50), color=red_banner, fill=(0.996, 0.949, 0.949), width=0.8)
    page.insert_text(
        fitz.Point(52, 42),
        "SYNTHETIC DEMONSTRATION DATA - NOT A REAL PATIENT RECORD",
        fontsize=10.5,
        fontname="helv",
        color=red_banner,
    )

    # Header block
    page.insert_text(fitz.Point(36, 78), lab_name, fontsize=17, fontname="hebo", color=navy)
    page.insert_text(fitz.Point(36, 97), panel_title, fontsize=12, fontname="helv", color=teal)
    page.draw_line(fitz.Point(36, 108), fitz.Point(559, 108), color=teal, width=1.5)

    # Patient & Report metadata
    page.draw_rect(fitz.Rect(36, 118, 559, 178), color=border, fill=light_bg, width=0.7)
    page.insert_text(fitz.Point(48, 138), f"Patient Name: {patient_name}", fontsize=10, fontname="helv", color=navy)
    page.insert_text(fitz.Point(330, 138), f"Report Date: {report_date}", fontsize=10, fontname="helv", color=navy)
    page.insert_text(fitz.Point(48, 156), f"Specimen ID: {specimen_id}", fontsize=10, fontname="helv", color=slate)
    page.insert_text(fitz.Point(330, 156), "Sample Type: Venous Blood (Fasting)", fontsize=10, fontname="helv", color=slate)
    page.insert_text(fitz.Point(48, 171), "Status: Synthetic Demo Sample for OpenVerse 2026 Hackathon", fontsize=8.5, fontname="helv", color=slate)

    # Table Header
    y = 205
    page.draw_rect(fitz.Rect(36, y - 15, 559, y + 8), color=navy, fill=navy)
    col_x = [46, 255, 340, 420]
    headers = ["Test Name", "Reported Value", "Unit", "Reference Range"]
    for x, h in zip(col_x, headers):
        page.insert_text(fitz.Point(x, y), h, fontsize=9.8, fontname="hebo", color=(1, 1, 1))

    y += 26
    for idx, (test_name, value, unit, ref_range) in enumerate(rows):
        if idx % 2 == 1:
            page.draw_rect(fitz.Rect(36, y - 14, 559, y + 8), color=light_bg, fill=light_bg)
        page.insert_text(fitz.Point(col_x[0], y), test_name, fontsize=9.8, fontname="helv", color=navy)
        page.insert_text(fitz.Point(col_x[1], y), value, fontsize=9.8, fontname="hebo", color=navy)
        page.insert_text(fitz.Point(col_x[2], y), unit, fontsize=9.5, fontname="helv", color=slate)
        page.insert_text(fitz.Point(col_x[3], y), ref_range, fontsize=9.5, fontname="helv", color=slate)
        page.draw_line(fitz.Point(36, y + 9), fitz.Point(559, y + 9), color=border, width=0.5)
        y += 26

    # Laboratory notes
    y += 18
    page.insert_text(fitz.Point(36, y), "Laboratory Documentation Notes:", fontsize=10, fontname="hebo", color=navy)
    y += 16
    for line in notes.splitlines():
        page.insert_text(fitz.Point(36, y), line, fontsize=9.2, fontname="helv", color=slate)
        y += 14

    # Footer
    page.draw_line(fitz.Point(36, 785), fitz.Point(559, 785), color=border, width=0.7)
    page.insert_text(
        fitz.Point(36, 802),
        "SYNTHETIC DEMONSTRATION DATA - NOT A REAL PATIENT RECORD | MediAssist AI Hackathon Sample",
        fontsize=8.5,
        fontname="helv",
        color=slate,
    )

    doc.save(str(OUT_DIR / filename))
    doc.close()


def _build_scanned_png_report(filename: str) -> None:
    """Create a clean synthetic scanned-style laboratory report image (PNG) for OCR testing."""
    width, height = 1240, 1650
    img = Image.new("RGB", (width, height), color=(252, 253, 255))
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 34)
        font_head = ImageFont.truetype("arialbd.ttf", 24)
        font_body = ImageFont.truetype("arial.ttf", 22)
        font_small = ImageFont.truetype("arial.ttf", 18)
    except Exception:
        font_title = ImageFont.load_default()
        font_head = font_title
        font_body = font_title
        font_small = font_title

    navy = (11, 31, 58)
    teal = (13, 148, 136)
    red = (180, 30, 30)
    slate = (65, 80, 100)

    draw.rectangle([50, 40, width - 50, 96], fill=(254, 242, 242), outline=red, width=2)
    draw.text((80, 56), "SYNTHETIC DEMONSTRATION DATA - NOT A REAL PATIENT RECORD", fill=red, font=font_head)

    draw.text((55, 130), "Horizon Wellness Clinical Laboratory", fill=navy, font=font_title)
    draw.text((55, 178), "Thyroid & Micronutrient Panel (Scanned Report Sample)", fill=teal, font=font_head)
    draw.line([55, 220, width - 55, 220], fill=teal, width=3)

    draw.text((55, 245), "Patient Name: Aarav Sharma (Synthetic)", fill=navy, font=font_body)
    draw.text((740, 245), "Report Date: 2026-11-05", fill=navy, font=font_body)
    draw.text((55, 285), "Specimen ID: SYN-2026-1105-THY", fill=slate, font=font_body)

    y = 355
    draw.rectangle([55, y - 12, width - 55, y + 36], fill=navy)
    draw.text((75, y), "Test Name", fill=(255, 255, 255), font=font_head)
    draw.text((480, y), "Reported Value", fill=(255, 255, 255), font=font_head)
    draw.text((710, y), "Unit", fill=(255, 255, 255), font=font_head)
    draw.text((880, y), "Reference Range", fill=(255, 255, 255), font=font_head)

    rows = [
        ("Thyroid Stimulating Hormone (TSH)", "3.15", "uIU/mL", "0.40 - 4.50"),
        ("Free Thyroxine (Free T4)", "1.18", "ng/dL", "0.80 - 1.80"),
        ("Vitamin D (25-Hydroxy)", "19.4", "ng/mL", "30.0 - 100.0"),
        ("Vitamin B12", "342", "pg/mL", "200 - 900"),
        ("Serum Ferritin", "68.0", "ng/mL", "30.0 - 300.0"),
    ]

    y += 64
    for test_name, val, unit, ref in rows:
        draw.text((75, y), test_name, fill=navy, font=font_body)
        draw.text((480, y), val, fill=navy, font=font_head)
        draw.text((710, y), unit, fill=slate, font=font_body)
        draw.text((880, y), ref, fill=slate, font=font_body)
        draw.line([55, y + 40, width - 55, y + 40], fill=(210, 220, 230), width=2)
        y += 64

    draw.text(
        (55, y + 40),
        "Note: Synthetic image generated for testing Tesseract OCR extraction in MediAssist AI.",
        fill=slate,
        font=font_small,
    )
    img.save(str(OUT_DIR / filename), format="PNG")


def main() -> None:
    _build_pdf_report(
        filename="synthetic_cbc_lipid_panel_2026_06.pdf",
        lab_name="MetroCare Diagnostics Lab (Synthetic)",
        panel_title="Complete Blood Count & Lipid Profile",
        patient_name="Aarav Sharma (Synthetic)",
        report_date="2026-06-15",
        specimen_id="SYN-2026-0615-CBC",
        rows=[
            ("Hemoglobin (Hb)", "12.1", "g/dL", "13.0 - 17.0"),
            ("White Blood Cell Count (WBC)", "6.8", "10^3/uL", "4.0 - 11.0"),
            ("Red Blood Cell Count (RBC)", "4.6", "10^6/uL", "4.5 - 5.9"),
            ("Platelet Count", "245", "10^3/uL", "150 - 450"),
            ("Fasting Blood Glucose", "108", "mg/dL", "70 - 99"),
            ("Total Cholesterol", "224", "mg/dL", "< 200"),
            ("LDL Cholesterol", "146", "mg/dL", "< 100"),
            ("HDL Cholesterol", "46", "mg/dL", "> 40"),
            ("Triglycerides", "162", "mg/dL", "< 150"),
            ("Serum Creatinine", "0.95", "mg/dL", "0.70 - 1.30"),
            ("High-Sensitivity CRP", "1.9", "mg/L", "Not Specified"),
        ],
        notes=(
            "Fasting status reported as 10 hours prior to sample collection.\n"
            "High-Sensitivity CRP reference interval was omitted by originating synthetic template to demonstrate 'Unable to Determine' handling."
        ),
    )

    _build_pdf_report(
        filename="synthetic_followup_metabolic_panel_2026_10.pdf",
        lab_name="MetroCare Diagnostics Lab (Synthetic)",
        panel_title="Follow-Up Metabolic, Glycemic & Lipid Panel",
        patient_name="Aarav Sharma (Synthetic)",
        report_date="2026-10-20",
        specimen_id="SYN-2026-1020-MET",
        rows=[
            ("Hemoglobin (Hb)", "13.4", "g/dL", "13.0 - 17.0"),
            ("Fasting Blood Glucose", "96", "mg/dL", "70 - 99"),
            ("Hemoglobin A1c (HbA1c)", "5.6", "%", "4.0 - 5.6"),
            ("Total Cholesterol", "194", "mg/dL", "< 200"),
            ("LDL Cholesterol", "118", "mg/dL", "< 100"),
            ("HDL Cholesterol", "49", "mg/dL", "> 40"),
            ("Triglycerides", "138", "mg/dL", "< 150"),
            ("Serum Creatinine", "0.92", "mg/dL", "0.70 - 1.30"),
            ("ALT (SGPT)", "31", "U/L", "7 - 56"),
            ("AST (SGOT)", "27", "U/L", "10 - 40"),
        ],
        notes=(
            "Follow-up synthetic laboratory report spaced four months after June 2026 baseline.\n"
            "Suitable for testing timeline comparison across matching units (mg/dL, g/dL) in MediAssist AI."
        ),
    )

    _build_scanned_png_report("synthetic_thyroid_vitamin_scan_2026_11.png")
    print("Synthetic sample reports generated successfully in:", OUT_DIR)


if __name__ == "__main__":
    main()
