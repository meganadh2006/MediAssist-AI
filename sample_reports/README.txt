SYNTHETIC DEMONSTRATION DATA – NOT A REAL PATIENT RECORD

This folder contains synthetic laboratory reports created exclusively for the
OpenVerse 2026 Hackathon demonstration of MediAssist AI:

1. synthetic_cbc_lipid_panel_2026_06.pdf
   - Digital PDF report dated 2026-06-15 for fictional patient "Aarav Sharma (Synthetic)".
   - Contains Within Range, Below Range (Hemoglobin), Above Range (Fasting Blood Glucose,
     Total Cholesterol, LDL Cholesterol, Triglycerides), and an intentional missing reference
     range row (High-Sensitivity CRP) to verify 'Unable to Determine' handling.

2. synthetic_followup_metabolic_panel_2026_10.pdf
   - Digital PDF follow-up report dated 2026-10-20 for fictional patient "Aarav Sharma (Synthetic)".
   - Shares matching canonical tests and units (Hemoglobin, Fasting Blood Glucose, Total Cholesterol,
     LDL, HDL, Triglycerides, Serum Creatinine) with the June 2026 report to demonstrate
     unit-verified Health Timeline comparison.

3. synthetic_thyroid_vitamin_scan_2026_11.png
   - Synthetic scanned-style PNG image dated 2026-11-05.
   - Demonstrates Pillow preprocessing + Tesseract OCR extraction.

To regenerate these files, run:
  python sample_reports/generate_samples.py
