# -*- coding: utf-8 -*-
"""Regressione issue #180: dati leggibili nel PDF anonimizzato con `residual` vuoto.

Richiede PyMuPDF: senza, i test vengono saltati (la CI gira sulla sola libreria
standard). Nessun modello e nessun OCR. I valori sono SINTETICI.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "app"))

try:
    import fitz
    import ocr
    import pdf_export
except ImportError:
    fitz = None

NOME, CF, MAIL = "Mario Rossi", "RSSMRA80A01H501U", "mario.rossi@example.it"
MAPPA = {"[FULLNAME_1]": NOME, "[EMAIL_1]": MAIL}


def _documento():
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 80), f"Paziente: {NOME}", fontsize=11)
    return doc, page


def _menu(page, tipo, valore):
    w = fitz.Widget()
    w.field_name, w.rect = "assistito", fitz.Rect(50, 120, 250, 160)
    w.field_type, w.choice_values, w.field_value = tipo, [NOME, "Altro"], valore
    page.add_widget(w)


def _redatto(doc):
    out, report = pdf_export.redact_pdf(doc.tobytes(), MAPPA)
    return fitz.open(stream=out, filetype="pdf"), report


def _grezzo(doc):
    """Oggetti e stream decompressi: quello che resta nel file, visibile o no."""
    return doc.tobytes(expand=255)


@unittest.skipIf(fitz is None, "PyMuPDF non installato")
class ResiduiPdf(unittest.TestCase):
    def test_allegato_in_un_commento(self):
        doc, page = _documento()
        page.add_file_annot((300, 300), f"{NOME} {CF}".encode(), "originale.txt")
        out, report = _redatto(doc)
        self.assertEqual(list(out[0].annots()), [])
        self.assertEqual(report["embedded"], 1)
        self.assertNotIn(CF.encode(), _grezzo(out))

    def test_chiavi_libere_nei_metadati(self):
        doc, _ = _documento()
        doc.set_metadata({"author": NOME})
        info = int(doc.xref_get_key(-1, "Info")[1].split()[0])
        doc.xref_set_key(info, "Cliente", fitz.get_pdf_str(NOME))
        out, _ = _redatto(doc)
        self.assertNotIn(NOME.encode(), _grezzo(out))
        self.assertEqual(out.metadata["producer"], "rizzo-pii")

    def test_voci_di_menu(self):
        for tipo in (fitz.PDF_WIDGET_TYPE_LISTBOX, fitz.PDF_WIDGET_TYPE_COMBOBOX):
            for valore in (NOME, "Altro"):
                with self.subTest(tipo=tipo, valore=valore):
                    doc, page = _documento()
                    _menu(page, tipo, valore)
                    out, report = _redatto(doc)
                    voci = next(iter(out[0].widgets())).choice_values
                    self.assertEqual(list(voci), ["[FULLNAME_1]", "Altro"])
                    self.assertEqual(report["residual"], [])

    def test_link_con_un_valore(self):
        doc, page = _documento()
        for y, uri in ((300, f"mailto:{MAIL}"),
                       (330, "https://crm.example.it/?m=mario.rossi%40example.it"),
                       (360, "https://www.example.org/aiuto")):
            page.insert_link({"kind": fitz.LINK_URI, "uri": uri,
                              "from": fitz.Rect(50, y, 250, y + 15)})
        out, report = _redatto(doc)
        self.assertEqual([ln["uri"] for ln in out[0].get_links()],
                         ["https://www.example.org/aiuto"])
        self.assertEqual(report["links"], 2)

    def test_dati_xfa(self):
        doc, page = _documento()
        _menu(page, fitz.PDF_WIDGET_TYPE_COMBOBOX, "Altro")
        x = doc.get_new_xref()
        doc.update_object(x, "<<>>")
        doc.update_stream(x, f"<cf>{CF}</cf>".encode())
        root = doc.pdf_catalog()
        kind, val = doc.xref_get_key(root, "AcroForm")
        dove = (int(val.split()[0]), "XFA") if kind == "xref" else (root, "AcroForm/XFA")
        doc.xref_set_key(*dove, f"[(datasets) {x} 0 R]")
        out, _ = _redatto(doc)
        self.assertNotIn(CF.encode(), _grezzo(out))

    def test_valore_predefinito_e_descrizione_di_un_campo(self):
        doc, page = _documento()
        w = fitz.Widget()
        w.field_name, w.rect = "assistito", fitz.Rect(50, 120, 250, 140)
        w.field_type, w.field_value = fitz.PDF_WIDGET_TYPE_TEXT, NOME
        page.add_widget(w)
        xref = next(iter(page.widgets())).xref
        for key in ("DV", "TU"):
            doc.xref_set_key(xref, key, fitz.get_pdf_str(f"Assistito: {NOME}"))
        out, report = _redatto(doc)
        self.assertNotIn(NOME.encode(), _grezzo(out))
        self.assertEqual(report["residual"], [])

    def test_file_associato_al_documento(self):
        """PDF/A-3: lo stesso allegato e' nell'elenco dei nomi e in /AF."""
        for elenco in (True, False):
            with self.subTest(elenco=elenco):
                doc, _ = _documento()
                file, spec = doc.get_new_xref(), doc.get_new_xref()
                doc.update_object(file, "<</Type/EmbeddedFile>>")
                doc.update_stream(file, f"<cf>{CF}</cf>".encode())
                doc.update_object(spec, f"<</Type/Filespec/F(fattura.xml)/Desc({NOME})"
                                        f"/EF<</F {file} 0 R>>>>")
                root = doc.pdf_catalog()
                doc.xref_set_key(root, "AF", f"[{spec} 0 R]")
                if elenco:
                    doc.xref_set_key(root, "Names",
                                     f"<</EmbeddedFiles<</Names[(fattura.xml) {spec} 0 R]>>>>")
                out, report = _redatto(doc)
                self.assertNotIn(CF.encode(), _grezzo(out))
                self.assertNotIn(NOME.encode(), _grezzo(out))
                self.assertEqual(report["embedded"], 1)

    def test_firma_digitale(self):
        """Certificato (/Contents), nome del firmatario e stampiglia visibile."""
        doc, page = _documento()
        firma, stampiglia, campo = (doc.get_new_xref() for _ in range(3))
        cert = f"CN={NOME}, SERIALNUMBER=TINIT-{CF}".encode().hex()
        doc.update_object(firma, "<</Type/Sig/Filter/Adobe.PPKLite/ByteRange[0 1 2 3]"
                                 f"/Name({NOME})/Contents<{cert}>>>")
        doc.update_object(stampiglia, "<</Type/XObject/Subtype/Form/BBox[0 0 300 20]>>")
        doc.update_stream(stampiglia, f"% Firmato da {NOME}".encode())
        doc.update_object(campo, "<</Type/Annot/Subtype/Widget/FT/Sig/T(Firma1)/F 4"
                                 f"/Rect[50 20 350 40]/V {firma} 0 R/AP<</N {stampiglia} 0 R>>>>")
        doc.xref_set_key(page.xref, "Annots", f"[{campo} 0 R]")
        doc.xref_set_key(doc.pdf_catalog(), "AcroForm",
                         f"<</Fields[{campo} 0 R]/SigFlags 3>>")
        out, report = _redatto(fitz.open(stream=doc.tobytes(), filetype="pdf"))
        grezzo = _grezzo(out)
        self.assertNotIn(NOME.encode(), grezzo)
        self.assertNotIn(cert.encode(), grezzo.lower())
        self.assertEqual(report["signatures"], 1)


@unittest.skipIf(fitz is None, "PyMuPDF non installato")
class ScansioneConPocoTesto(unittest.TestCase):
    """page_needs_ocr: conta dove sta il documento, non solo se c'e' del testo."""

    BANNER = "Firmato digitalmente da MARIO ROSSI - Emesso da CA di prova - Serial 1234"

    def _scansione(self):
        orig, _ = _documento()
        png = orig[0].get_pixmap(dpi=100).tobytes("png")
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        page.insert_image(page.rect, stream=png)
        return doc, page

    def test_banner_della_firma(self):
        for punto, rot in (((40, 830), 0), ((40, 18), 0), ((18, 700), 90)):
            with self.subTest(punto=punto):
                _doc, page = self._scansione()
                page.insert_text(punto, self.BANNER, fontsize=7, rotate=rot)
                self.assertTrue(ocr.page_needs_ocr(page))

    def test_scansione_gia_ricercabile(self):
        _doc, page = self._scansione()
        page.insert_text((50, 80), f"Paziente: {NOME}, nato a Roma", render_mode=3)
        self.assertFalse(ocr.page_needs_ocr(page))

    def test_testo_normale_con_una_foto(self):
        doc, page = self._scansione()
        for i in range(30):
            page.insert_text((50, 60 + i * 25), "Relazione tecnica dell'intervento eseguito "
                             "sul lato nord del fabbricato.", fontsize=11)
        self.assertFalse(ocr.page_needs_ocr(page))


if __name__ == "__main__":
    unittest.main()
