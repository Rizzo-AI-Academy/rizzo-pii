#!/usr/bin/env python3
"""Test per la redazione interattiva: banner senza tag (no_label_phs), voci
manuali (manual_phs), mapping vuoto consentito (allow_empty) e overlay di
redazioni + parole cliccabili su PDF nativi, scansioni OCR e PDF da testo."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "app"))

try:
    import fitz
    import numpy as np
    import pdf_export
except Exception:  # pragma: no cover
    fitz = np = pdf_export = None


def _native_pdf(lines):
    doc = fitz.open()
    page = doc.new_page(width=500, height=300)
    y = 50
    for ln in lines:
        page.insert_text((40, y), ln, fontname="helv", fontsize=12)
        y += 24
    return doc.tobytes()


def _scanned_pdf(w=400, h=200):
    img = np.full((h * 2, w * 2, 3), 240, dtype=np.uint8)
    pix = fitz.Pixmap(fitz.csRGB, w * 2, h * 2, img.tobytes(), 0)
    doc = fitz.open()
    page = doc.new_page(width=w, height=h)
    page.insert_image(page.rect, stream=pix.tobytes("png"))
    return doc.tobytes()


def _ocr_line(text, x0, y0, char_w=9.0, h=14.0):
    chars = [[x0 + i * char_w, y0, x0 + (i + 1) * char_w, y0 + h] for i in range(len(text))]
    return {"text": text, "score": 0.99, "box": [x0, y0, x0 + len(text) * char_w, y0 + h],
            "chars": chars}


@unittest.skipIf(pdf_export is None, "fitz/numpy non installati")
class RedazioneInterattiva(unittest.TestCase):
    def test_native_overlays_e_banner_senza_tag(self):
        pdf = _native_pdf(["Il contratto di Mario Rossi vale 45 giorni a Milano."])
        out, rep = pdf_export.redact_pdf(
            pdf,
            {"[FULLNAME_1]": "Mario Rossi", "[ANON_1]": "Milano"},
            no_label_phs={"[ANON_1]"},
        )
        self.assertEqual(rep["occurrences"], 2)
        self.assertEqual(rep["residual"], [])
        self.assertEqual(len(rep["overlays"]), 1)
        ov = rep["overlays"][0]
        phs = {r["ph"] for r in ov["redactions"]}
        self.assertEqual(phs, {"[FULLNAME_1]", "[ANON_1]"})
        anon_r = [r for r in ov["redactions"] if r["ph"] == "[ANON_1]"][0]
        self.assertTrue(anon_r["no_label"])
        words = [w["t"] for w in ov["words"]]
        self.assertIn("contratto", words)
        self.assertNotIn("Mario", words)
        self.assertNotIn("Rossi", words)
        self.assertNotIn("Milano.", words)
        # nel PDF risultante compare [FULLNAME_1] ma NON [ANON_1] (banner senza tag)
        txt = fitz.open(stream=out, filetype="pdf")[0].get_text()
        self.assertIn("[FULLNAME_1]", txt)
        self.assertNotIn("[ANON_1]", txt)
        self.assertNotIn("Milano", txt)
        self.assertNotIn("Mario Rossi", txt)

    def test_manual_phs_copre_valori_corti(self):
        pdf = _native_pdf(["Scadenza in 45 giorni."])
        # automatico: "45" viene saltato da _too_noisy
        _, rep_auto = pdf_export.redact_pdf(pdf, {"[AGE_1]": "45"})
        self.assertIn("[AGE_1]", rep_auto["skipped"])
        self.assertEqual(rep_auto["occurrences"], 0)
        # manuale: "45" viene redatto
        out, rep_man = pdf_export.redact_pdf(
            pdf, {"[ANON_1]": "45"}, no_label_phs={"[ANON_1]"}, manual_phs={"[ANON_1]"}
        )
        self.assertEqual(rep_man["skipped"], [])
        self.assertEqual(rep_man["occurrences"], 1)
        self.assertNotIn("45", fitz.open(stream=out, filetype="pdf")[0].get_text())

    def test_allow_empty_restituisce_parole_cliccabili(self):
        pdf = _native_pdf(["Testo completamente in chiaro."])
        out, rep = pdf_export.redact_pdf(pdf, {}, allow_empty=True)
        self.assertEqual(rep["occurrences"], 0)
        self.assertEqual(rep["overlays"][0]["redactions"], [])
        words = [w["t"] for w in rep["overlays"][0]["words"]]
        self.assertIn("Testo", words)
        self.assertIn("completamente", words)
        self.assertIn("Testo", fitz.open(stream=out, filetype="pdf")[0].get_text())

    def test_ocr_overlays_e_banner_senza_tag(self):
        pdf = _scanned_pdf()
        ocr = {0: {"page": 0, "dpi": 144, "angle": 0.0, "seals": [],
                   "lines": [_ocr_line("Cliente Mario Rossi residente a Torino", 20, 40)]}}
        out, rep = pdf_export.redact_pdf(
            pdf,
            {"[FULLNAME_1]": "Mario Rossi", "[ANON_1]": "Torino"},
            ocr_pages=ocr,
            no_label_phs={"[ANON_1]"},
        )
        self.assertEqual(rep["occurrences"], 2)
        ov = rep["overlays"][0]
        self.assertEqual({r["ph"] for r in ov["redactions"]}, {"[FULLNAME_1]", "[ANON_1]"})
        words = [w["t"] for w in ov["words"]]
        self.assertIn("Cliente", words)
        self.assertIn("residente", words)
        self.assertNotIn("Torino", words)
        txt = fitz.open(stream=out, filetype="pdf")[0].get_text()
        self.assertIn("[FULLNAME_1]", txt)
        self.assertNotIn("[ANON_1]", txt)

    def test_text_to_pdf_con_overlays_e_senza_tag(self):
        out, overlays = pdf_export.text_to_pdf(
            "Il Sig. [FULLNAME_1] vive a [ANON_1] oggi.",
            return_overlays=True,
            ph_meta={
                "[FULLNAME_1]": {"value": "Mario Rossi", "no_label": False},
                "[ANON_1]": {"value": "Milano", "no_label": True},
            },
        )
        self.assertEqual(len(overlays), 1)
        ov = overlays[0]
        self.assertEqual([r["ph"] for r in ov["redactions"]], ["[FULLNAME_1]", "[ANON_1]"])
        self.assertFalse(ov["redactions"][0]["no_label"])
        self.assertTrue(ov["redactions"][1]["no_label"])
        words = [w["t"] for w in ov["words"]]
        self.assertIn("Sig.", words)
        self.assertIn("vive", words)
        txt = fitz.open(stream=out, filetype="pdf")[0].get_text()
        self.assertIn("[FULLNAME_1]", txt)
        self.assertNotIn("[ANON_1]", txt)


if __name__ == "__main__":
    unittest.main()
