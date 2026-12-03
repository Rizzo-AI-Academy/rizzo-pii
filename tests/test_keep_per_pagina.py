# -*- coding: utf-8 -*-
"""Ripristino PER PAGINA dei dati anonimizzati (PDF).

L'utente puo' lasciare in chiaro un valore in UNA pagina senza toccare le altre: il
nome della pagina 1 torna visibile, lo stesso nome nelle pagine 2 e 3 resta coperto.
Il `keep` e' un insieme di coppie (placeholder, pagina) e deve produrre lo STESSO
risultato in tutte le uscite: PDF, testo anonimizzato ("Copia per ChatGPT"),
dizionario e conteggi. Qui si verifica proprio quell'allineamento.

Il modello e' finto (entita' iniettate a mano sul testo del PDF sintetico), quindi
il test non dipende da cosa il modello predice oggi. Nomi sintetici.

Come test_tsv_anonymize.py importa `app.py`: se manca l'ambiente (modello, torch,
flask, fitz) il test si salta invece di fallire.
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
except (Exception, SystemExit):        # noqa: BLE001 - manca modello/torch/flask/fitz
    APP = None

PAGINE = [
    "Il signor Mario Rossi abita a Roma.",
    "Mario Rossi e Luigi Bianchi firmano il contratto.",
    "Allegato: Mario Rossi consegna la delega.",
]
NOMI = ("Mario Rossi", "Luigi Bianchi")
FULLNAME_1, FULLNAME_2 = "[FULLNAME_1]", "[FULLNAME_2]"   # Mario Rossi, Luigi Bianchi


def _pdf(pagine):
    doc = fitz.open()
    for t in pagine:
        doc.new_page(width=595, height=842).insert_text((60, 100), t, fontsize=12)
    out = doc.tobytes()
    doc.close()
    return out


def _entita_finte(text):
    """Una entita' FULLNAME per ogni occorrenza dei nomi: stesso formato di detect_model."""
    ents = []
    for nome in NOMI:
        for m in re.finditer(re.escape(nome), text):
            ents.append({"label": "FULLNAME", "start": m.start(), "end": m.end(),
                         "score": 0.99, "validated": False, "source": "modello"})
    return ents


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class RipristinoPerPagina(unittest.TestCase):

    def setUp(self):
        self.pdf = _pdf(PAGINE)
        spans = []
        with fitz.open(stream=self.pdf, filetype="pdf") as doc:
            self.text = pdf_text.collect_readable_text(doc, spans=spans).strip()
        lead = 0                                  # il testo estratto non ha spazi iniziali
        self.spans = [(a - lead, b - lead, p) for a, b, p in spans]
        p = patch.object(APP, "detect_model", lambda t: (_entita_finte(t), 1))
        p2 = patch.object(APP, "detect_regex", lambda t: [])
        p.start(), p2.start()
        self.addCleanup(p.stop)
        self.addCleanup(p2.stop)

    def _analizza(self, keep=()):
        return APP.analyze(self.text, None, True, spans=self.spans, keep=set(keep))

    def _pdf_censurato(self, res, keep=()):
        kp = {}
        for ph, pg in keep:
            kp.setdefault(pg, set()).add(ph)
        out, report = pdf_export.redact_pdf(self.pdf, res["mapping"], keep_pages=kp)
        with fitz.open(stream=out, filetype="pdf") as doc:
            testi = [p.get_text() for p in doc]
        return out, report, testi

    def test_senza_keep_tutto_coperto(self):
        res = self._analizza()
        self.assertEqual(res["n_entities"], 4)
        self.assertNotIn("Mario", res["anonymized_text"])
        _, report, testi = self._pdf_censurato(res)
        self.assertFalse(any("Mario" in t or "Luigi" in t for t in testi))
        self.assertEqual({o["page"] for o in res["occurrences"]}, {0, 1, 2})
        self.assertTrue(all(not b["clear"] for b in report["boxes"]))

    def test_chiaro_in_pagina_1_non_tocca_le_altre(self):
        keep = {(FULLNAME_1, 0)}
        res = self._analizza(keep)
        # testo: pagina 1 in chiaro, pagine 2 e 3 ancora coperte
        self.assertIn("Il signor Mario Rossi abita", res["anonymized_text"])
        self.assertEqual(res["anonymized_text"].count("Mario Rossi"), 1)
        self.assertEqual(res["anonymized_text"].count(FULLNAME_1), 2)
        # il placeholder serve ancora nelle altre pagine: resta nel dizionario
        self.assertEqual(res["mapping"][FULLNAME_1], "Mario Rossi")
        self.assertEqual(res["n_entities"], 3)
        # PDF: stesso risultato pagina per pagina
        _, report, testi = self._pdf_censurato(res, keep)
        self.assertIn("Mario Rossi", testi[0])
        self.assertNotIn("Mario", testi[1])
        self.assertNotIn("Mario", testi[2])
        self.assertNotIn("Luigi", testi[1])
        self.assertEqual(report["residual"], [])
        self.assertEqual(report["not_found"], [])
        clear = [b for b in report["boxes"] if b["clear"]]
        self.assertEqual([(b["p"], b["ph"]) for b in clear], [(0, FULLNAME_1)])

    def test_testo_e_pdf_coincidono_pagina_per_pagina(self):
        keep = {(FULLNAME_1, 1), (FULLNAME_2, 1)}
        res = self._analizza(keep)
        _, _, testi = self._pdf_censurato(res, keep)
        # una riga di testo per pagina (get_text chiude ogni pagina con un a-capo)
        righe_testo = [r for r in res["anonymized_text"].split("\n") if r.strip()]
        self.assertEqual(len(righe_testo), 3)
        for pagina, riga in enumerate(righe_testo):
            for nome in NOMI:
                self.assertEqual(nome in riga, nome in testi[pagina],
                                 f"pagina {pagina + 1}, {nome}")

    def test_numerazione_stabile_con_keep(self):
        base = self._analizza()
        con_keep = self._analizza({(FULLNAME_1, 0), (FULLNAME_1, 1), (FULLNAME_1, 2)})
        # Mario Rossi e' in chiaro ovunque: sparisce dal dizionario ma Luigi resta _2
        self.assertEqual(base["mapping"], {FULLNAME_1: "Mario Rossi", FULLNAME_2: "Luigi Bianchi"})
        self.assertEqual(con_keep["mapping"], {FULLNAME_2: "Luigi Bianchi"})
        self.assertEqual(con_keep["n_unique"], 1)

    def test_tutto_in_chiaro_non_lascia_voci(self):
        keep = {(o["ph"], o["page"]) for o in self._analizza()["occurrences"]}
        res = self._analizza(keep)
        self.assertEqual(res["mapping"], {})
        self.assertEqual(res["n_entities"], 0)
        self.assertEqual(res["anonymized_text"], self.text)

    def test_occurrences_segnala_le_pagine_in_chiaro(self):
        res = self._analizza({(FULLNAME_1, 2)})
        stato = {(o["page"], o["ph"]): o["clear"] for o in res["occurrences"]}
        self.assertTrue(stato[(2, FULLNAME_1)])
        self.assertFalse(stato[(0, FULLNAME_1)])
        self.assertFalse(stato[(1, FULLNAME_2)])

    def test_senza_pagine_il_keep_non_fa_niente(self):
        """Testo incollato (nessuna pagina): il keep viene ignorato, niente eccezioni."""
        res = APP.analyze(self.text, None, True, spans=None, keep={(FULLNAME_1, 0)})
        self.assertEqual(res["n_entities"], 4)
        self.assertIsNone(res["occurrences"])

    def test_compatibilita_senza_keep(self):
        """Chi non passa `keep` (API, versioni vecchie dell'UI) ottiene lo stesso risultato
        di prima: analyze e redact_pdf con keep assente == keep vuoto, tutto coperto."""
        senza = APP.analyze(self.text, None, True)
        con_vuoto = self._analizza()
        for k in ("anonymized_text", "mapping", "n_entities", "n_unique"):
            self.assertEqual(senza[k], con_vuoto[k], k)
        out_a, rep_a = pdf_export.redact_pdf(self.pdf, senza["mapping"])
        out_b, rep_b = pdf_export.redact_pdf(self.pdf, senza["mapping"], keep_pages={})
        for out in (out_a, out_b):
            with fitz.open(stream=out, filetype="pdf") as doc:
                self.assertFalse(any("Mario" in p.get_text() or "Luigi" in p.get_text()
                                     for p in doc))
        self.assertEqual(rep_a["residual"], [])
        self.assertEqual(rep_a["residual"], rep_b["residual"])
        self.assertEqual(len(rep_a["boxes"]), len(rep_b["boxes"]))
        self.assertTrue(all(not b["clear"] for b in rep_a["boxes"]))

    def test_pagina_di_un_segnalibro_non_e_ripristinabile(self):
        self.assertIsNone(APP._page_of([(0, 5, 0), (6, 10, None)], 7))
        self.assertIsNone(APP._page_of([(0, 5, 0)], 5))      # il "\n" fra i pezzi
        self.assertEqual(APP._page_of([(0, 5, 0), (6, 10, 1)], 6), 1)


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class CaselleSullaPagina(unittest.TestCase):
    """Le caselle che l'UI disegna sopra il PNG devono cadere sul riquadro viola,
    anche su pagine ruotate (le coordinate del testo sono quelle della pagina dritta)."""

    def _riquadro_viola_al_centro(self, rotazione):
        doc = fitz.open()
        pg = doc.new_page(width=595, height=842)
        pg.insert_text((100, 200), "Mario Rossi abita qui", fontsize=14)
        pg.set_rotation(rotazione)
        pdf = doc.tobytes()
        doc.close()
        out, rep = pdf_export.redact_pdf(pdf, {"[FULLNAME_1]": "Mario Rossi"})
        self.assertEqual(len(rep["boxes"]), 1)
        x0, y0, x1, y1 = rep["boxes"][0]["r"]
        with fitz.open(stream=out, filetype="pdf") as d:
            pix = d[0].get_pixmap(dpi=72, alpha=False)         # 1 pixel = 1 punto
            cx, cy = int((x0 + x1) / 2), int((y0 + y1) / 2)
            return pix.pixel(cx, cy)

    def test_caselle_coincidono_col_render(self):
        for rot in (0, 90, 180, 270):
            r, g, b = self._riquadro_viola_al_centro(rot)
            # viola del brand (124, 58, 158): il centro della casella e' il riquadro
            self.assertTrue(abs(r - 124) < 25 and abs(g - 58) < 25 and abs(b - 158) < 25,
                            f"rotazione {rot}: pixel {(r, g, b)}")


class ParametroKeep(unittest.TestCase):

    @unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
    def test_parse_keep(self):
        self.assertEqual(APP._parse_keep(None), set())
        self.assertEqual(APP._parse_keep('[["[CF_1]", 0], ["[CF_1]", 2]]'),
                         {("[CF_1]", 0), ("[CF_1]", 2)})
        self.assertEqual(APP._parse_keep([["[CF_1]", "3"]]), {("[CF_1]", 3)})
        with self.assertRaises(APP._ReqError):
            APP._parse_keep("non json")
        with self.assertRaises(APP._ReqError):
            APP._parse_keep('[["[CF_1]"]]')


if __name__ == "__main__":
    unittest.main()
