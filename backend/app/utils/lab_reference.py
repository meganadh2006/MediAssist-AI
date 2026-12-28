"""
Canonical laboratory test aliases, strict unit-equivalence normalization,
and non-diagnostic educational terminology definitions.

IMPORTANT: This module NEVER supplies or invents reference ranges for measurements
whose reference intervals are missing from an uploaded report.
"""

import re
from typing import Dict, Optional, Tuple


# Canonical test ID -> (Display Name, Educational Description, Typical Organ/Panel)
EDUCATIONAL_TEST_INFO: Dict[str, Tuple[str, str, str]] = {
    "hemoglobin": (
        "Hemoglobin (Hb)",
        "Hemoglobin is a protein inside red blood cells that carries oxygen from the lungs to tissues throughout the body.",
        "Complete Blood Count (CBC)",
    ),
    "rbc": (
        "Red Blood Cell Count (RBC)",
        "RBC count measures the number of oxygen-carrying red blood cells in a given volume of blood.",
        "Complete Blood Count (CBC)",
    ),
    "wbc": (
        "White Blood Cell Count (WBC)",
        "WBC count measures immune cells in the blood that help the body respond to infections and inflammation.",
        "Complete Blood Count (CBC)",
    ),
    "platelets": (
        "Platelet Count",
        "Platelets are tiny blood cell fragments that help blood clot properly to stop bleeding.",
        "Complete Blood Count (CBC)",
    ),
    "hematocrit": (
        "Hematocrit (HCT / PCV)",
        "Hematocrit indicates the proportion of total blood volume made up of red blood cells.",
        "Complete Blood Count (CBC)",
    ),
    "mcv": (
        "Mean Corpuscular Volume (MCV)",
        "MCV measures the average size of your red blood cells.",
        "Complete Blood Count (CBC)",
    ),
    "fasting_glucose": (
        "Fasting Blood Glucose",
        "Fasting glucose measures the level of sugar (glucose) in the blood after an overnight fast, reflecting baseline blood sugar regulation.",
        "Metabolic / Glycemic Panel",
    ),
    "random_glucose": (
        "Random Blood Glucose",
        "Random blood glucose measures blood sugar at any time of day regardless of recent meals.",
        "Metabolic / Glycemic Panel",
    ),
    "hba1c": (
        "Hemoglobin A1c (HbA1c)",
        "HbA1c reflects average blood sugar levels over roughly the preceding 2 to 3 months by measuring glucose attached to hemoglobin.",
        "Glycemic Panel",
    ),
    "total_cholesterol": (
        "Total Cholesterol",
        "Total cholesterol combines LDL, HDL, and a portion of triglycerides to give an overall measure of blood cholesterol.",
        "Lipid Profile",
    ),
    "ldl_cholesterol": (
        "LDL Cholesterol",
        "Low-density lipoprotein (LDL) carries cholesterol particles through the bloodstream and is commonly discussed in cardiovascular wellness checks.",
        "Lipid Profile",
    ),
    "hdl_cholesterol": (
        "HDL Cholesterol",
        "High-density lipoprotein (HDL) helps transport cholesterol away from tissues back toward the liver for processing.",
        "Lipid Profile",
    ),
    "triglycerides": (
        "Triglycerides",
        "Triglycerides are a common type of lipid (fat) circulating in the blood used by the body for energy storage.",
        "Lipid Profile",
    ),
    "vldl_cholesterol": (
        "VLDL Cholesterol",
        "Very-low-density lipoprotein (VLDL) primarily transports triglycerides through the bloodstream.",
        "Lipid Profile",
    ),
    "creatinine": (
        "Serum Creatinine",
        "Creatinine is a normal breakdown product of muscle metabolism filtered out by the kidneys, commonly checked when evaluating kidney filtration.",
        "Kidney Function (Renal Panel)",
    ),
    "bun": (
        "Blood Urea Nitrogen (BUN)",
        "BUN measures nitrogen from urea, a protein metabolism byproduct processed by the liver and cleared by the kidneys.",
        "Kidney Function (Renal Panel)",
    ),
    "egfr": (
        "Estimated GFR (eGFR)",
        "eGFR estimates how effectively the kidneys filter waste from blood using creatinine and demographic formulas.",
        "Kidney Function (Renal Panel)",
    ),
    "alt": (
        "Alanine Aminotransferase (ALT / SGPT)",
        "ALT is an enzyme predominantly found in liver cells; blood levels help clinicians assess liver cell health.",
        "Liver Function Panel",
    ),
    "ast": (
        "Aspartate Aminotransferase (AST / SGOT)",
        "AST is an enzyme present in the liver, heart, and muscles that is often evaluated alongside ALT.",
        "Liver Function Panel",
    ),
    "alkaline_phosphatase": (
        "Alkaline Phosphatase (ALP)",
        "ALP is an enzyme found primarily in the liver, bile ducts, and bones.",
        "Liver Function Panel",
    ),
    "total_bilirubin": (
        "Total Bilirubin",
        "Bilirubin is a yellowish pigment formed when old red blood cells are broken down and processed by the liver.",
        "Liver Function Panel",
    ),
    "tsh": (
        "Thyroid Stimulating Hormone (TSH)",
        "TSH is produced by the pituitary gland to regulate how much thyroid hormone the thyroid gland produces.",
        "Thyroid Panel",
    ),
    "free_t4": (
        "Free Thyroxine (Free T4)",
        "Free T4 measures the unbound, active form of thyroxine hormone circulating in the blood.",
        "Thyroid Panel",
    ),
    "vitamin_d": (
        "Vitamin D (25-Hydroxy)",
        "25-hydroxy vitamin D reflects the body's vitamin D stores, which play a role in bone mineralization and calcium balance.",
        "Vitamins & Micronutrients",
    ),
    "vitamin_b12": (
        "Vitamin B12",
        "Vitamin B12 is an essential nutrient supporting red blood cell formation and normal nervous system function.",
        "Vitamins & Micronutrients",
    ),
    "sodium": (
        "Serum Sodium",
        "Sodium is an electrolyte that helps regulate fluid balance, blood pressure, and nerve/muscle signaling.",
        "Electrolytes",
    ),
    "potassium": (
        "Serum Potassium",
        "Potassium is a vital electrolyte involved in heart rhythm, nerve signals, and muscle contraction.",
        "Electrolytes",
    ),
    "calcium": (
        "Serum Calcium",
        "Calcium is a mineral essential for bone strength, nerve signaling, muscle function, and blood clotting.",
        "Electrolytes & Minerals",
    ),
    "uric_acid": (
        "Serum Uric Acid",
        "Uric acid is produced when the body breaks down purines found in cells and certain foods.",
        "Metabolic Panel",
    ),
    "ferritin": (
        "Serum Ferritin",
        "Ferritin is a protein that stores iron inside cells, helping estimate total body iron reserves.",
        "Iron Studies",
    ),
}

ALIAS_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"\b(hba1c|glycated\s+hemoglobin|a1c|glycosylated\s+hemoglobin)\b", re.I), "hba1c"),
    (re.compile(r"\b(hemoglobin|haemoglobin|hb)\b", re.I), "hemoglobin"),
    (re.compile(r"\b(rbc|red\s+blood\s+cell|erythrocytes?)\b", re.I), "rbc"),
    (re.compile(r"\b(wbc|white\s+blood\s+cell|total\s+leukocyte|tlc|leukocytes?)\b", re.I), "wbc"),
    (re.compile(r"\b(platelets?|plt|thrombocytes?)\b", re.I), "platelets"),
    (re.compile(r"\b(hematocrit|haematocrit|hct|pcv)\b", re.I), "hematocrit"),
    (re.compile(r"\b(mcv|mean\s+corpuscular\s+volume)\b", re.I), "mcv"),
    (re.compile(r"\b(fasting\s+(?:blood\s+)?(?:glucose|sugar)|glucose\s+fasting|fbs)\b", re.I), "fasting_glucose"),
    (re.compile(r"\b(random\s+(?:blood\s+)?(?:glucose|sugar)|rbs)\b", re.I), "random_glucose"),
    (re.compile(r"\b(total\s+cholesterol|cholesterol[,\s]+total)\b", re.I), "total_cholesterol"),
    (re.compile(r"\b(ldl(?:\s*-?\s*c(?:holesterol)?)?|low\s+density\s+lipoprotein)\b", re.I), "ldl_cholesterol"),
    (re.compile(r"\b(hdl(?:\s*-?\s*c(?:holesterol)?)?|high\s+density\s+lipoprotein)\b", re.I), "hdl_cholesterol"),
    (re.compile(r"\b(vldl(?:\s*-?\s*c(?:holesterol)?)?)\b", re.I), "vldl_cholesterol"),
    (re.compile(r"\b(triglycerides?|tg)\b", re.I), "triglycerides"),
    (re.compile(r"\b(egfr|estimated\s+gfr)\b", re.I), "egfr"),
    (re.compile(r"\b(creatinine|serum\s+creatinine)\b", re.I), "creatinine"),
    (re.compile(r"\b(bun|blood\s+urea\s+nitrogen)\b", re.I), "bun"),
    (re.compile(r"\b(alt|sgpt|alanine\s+aminotransferase)\b", re.I), "alt"),
    (re.compile(r"\b(ast|sgot|aspartate\s+aminotransferase)\b", re.I), "ast"),
    (re.compile(r"\b(alkaline\s+phosphatase|alp)\b", re.I), "alkaline_phosphatase"),
    (re.compile(r"\b(total\s+bilirubin|bilirubin[,\s]+total)\b", re.I), "total_bilirubin"),
    (re.compile(r"\b(tsh|thyroid\s+stimulating\s+hormone)\b", re.I), "tsh"),
    (re.compile(r"\b(free\s*t4|ft4|thyroxine\s+free)\b", re.I), "free_t4"),
    (re.compile(r"\b(vitamin\s*d|25[\s-]*(?:oh|hydroxy)\s*vitamin\s*d)\b", re.I), "vitamin_d"),
    (re.compile(r"\b(vitamin\s*b\s*12|cobalamin)\b", re.I), "vitamin_b12"),
    (re.compile(r"\b(sodium|na\+?)\b", re.I), "sodium"),
    (re.compile(r"\b(potassium|k\+?)\b", re.I), "potassium"),
    (re.compile(r"\b(calcium|ca)\b", re.I), "calcium"),
    (re.compile(r"\b(uric\s+acid)\b", re.I), "uric_acid"),
    (re.compile(r"\b(ferritin)\b", re.I), "ferritin"),
)

UNIT_EQUIVALENCE = {
    "g/dl": "g/dL",
    "gm/dl": "g/dL",
    "gm%": "g/dL",
    "mg/dl": "mg/dL",
    "mmol/l": "mmol/L",
    "u/l": "U/L",
    "iu/l": "U/L",
    "uiu/ml": "mIU/L",
    "miu/l": "mIU/L",
    "miu/ml": "mIU/mL",
    "%": "%",
    "k/ul": "10^3/uL",
    "10^3/ul": "10^3/uL",
    "10^3/µl": "10^3/uL",
    "x10^3/ul": "10^3/uL",
    "thou/ul": "10^3/uL",
    "10^9/l": "10^3/uL",
    "m/ul": "10^6/uL",
    "10^6/ul": "10^6/uL",
    "10^6/µl": "10^6/uL",
    "mill/ul": "10^6/uL",
    "10^12/l": "10^6/uL",
    "fl": "fL",
    "pg": "pg",
    "ng/ml": "ng/mL",
    "ng/dl": "ng/dL",
    "pg/ml": "pg/mL",
    "meq/l": "mEq/L",
    "cells/cumm": "cells/uL",
    "/cumm": "cells/uL",
    "cells/ul": "cells/uL",
    "ml/min/1.73m2": "mL/min/1.73m2",
    "ml/min/1.73m^2": "mL/min/1.73m2",
}


def canonicalize_test_name(raw_name: str) -> str:
    """Return a canonical test identifier for timeline grouping and educational lookup."""
    text = (raw_name or "").strip()
    if not text:
        return "unknown"
    for pattern, canonical in ALIAS_PATTERNS:
        if pattern.search(text):
            return canonical
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug or "unknown"


def normalize_unit_for_comparison(raw_unit: Optional[str]) -> str:
    """Normalize equivalent unit spellings for safe historical comparisons."""
    if not raw_unit:
        return ""
    cleaned = re.sub(r"\s+", "", raw_unit.strip()).replace("µ", "u").replace("μ", "u")
    lower = cleaned.lower()
    return UNIT_EQUIVALENCE.get(lower, cleaned)


def get_educational_summary(test_name: str) -> Optional[Tuple[str, str, str]]:
    """Look up educational summary for a recognized laboratory test."""
    canonical = canonicalize_test_name(test_name)
    return EDUCATIONAL_TEST_INFO.get(canonical)
