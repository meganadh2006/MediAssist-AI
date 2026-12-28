"""
End-to-end backend API verification suite for MediAssist AI.
Tests digital PDF extraction (PyMuPDF), image OCR (Tesseract), deterministic parsing,
user verification, educational explanations, RAG chat with source citations,
timeline unit safety, consultation prep, and invalid upload rejection.
"""

import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = BACKEND_DIR.parent / "sample_reports"
sys.path.insert(0, str(BACKEND_DIR))


class MediAssistBackendE2ETest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls.tmp_dir.name)
        os.environ["DATABASE_URL"] = f"sqlite:///{(cls.tmp_path / 'test_mediassist.db').as_posix()}"
        os.environ["UPLOAD_DIR"] = str(cls.tmp_path / "uploads")
        os.environ["AI_PROVIDER"] = "none"

        from fastapi.testclient import TestClient
        from app.utils.config import get_settings
        get_settings.cache_clear()

        import main
        cls.client_cm = TestClient(main.app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)
        from app.database.session import engine
        engine.dispose()
        cls.tmp_dir.cleanup()

    def test_full_workflow(self):
        # 1. Health & Settings
        r_health = self.client.get("/api/health")
        self.assertEqual(r_health.status_code, 200)
        health = r_health.json()
        self.assertEqual(health["status"], "healthy")
        self.assertTrue(health["tesseract_available"])

        r_settings = self.client.get("/api/settings")
        self.assertEqual(r_settings.status_code, 200)
        self.assertFalse(r_settings.json()["ai_configured"])

        # 2. Invalid upload tests (wrong extension & spoofed PDF header)
        r_bad_ext = self.client.post(
            "/api/reports/upload",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
        self.assertEqual(r_bad_ext.status_code, 400)
        self.assertIn("Unsupported file type", r_bad_ext.json()["detail"])

        r_spoof_pdf = self.client.post(
            "/api/reports/upload",
            files={"file": ("fake.pdf", b"not a real pdf binary", "application/pdf")},
        )
        self.assertEqual(r_spoof_pdf.status_code, 400)
        self.assertIn("do not match", r_spoof_pdf.json()["detail"])

        # 3. Upload Digital PDF #1 (June 2026)
        pdf1_path = SAMPLE_DIR / "synthetic_cbc_lipid_panel_2026_06.pdf"
        with pdf1_path.open("rb") as f:
            r_up1 = self.client.post(
                "/api/reports/upload",
                files={"file": (pdf1_path.name, f.read(), "application/pdf")},
            )
        self.assertEqual(r_up1.status_code, 201, r_up1.text)
        rep1 = r_up1.json()
        self.assertEqual(rep1["report_date"], "2026-06-15")
        self.assertIn("PyMuPDF", rep1["extraction_method"])
        self.assertGreaterEqual(rep1["measurement_count"], 10)

        statuses_by_name = {m["canonical_name"]: m["status"] for m in rep1["measurements"]}
        self.assertEqual(statuses_by_name.get("hemoglobin"), "Below Range")
        self.assertEqual(statuses_by_name.get("fasting_glucose"), "Above Range")
        self.assertEqual(statuses_by_name.get("hdl_cholesterol"), "Within Range")
        # CRP has "Not Specified" reference range -> MUST be Unable to Determine
        crp_rows = [m for m in rep1["measurements"] if "crp" in m["test_name"].lower()]
        self.assertTrue(crp_rows, "CRP row should be extracted")
        self.assertEqual(crp_rows[0]["status"], "Unable to Determine")

        # 4. Controlled file preview works
        r_file = self.client.get(f"/api/reports/{rep1['id']}/file")
        self.assertEqual(r_file.status_code, 200)
        self.assertEqual(r_file.headers.get("x-content-type-options"), "nosniff")

        # 5. User Verification update
        verify_payload = {
            "report_date": rep1["report_date"],
            "measurements": [
                {
                    "id": m["id"],
                    "test_name": m["test_name"],
                    "reported_value": m["reported_value"],
                    "unit": m["unit"] or "",
                    "reference_range": m["reference_range"] or "",
                    "source_reference": m["source_reference"],
                    "is_verified": True,
                }
                for m in rep1["measurements"]
            ],
        }
        r_ver = self.client.put(f"/api/reports/{rep1['id']}/verify", json=verify_payload)
        self.assertEqual(r_ver.status_code, 200, r_ver.text)
        self.assertEqual(r_ver.json()["verified_count"], len(rep1["measurements"]))

        # 6. Explain My Report (English, disabled translation limitation, and token-protection check)
        r_exp_en = self.client.post(f"/api/reports/{rep1['id']}/explain", json={"language": "english"})
        self.assertEqual(r_exp_en.status_code, 200)
        exp_en = r_exp_en.json()
        self.assertFalse(exp_en["is_generative_ai"])
        self.assertIn("Extracted Report Facts", exp_en["explanation"])
        self.assertIn("Rule-Based Educational Mode", exp_en["explanation"])

        from app.utils.config import get_settings
        from app.services.translation_service import _protect_line, _restore_tokens

        settings = get_settings()
        prev_trans = settings.TRANSLATION_PROVIDER
        settings.TRANSLATION_PROVIDER = "none"
        try:
            r_exp_te = self.client.post(f"/api/reports/{rep1['id']}/explain", json={"language": "telugu"})
            self.assertEqual(r_exp_te.status_code, 200)
            exp_te = r_exp_te.json()
            self.assertFalse(exp_te["translation_available"])
            self.assertIn("disabled", (exp_te["translation_notice"] or "").lower())
        finally:
            settings.TRANSLATION_PROVIDER = prev_trans

        # Verify placeholder token protection keeps lab terms, numbers, units, and ranges intact
        sample_line = "Hemoglobin (Hb) (`12.1 g/dL`) is Below Range compared to (`13.0 - 17.0`)."
        protected, tmap = _protect_line(sample_line, ["Hemoglobin (Hb)", "12.1 g/dL", "13.0 - 17.0"])
        self.assertNotIn("Hemoglobin", protected)
        self.assertNotIn("12.1", protected)
        restored = _restore_tokens(protected.replace("is Below Range compared to", "పరిధి కంటే తక్కువగా ఉంది"), tmap)
        self.assertIn("Hemoglobin (Hb)", restored)
        self.assertIn("`12.1 g/dL`", restored)
        self.assertIn("`13.0 - 17.0`", restored)

        # 7. Upload Digital PDF #2 (October 2026)
        pdf2_path = SAMPLE_DIR / "synthetic_followup_metabolic_panel_2026_10.pdf"
        with pdf2_path.open("rb") as f:
            r_up2 = self.client.post(
                "/api/reports/upload",
                files={"file": (pdf2_path.name, f.read(), "application/pdf")},
            )
        self.assertEqual(r_up2.status_code, 201, r_up2.text)
        rep2 = r_up2.json()
        self.assertEqual(rep2["report_date"], "2026-10-20")

        # 8. Upload Scanned PNG Image (Tesseract OCR)
        png_path = SAMPLE_DIR / "synthetic_thyroid_vitamin_scan_2026_11.png"
        with png_path.open("rb") as f:
            r_up3 = self.client.post(
                "/api/reports/upload",
                files={"file": (png_path.name, f.read(), "image/png")},
            )
        self.assertEqual(r_up3.status_code, 201, r_up3.text)
        rep3 = r_up3.json()
        self.assertIn("Tesseract OCR", rep3["extraction_method"])
        self.assertGreaterEqual(rep3["measurement_count"], 3, f"OCR extracted rows: {rep3['measurements']}")

        # 9. Document-grounded RAG Chat & Source Citations
        r_chat1 = self.client.post(
            "/api/chat",
            json={"message": "Which values are outside the report's reference ranges?"},
        )
        self.assertEqual(r_chat1.status_code, 200)
        chat1 = r_chat1.json()
        self.assertTrue(len(chat1["sources"]) > 0)
        self.assertIn("Rule-Based", chat1["answer"])

        r_chat2 = self.client.post(
            "/api/chat",
            json={"message": "What information is available in my previous report?"},
        )
        self.assertEqual(r_chat2.status_code, 200)
        self.assertIn("2026-06-15", r_chat2.json()["answer"])

        r_chat_missing = self.client.post(
            "/api/chat",
            json={"message": "What does my knee MRI scan show?"},
        )
        self.assertEqual(r_chat_missing.status_code, 200)
        self.assertIn("could not find", r_chat_missing.json()["answer"].lower())

        # 10. Health Timeline & Unit-Verified Comparisons
        r_time = self.client.get("/api/timeline")
        self.assertEqual(r_time.status_code, 200)
        timeline = r_time.json()
        self.assertEqual(len(timeline["entries"]), 3)
        comparable_names = {c["canonical_name"] for c in timeline["comparisons"] if c["comparable"]}
        self.assertIn("hemoglobin", comparable_names)
        self.assertIn("ldl_cholesterol", comparable_names)

        # 11. Consultation Prep
        r_cons = self.client.post(
            "/api/consultation/questions",
            json={"report_id": rep1["id"], "focus_notes": "Checking cholesterol trend"},
        )
        self.assertEqual(r_cons.status_code, 200)
        cons = r_cons.json()
        self.assertGreaterEqual(len(cons["questions"]), 3)

        r_cons_put = self.client.put(
            f"/api/consultation/{rep1['id']}",
            json={"questions": cons["questions"] + ["Custom doctor question?"], "notes_text": "Ask about fasting window."},
        )
        self.assertEqual(r_cons_put.status_code, 200)
        self.assertEqual(r_cons_put.json()["notes_text"], "Ask about fasting window.")

        # 12. Dashboard Stats & Records Search + Delete
        r_dash = self.client.get("/api/dashboard/stats")
        self.assertEqual(r_dash.status_code, 200)
        self.assertEqual(r_dash.json()["total_reports"], 3)

        r_del = self.client.delete(f"/api/reports/{rep3['id']}")
        self.assertEqual(r_del.status_code, 200)
        self.assertEqual(self.client.get("/api/dashboard/stats").json()["total_reports"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
