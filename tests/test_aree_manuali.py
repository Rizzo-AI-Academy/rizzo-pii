# -*- coding: utf-8 -*-
"""Aree scelte a mano e valori rimasti in chiaro (PDF).

- warn: i valori che l'avviso "rimasti in chiaro" conta (troppo corti per essere cercati)
  tornano con la loro posizione, cosi' l'UI li evidenzia in giallo;
- covers: l'utente copre UNA occorrenza (o un rettangolo) senza toccare le altre;
- resolve_area: dal rettangolo trascinato al testo che sta sotto, anche su pagine ruotate;
- analyze(manual=...): lo stesso intervento compare nel testo, nel dizionario e nel PDF.

Il modello e' finto (entita' iniettate a mano). Se manca l'ambiente il test si salta.
"""

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "app"))


def _carica_app():
    """Importa app con un modello FINTO (entita' iniettate a mano nei test): non servono
    ne' i pesi ne' torch ne' la cartella del modello, quindi gira anche in CI con la
    sola `pip install flask pymupdf numpy`. Se l'app e' gia' stata importata (da un altro
    test, magari col modello vero) si riusa quella."""
    if "app" in sys.modules:
        return sys.modules["app"]
    import onnx_ner
    envf = {"PII_MODEL_DIR": "", "PII_BACKEND": "onnx"}
    with tempfile.TemporaryDirectory() as vuota:
        envf["PII_MODEL_DIR"] = vuota
        with patch.dict(os.environ, envf), \
                patch.object(onnx_ner, "OnnxTokenClassifier",
                             return_value=MagicMock(return_value=[])):
            import app as pii_app
    return pii_app


try:
    APP = _carica_app()
    import fitz
    import pdf_export
    import pdf_text
except (Exception, SystemExit):            # noqa: BLE001
    APP = None


def _pdf(pagine, rotazione=0):
    doc = fitz.open()
    for t in pagine:
        pg = doc.new_page(width=595, height=842)
        pg.insert_text((60, 100), t, fontsize=12)
        if rotazione:
            pg.set_rotation(rotazione)
    out = doc.tobytes()
    doc.close()
    return out


def _testi(pdf):
    with fitz.open(stream=pdf, filetype="pdf") as d:
        return [p.get_text() for p in d]


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class ValoriInChiaro(unittest.TestCase):

    def test_valore_troppo_corto_torna_con_la_posizione(self):
        pdf = _pdf(["Via Roma 12 abita Mario Rossi"])
        out, rep = pdf_export.redact_pdf(
            pdf, {"[BUILDINGNUM_1]": "12", "[FULLNAME_1]": "Mario Rossi"})
        self.assertEqual(rep["skipped"], ["[BUILDINGNUM_1]"])
        self.assertEqual([w["ph"] for w in rep["warn"]], ["[BUILDINGNUM_1]"])
        with fitz.open(stream=pdf, filetype="pdf") as d:
            atteso = d[0].search_for("12")[0]
        x0, y0, x1, y1 = rep["warn"][0]["r"]
        r = fitz.Rect(x0, y0, x1, y1)
        self.assertTrue(r.intersects(atteso), (r, atteso))
        self.assertIn("12", _testi(out)[0])                    # resta in chiaro: lo decide l'utente

    def test_pagina_ruotata_la_casella_cade_sul_testo_visto(self):
        pdf = _pdf(["Via Roma 12 abita Mario Rossi"], rotazione=90)
        out, rep = pdf_export.redact_pdf(pdf, {"[BUILDINGNUM_1]": "12", "[FULLNAME_1]": "Mario Rossi"})
        with fitz.open(stream=pdf, filetype="pdf") as d:
            pg = d[0]
            atteso = (pg.search_for("12")[0] * pg.rotation_matrix).normalize()
        x0, y0, x1, y1 = rep["warn"][0]["r"]
        self.assertTrue(fitz.Rect(x0, y0, x1, y1).intersects(atteso))

    def test_se_lo_lasci_in_chiaro_apposta_non_e_un_avviso(self):
        pdf = _pdf(["Via Roma 12 abita Mario Rossi"])
        _, rep = pdf_export.redact_pdf(
            pdf, {"[BUILDINGNUM_1]": "12", "[FULLNAME_1]": "Mario Rossi"},
            keep_pages={0: {"[BUILDINGNUM_1]"}})
        self.assertEqual(rep["warn"], [])


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class AreeManuali(unittest.TestCase):

    def test_copre_solo_la_k_esima_occorrenza(self):
        pdf = _pdf(["Anna incontra Luca e poi Anna torna a casa"])
        out, rep = pdf_export.redact_pdf(
            pdf, {}, covers=[{"id": "m1", "p": 0, "label": "[MANUAL_1]", "v": "Anna", "k": 1}])
        t = _testi(out)[0]
        self.assertEqual(t.count("Anna"), 1)                   # la prima resta
        self.assertLess(t.index("Anna"), t.index("Luca"))      # ...e' proprio la prima, non la seconda
        self.assertEqual([b["m"] for b in rep["boxes"]], ["m1"])
        self.assertEqual(rep["occurrences"], 1)

    def test_rettangolo_senza_testo_si_copre_lo_stesso(self):
        pdf = _pdf(["Prima riga di testo"])
        out, rep = pdf_export.redact_pdf(
            pdf, {}, covers=[{"id": "m1", "p": 0, "label": "[AREA]", "r": [55, 85, 200, 105]}])
        self.assertNotIn("Prima", _testi(out)[0])
        self.assertEqual(rep["boxes"][0]["m"], "m1")

    def test_in_chiaro_per_pagina_vale_anche_per_le_aree(self):
        pdf = _pdf(["Anna e Luca", "Anna e Luca"])
        cov = [{"id": "a", "p": 0, "label": "[MANUAL_1]", "v": "Anna", "k": 0},
               {"id": "b", "p": 1, "label": "[MANUAL_1]", "v": "Anna", "k": 0}]
        out, rep = pdf_export.redact_pdf(pdf, {}, covers=cov, keep_pages={0: {"[MANUAL_1]"}})
        t = _testi(out)
        self.assertIn("Anna", t[0])
        self.assertNotIn("Anna", t[1])
        self.assertEqual({(b["m"], b["clear"]) for b in rep["boxes"]}, {("a", True), ("b", False)})

    def test_resolve_area_trova_testo_e_ordine(self):
        pdf = _pdf(["Anna incontra Luca e poi Anna torna a casa"])
        with fitz.open(stream=pdf, filetype="pdf") as d:
            seconda = d[0].search_for("Anna")[1]
        res = pdf_export.resolve_area(pdf, 0, [seconda.x0 - 1, seconda.y0, seconda.x1 + 1, seconda.y1])
        self.assertFalse(res["empty"])
        self.assertEqual((res["v"], res["k"]), ("Anna", 1))

    def test_resolve_area_estende_alla_parola_intera(self):
        pdf = _pdf(["Il signor Rossi abita qui"])
        with fitz.open(stream=pdf, filetype="pdf") as d:
            r = d[0].search_for("Rossi")[0]
        # solo meta' della parola
        res = pdf_export.resolve_area(pdf, 0, [r.x0 - 1, r.y0, (r.x0 + r.x1) / 2, r.y1])
        self.assertEqual(res["v"], "Rossi")

    def _area_di(self, pdf, pno, cosa, n=0):
        with fitz.open(stream=pdf, filetype="pdf") as d:
            r = d[pno].search_for(cosa)[n]
        return pdf_export.resolve_area(pdf, pno, [r.x0 - 1, r.y0, r.x1 + 1, r.y1])

    def test_all_elenca_le_occorrenze_su_piu_righe_e_pagine(self):
        pdf = _pdf(["Anna e Luca e Anna", "niente qui", "Anna di nuovo"])
        res = self._area_di(pdf, 2, "Anna")
        self.assertEqual((res["v"], res["k"]), ("Anna", 0))      # campi di sempre intatti
        self.assertEqual([(o["p"], o["k"]) for o in res["all"]], [(0, 0), (0, 1), (2, 0)])
        for o in res["all"]:
            self.assertEqual(len(o["r"]), 4)

    def test_all_con_una_sola_occorrenza(self):
        res = self._area_di(_pdf(["Il signor Verdi abita qui", "altra pagina"]), 0, "Verdi")
        self.assertEqual(len(res["all"]), 1)

    def test_all_vuoto_se_il_valore_e_troppo_corto(self):
        res = self._area_di(_pdf(["Il codice 7 e 7 ancora 7"]), 0, "7", 1)
        self.assertEqual(res["v"], "7")
        self.assertEqual(res["all"], [])

    def test_all_rispetta_i_confini_di_parola(self):
        res = self._area_di(_pdf(["Rossi e Rossini e Rossi"]), 0, "Rossi")
        self.assertEqual([o["k"] for o in res["all"]], [0, 1])   # Rossini non conta

    def test_all_con_gli_item_copre_ogni_occorrenza(self):
        """Gli item {p,v,k} costruiti da `all` fanno coprire davvero tutte le occorrenze."""
        pdf = _pdf(["Anna e Luca e Anna", "Anna di nuovo"])
        res = self._area_di(pdf, 0, "Anna")
        covers = [{"id": "m%d" % i, "p": o["p"], "v": "Anna", "k": o["k"], "label": "[MANUAL_1]"}
                  for i, o in enumerate(res["all"])]
        out, rep = pdf_export.redact_pdf(pdf, {}, covers=covers)
        for t in _testi(out):
            self.assertNotIn("Anna", t)
            self.assertIn("MANUAL", t)

    def test_all_pagina_ruotata_rettangoli_come_vista(self):
        pdf = _pdf(["Anna e Anna"], rotazione=90)
        with fitz.open(stream=pdf, filetype="pdf") as d:
            vista = d[0].search_for("Anna")[0] * d[0].rotation_matrix
        vista.normalize()
        res = pdf_export.resolve_area(pdf, 0, [vista.x0 - 1, vista.y0 - 1, vista.x1 + 1, vista.y1 + 1])
        self.assertEqual(len(res["all"]), 2)
        a = fitz.Rect(res["all"][0]["r"])
        self.assertTrue(abs(a.x0 - vista.x0) < 3 and abs(a.y0 - vista.y0) < 3)

    def _tabella(self):
        """Tre righe: etichetta a sinistra, un numero a destra (come una tabella)."""
        doc = fitz.open()
        pg = doc.new_page(width=595, height=842)
        for i, (nome, num) in enumerate([("Componente UR1", "0,05"), ("Componente UR2", "0,68"),
                                         ("Componente UR3", "2,73")]):
            pg.insert_text((60, 100 + 20 * i), nome, fontsize=12)
            pg.insert_text((480, 100 + 20 * i), num, fontsize=12)
        out = doc.tobytes()
        doc.close()
        return out

    def test_area_su_colonna_di_numeri_da_un_pezzo_per_numero(self):
        """Il rettangolo alto e stretto sulla colonna dei numeri NON copre le righe intere."""
        pdf = self._tabella()
        res = pdf_export.resolve_area(pdf, 0, [470, 85, 530, 145])
        self.assertFalse(res["empty"])
        self.assertEqual([p["v"] for p in res["parts"]], ["0,05", "0,68", "2,73"])
        for part in res["parts"]:
            x0, _y0, x1, _y1 = part["r"]
            self.assertGreaterEqual(x0, 470)            # solo il numero, mai l'etichetta
            self.assertLess(x1 - x0, 60)
        self.assertEqual(res["v"], "0,05")              # primo pezzo anche in alto

    def test_area_su_un_solo_numero_resta_un_pezzo(self):
        pdf = self._tabella()
        res = pdf_export.resolve_area(pdf, 0, [470, 105, 530, 120])
        self.assertEqual([p["v"] for p in res["parts"]], ["0,68"])

    def test_area_troppo_grande_chiede_un_rettangolo_piu_piccolo(self):
        doc = fitz.open()
        pg = doc.new_page(width=595, height=842)
        for i in range(pdf_export.MAX_AREA_PARTS + 5):
            pg.insert_text((60, 20 + 12 * i), "uno", fontsize=8)
            pg.insert_text((300, 20 + 12 * i), "due", fontsize=8)
        pdf = doc.tobytes()
        doc.close()
        with self.assertRaises(pdf_export.PdfError):
            pdf_export.resolve_area(pdf, 0, [0, 0, 595, 842])

    def test_resolve_area_vuota(self):
        pdf = _pdf(["Testo in alto"])
        res = pdf_export.resolve_area(pdf, 0, [300, 600, 400, 700])
        self.assertTrue(res["empty"])
        self.assertEqual(res["r"], [300.0, 600.0, 400.0, 700.0])

    def test_resolve_area_pagina_ruotata_poi_copertura(self):
        pdf = _pdf(["Il signor Rossi abita qui"], rotazione=90)
        with fitz.open(stream=pdf, filetype="pdf") as d:
            pg = d[0]
            vista = (pg.search_for("Rossi")[0] * pg.rotation_matrix).normalize()
        res = pdf_export.resolve_area(pdf, 0, [vista.x0 - 1, vista.y0 - 1, vista.x1 + 1, vista.y1 + 1])
        self.assertEqual(res["v"], "Rossi")
        out, rep = pdf_export.redact_pdf(
            pdf, {}, covers=[{"id": "m", "p": 0, "label": "[MANUAL_1]", "v": res["v"], "k": res["k"]}])
        self.assertNotIn("Rossi", _testi(out)[0])
        # la casella per l'UI coincide con quella calcolata sulla pagina vista
        b = fitz.Rect(*rep["boxes"][0]["r"])
        self.assertTrue(b.intersects(vista))

    def test_area_fuori_pagina(self):
        with self.assertRaises(pdf_export.PdfError):
            pdf_export.resolve_area(_pdf(["x"]), 5, [0, 0, 10, 10])


def _scansione(w=400, h=200):
    """PDF di una pagina con SOLO un'immagine chiara + finto risultato OCR (come in
    test_ocr_redazione). Serve un PyMuPDF con remove_rotation (>= 1.24): se manca si salta."""
    import numpy as np
    img = np.full((h * 2, w * 2, 3), 230, dtype=np.uint8)
    pix = fitz.Pixmap(fitz.csRGB, w * 2, h * 2, img.tobytes(), 0)
    doc = fitz.open()
    pg = doc.new_page(width=w, height=h)
    pg.insert_image(pg.rect, stream=pix.tobytes("png"))
    pdf = doc.tobytes()

    def riga(t, x0, y0, cw=10.0, hh=14.0):
        return {"text": t, "score": 0.99, "box": [x0, y0, x0 + len(t) * cw, y0 + hh],
                "chars": [[x0 + i * cw, y0, x0 + (i + 1) * cw, y0 + hh] for i in range(len(t))]}
    ocr = {0: {"page": 0, "dpi": 144, "angle": 0.0, "seals": [],
               "lines": [riga("Il sig. Mario Rossi abita al 12", 20, 30)]}}
    return pdf, ocr


def _viola(px, tol=60):
    r, g, b = px
    return abs(r - 124) + abs(g - 58) + abs(b - 158) < tol


@unittest.skipIf(APP is None or not hasattr(getattr(fitz, "Page", object), "remove_rotation"),
                 "serve PyMuPDF con remove_rotation")
class AreeSuScansione(unittest.TestCase):
    def setUp(self):
        self.pdf, self.ocr = _scansione()
        self.char = lambda i: 20 + i * 10 + 5          # centro del carattere i-esimo della riga

    def _pixel(self, out, x, y):
        with fitz.open(stream=out, filetype="pdf") as d:
            return d[0].get_pixmap(dpi=72).pixel(x, y)

    def test_occorrenza_scelta_a_mano_sui_pixel(self):
        out, rep = pdf_export.redact_pdf(
            self.pdf, {}, ocr_pages=self.ocr,
            covers=[{"id": "m", "p": 0, "label": "[MANUAL_1]", "v": "Rossi", "k": 0}])
        self.assertTrue(_viola(self._pixel(out, self.char(14), 31)))        # "Rossi" coperto
        self.assertFalse(_viola(self._pixel(out, self.char(2), 37)))        # "sig." no
        self.assertEqual([b["m"] for b in rep["boxes"]], ["m"])

    def test_rettangolo_sui_pixel(self):
        out, _ = pdf_export.redact_pdf(
            self.pdf, {}, ocr_pages=self.ocr,
            covers=[{"id": "m", "p": 0, "label": "[AREA]", "r": [200, 100, 300, 150]}])
        self.assertTrue(_viola(self._pixel(out, 205, 105)))

    def test_ripristino_per_pagina_anche_sulle_scansioni(self):
        out, rep = pdf_export.redact_pdf(self.pdf, {"[FULLNAME_1]": "Mario Rossi"}, ocr_pages=self.ocr,
                                         keep_pages={0: {"[FULLNAME_1]"}})
        self.assertFalse(_viola(self._pixel(out, self.char(12), 31)))       # lasciato in chiaro
        self.assertEqual([(b["ph"], b["clear"]) for b in rep["boxes"]], [("[FULLNAME_1]", True)])

    def test_resolve_area_su_scansione(self):
        res = pdf_export.resolve_area(self.pdf, 0, [20 + 14 * 10 + 1, 28, 20 + 19 * 10 - 1, 46], self.ocr[0])
        self.assertEqual(res["v"], "Rossi")

    def test_valore_corto_giallo_sulla_scansione(self):
        out, rep = pdf_export.redact_pdf(self.pdf, {"[FULLNAME_1]": "Mario Rossi", "[BUILDINGNUM_1]": "12"},
                                         ocr_pages=self.ocr)
        self.assertEqual([w["ph"] for w in rep["warn"]], ["[BUILDINGNUM_1]"])
        x0, _, x1, _ = rep["warn"][0]["r"]
        self.assertTrue(x0 >= 20 + 29 * 10 - 1 and x1 <= 20 + 31 * 10 + 1, rep["warn"])


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class AnalizzaConAreeManuali(unittest.TestCase):
    PAGINE = ["Il signor Mario Rossi abita a Roma.", "Allegato: Luigi Bianchi e Mario Rossi.",
              "Anna scrive ad Anna."]

    def setUp(self):
        self.pdf = _pdf(self.PAGINE)
        spans = []
        with fitz.open(stream=self.pdf, filetype="pdf") as doc:
            self.text = pdf_text.collect_readable_text(doc, spans=spans).strip()
        self.spans = spans
        p = patch.object(APP, "detect_model", lambda t: ([], 1))
        p2 = patch.object(APP, "detect_regex", lambda t: [])
        p.start(), p2.start()
        self.addCleanup(p.stop)
        self.addCleanup(p2.stop)

    def test_area_con_testo_entra_in_testo_dizionario_e_pdf(self):
        man = [{"id": "m1", "p": 2, "v": "Anna", "k": 1}]
        res = APP.analyze(self.text, None, True, spans=self.spans, manual=man)
        self.assertEqual(res["anonymized_text"].count("[MANUAL_1]"), 1)
        self.assertEqual(res["anonymized_text"].count("Anna"), 1)    # solo la seconda e' coperta
        self.assertEqual(res["mapping"], {"[MANUAL_1]": "Anna"})
        self.assertEqual(res["manual_unresolved"], [])
        ph_of = APP._manual_ph(man)
        out, _ = pdf_export.redact_pdf(
            self.pdf, {}, covers=[{"id": "m1", "p": 2, "label": ph_of["m1"], "v": "Anna", "k": 1}])
        pag = _testi(out)[2]
        self.assertEqual(pag.count("Anna"), 1)

    def test_stesso_testo_stesso_placeholder_e_numerazione_nell_ordine(self):
        man = [{"id": "a", "p": 0, "v": "Rossi", "k": 0}, {"id": "b", "p": 1, "v": "Bianchi", "k": 0},
               {"id": "c", "p": 1, "v": "rossi", "k": 0}]
        self.assertEqual(APP._manual_ph(man), {"a": "[MANUAL_1]", "b": "[MANUAL_2]", "c": "[MANUAL_1]"})

    def test_occorrenza_inesistente_viene_segnalata(self):
        man = [{"id": "x", "p": 0, "v": "Rossi", "k": 5}]
        res = APP.analyze(self.text, None, True, spans=self.spans, manual=man)
        self.assertEqual(res["manual_unresolved"], ["x"])
        self.assertEqual(res["mapping"], {})

    def test_ripristino_per_pagina_vale_anche_per_le_aree(self):
        man = [{"id": "m1", "p": 2, "v": "Anna", "k": 0}, {"id": "m2", "p": 2, "v": "Anna", "k": 1}]
        res = APP.analyze(self.text, None, True, spans=self.spans, manual=man,
                          keep={("[MANUAL_1]", 2)})
        self.assertEqual(res["anonymized_text"].count("Anna"), 2)
        self.assertEqual(res["mapping"], {})

    def test_area_vince_sul_modello_quando_si_sovrappongono(self):
        mod = lambda t: ([{"label": "FULLNAME", "start": t.index("Mario"), "end": t.index("Mario") + 11,
                           "score": 0.99, "validated": False, "source": "modello"}], 1)
        with patch.object(APP, "detect_model", mod):
            res = APP.analyze(self.text, None, True, spans=self.spans,
                              manual=[{"id": "m", "p": 0, "v": "Rossi", "k": 0}])
        self.assertIn("[MANUAL_1]", res["anonymized_text"])
        # niente avanzi: "Mario" (parte del dato del modello) non resta in chiaro
        self.assertTrue(res["anonymized_text"].startswith("Il signor [MANUAL_1] abita"))
        self.assertEqual(res["mapping"]["[MANUAL_1]"], "Mario Rossi")
        self.assertEqual(res["manual_final"]["m"]["v"], "Mario Rossi")

    def test_unione_riportata_al_pdf_copre_tutto_l_intervallo(self):
        mod = lambda t: ([{"label": "FULLNAME", "start": t.index("Mario"), "end": t.index("Mario") + 11,
                           "score": 0.99, "validated": False, "source": "modello"}], 1)
        with patch.object(APP, "detect_model", mod):
            res = APP.analyze(self.text, None, True, spans=self.spans,
                              manual=[{"id": "m", "p": 0, "v": "Rossi", "k": 0}])
        fin = res["manual_final"]["m"]
        out, _ = pdf_export.redact_pdf(
            self.pdf, {}, covers=[{"id": "m", "p": 0, "label": "[MANUAL_1]", "v": fin["v"], "k": fin["k"]}])
        self.assertNotIn("Mario", _testi(out)[0])
        self.assertNotIn("Rossi", _testi(out)[0])

    def test_parse_manual(self):
        ok = APP._parse_manual('[{"id":"a","p":1,"v":"Anna","k":2,"r":[1,2,3,4]}]')
        self.assertEqual(ok[0]["k"], 2)
        self.assertEqual(APP._parse_manual(None), [])
        for brutto in ('non json', '[{"p":1}]', '[{"id":"a","p":-1,"v":"x"}]',
                       '[{"id":"a","p":0}]', '[{"id":"a","p":0,"r":[1,2]}]'):
            with self.assertRaises(APP._ReqError):
                APP._parse_manual(brutto)


if __name__ == "__main__":
    unittest.main()
