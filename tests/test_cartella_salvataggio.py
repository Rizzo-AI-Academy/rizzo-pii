# -*- coding: utf-8 -*-
"""Cartella di salvataggio del PDF anonimizzato (Impostazioni) e salvataggio sul disco.

Copre: la preferenza `save_dir` (lettura, scrittura, validazione), la rotta
POST /doc/<id>/save (nessun percorso dalla richiesta, mai sovrascrivere, solo JSON) e
la rotta POST /pick-folder con la finestra di sistema simulata.

Come gli altri test dell'app importa `app.py` con un modello FINTO (niente torch, niente
pesi): bastano flask, pymupdf e numpy. Se manca l'ambiente il test si salta.
Le preferenze vanno in una cartella temporanea: non si tocca il prefs.json vero.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "app"))

import folder_picker  # noqa: E402
import server_config  # noqa: E402


def _carica_app():
    if "app" in sys.modules:
        return sys.modules["app"]
    import onnx_ner
    with tempfile.TemporaryDirectory() as vuota, \
            patch.dict(os.environ, {"PII_MODEL_DIR": vuota, "PII_BACKEND": "onnx"}), \
            patch.object(onnx_ner, "OnnxTokenClassifier",
                         return_value=MagicMock(return_value=[])):
        import app as pii_app
    return pii_app


try:
    APP = _carica_app()
    import fitz
except (Exception, SystemExit):        # noqa: BLE001 - manca flask/fitz/modello
    APP = None


def _pdf():
    doc = fitz.open()
    doc.new_page().insert_text((60, 100), "Documento di prova", fontsize=12)
    out = doc.tobytes()
    doc.close()
    return out


class PreferenzaSaveDir(unittest.TestCase):
    """server_config: nessun bisogno dell'app."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = patch.object(server_config, "config_dir", lambda: Path(self.tmp.name) / "cfg")
        p.start()
        self.addCleanup(p.stop)

    def test_parse(self):
        self.assertEqual(server_config.parse_save_dir(None), "")
        self.assertEqual(server_config.parse_save_dir("   "), "")
        self.assertEqual(server_config.parse_save_dir('"C:/Dati"'), str(Path("C:/Dati")))
        self.assertEqual(server_config.parse_save_dir("~/x"), str(Path("~/x").expanduser()))

    def test_check(self):
        ok, _ = server_config.check_save_dir(self.tmp.name)
        self.assertTrue(ok)
        ok, why = server_config.check_save_dir(str(Path(self.tmp.name) / "non-esiste"))
        self.assertFalse(ok)
        self.assertIn("non esiste", why)
        ok, why = server_config.check_save_dir("cartella/relativa")
        self.assertFalse(ok)
        self.assertIn("percorso completo", why)
        f = Path(self.tmp.name) / "file.txt"
        f.write_text("x")
        self.assertFalse(server_config.check_save_dir(str(f))[0])      # un file non e' una cartella

    def test_salva_e_rilegge(self):
        self.assertEqual(server_config.load_prefs()["save_dir"], "")   # default: non impostata
        server_config.save_prefs(save_dir=self.tmp.name)
        self.assertEqual(server_config.load_prefs()["save_dir"], str(Path(self.tmp.name)))
        server_config.save_prefs(ocr_mode="off")                       # altre chiavi: non la toccano
        self.assertEqual(server_config.load_prefs()["save_dir"], str(Path(self.tmp.name)))
        server_config.save_prefs(save_dir="")                          # "" = torna al default
        self.assertEqual(server_config.load_prefs()["save_dir"], "")


@unittest.skipIf(APP is None, "ambiente dell'app non disponibile")
class RotteSalvataggio(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cfg = Path(self.tmp.name) / "cfg"
        self.dest = Path(self.tmp.name) / "Documenti"
        self.dest.mkdir()
        p = patch.object(server_config, "config_dir", lambda: self.cfg)
        p.start()
        self.addCleanup(p.stop)
        self.c = APP.app.test_client()
        self.pdf = _pdf()
        self.doc_id, _ = APP._store_doc(self.pdf, "contratto.pdf", role="output")

    def _imposta(self, path):
        return self.c.post("/settings", json={"save_dir": str(path)})

    def test_settings_valida_la_cartella(self):
        r = self._imposta(self.dest / "non-esiste")
        self.assertEqual(r.status_code, 400)
        self.assertIn("non esiste", r.get_json()["error"])
        self.assertEqual(self.c.get("/settings").get_json()["save_dir"], "")   # niente scritto
        r = self._imposta(self.dest)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["save_dir"], str(self.dest))
        g = self.c.get("/settings").get_json()
        self.assertEqual(g["save_dir"], str(self.dest))
        self.assertIn("default_save_dir", g)
        self.assertIn("can_browse", g)
        r = self.c.post("/settings", json={"save_dir": ""})                    # azzera
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.get("/settings").get_json()["save_dir"], "")

    def test_salva_scrive_il_file_identico(self):
        self._imposta(self.dest)
        r = self.c.post(f"/doc/{self.doc_id}/save", json={})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        j = r.get_json()
        self.assertEqual(Path(j["path"]), self.dest / "contratto.pdf")
        self.assertEqual(j["folder"], str(self.dest))
        self.assertEqual((self.dest / "contratto.pdf").read_bytes(), self.pdf)

    def test_non_sovrascrive_mai(self):
        self._imposta(self.dest)
        (self.dest / "contratto.pdf").write_bytes(b"DEL-UTENTE")
        j = self.c.post(f"/doc/{self.doc_id}/save", json={}).get_json()
        self.assertEqual(j["filename"], "contratto (1).pdf")
        self.assertEqual((self.dest / "contratto.pdf").read_bytes(), b"DEL-UTENTE")
        # un altro documento con lo stesso nome: numero successivo
        altro, _ = APP._store_doc(self.pdf, "contratto.pdf", role="output")
        j2 = self.c.post(f"/doc/{altro}/save", json={}).get_json()
        self.assertEqual(j2["filename"], "contratto (2).pdf")

    def test_richiesta_ripetuta_non_crea_copie(self):
        """Il browser puo' rinviare la POST (o doppio clic): stesso documento = stesso file."""
        self._imposta(self.dest)
        j1 = self.c.post(f"/doc/{self.doc_id}/save", json={}).get_json()
        j2 = self.c.post(f"/doc/{self.doc_id}/save", json={}).get_json()
        self.assertEqual(j1["path"], j2["path"])
        self.assertEqual([p.name for p in self.dest.iterdir()], ["contratto.pdf"])
        # se l'utente l'ha cancellato, un nuovo clic lo riscrive
        (self.dest / "contratto.pdf").unlink()
        j3 = self.c.post(f"/doc/{self.doc_id}/save", json={}).get_json()
        self.assertEqual(j3["filename"], "contratto.pdf")
        self.assertTrue((self.dest / "contratto.pdf").exists())
        # se cambia la cartella, si salva nella nuova
        nuova = Path(self.tmp.name) / "Nuova"
        nuova.mkdir()
        self._imposta(nuova)
        j4 = self.c.post(f"/doc/{self.doc_id}/save", json={}).get_json()
        self.assertEqual(Path(j4["path"]), nuova / "contratto.pdf")

    def test_il_percorso_non_arriva_dalla_richiesta(self):
        """Anche se la richiesta ne porta uno, conta solo quello salvato nelle Impostazioni."""
        self._imposta(self.dest)
        altrove = Path(self.tmp.name) / "altrove"
        altrove.mkdir()
        r = self.c.post(f"/doc/{self.doc_id}/save",
                        json={"save_dir": str(altrove), "path": str(altrove / "x.pdf"),
                              "filename": "../../x.pdf"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(list(altrove.iterdir()), [])
        self.assertTrue((self.dest / "contratto.pdf").exists())

    def test_errori(self):
        # senza application/json: rifiutata (una pagina di un altro sito non puo' farla)
        self._imposta(self.dest)
        self.assertEqual(self.c.post(f"/doc/{self.doc_id}/save").status_code, 415)
        self.assertEqual(self.c.post(f"/doc/{self.doc_id}/save", data="x",
                                     content_type="text/plain").status_code, 415)
        self.assertEqual(list(self.dest.iterdir()), [])
        # documento inesistente
        self.assertEqual(self.c.post("/doc/nonce/save", json={}).status_code, 404)
        # documento caricato dall'utente (non l'output): non si salva
        src_id, _ = APP._store_doc(self.pdf, "originale.pdf", role="source")
        self.assertEqual(self.c.post(f"/doc/{src_id}/save", json={}).status_code, 404)
        # nessuna cartella impostata: 409, l'UI scarica come prima
        self.c.post("/settings", json={"save_dir": ""})
        self.assertEqual(self.c.post(f"/doc/{self.doc_id}/save", json={}).status_code, 409)
        # cartella sparita dopo averla impostata
        self._imposta(self.dest)
        self.dest.rmdir()
        r = self.c.post(f"/doc/{self.doc_id}/save", json={})
        self.assertEqual(r.status_code, 400)
        self.assertIn("non esiste", r.get_json()["error"])

    def test_download_di_sempre_invariato(self):
        r = self.c.get(f"/doc/{self.doc_id}/file.pdf")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, self.pdf)
        self.assertIn("attachment", r.headers["Content-Disposition"])

    def test_pick_folder(self):
        self.assertEqual(self.c.post("/pick-folder").status_code, 415)
        with patch.object(folder_picker, "available", return_value=False):
            self.assertEqual(self.c.post("/pick-folder", json={}).status_code, 501)
        with patch.object(folder_picker, "available", return_value=True), \
                patch.object(folder_picker, "pick_folder", return_value="/scelta/utente"):
            self.assertEqual(self.c.post("/pick-folder", json={}).get_json(),
                             {"path": "/scelta/utente"})
        with patch.object(folder_picker, "available", return_value=True), \
                patch.object(folder_picker, "pick_folder", side_effect=RuntimeError("boom")):
            self.assertEqual(self.c.post("/pick-folder", json={}).status_code, 500)


class FinestraDiSistema(unittest.TestCase):

    def test_senza_comandi_non_e_disponibile(self):
        with patch.object(folder_picker.shutil, "which", return_value=None), \
                patch.object(folder_picker.sys, "platform", "linux"):
            self.assertFalse(folder_picker.available())
            with self.assertRaises(RuntimeError):
                folder_picker.pick_folder()

    def _con_comando(self, risultato):
        return patch.multiple(folder_picker, _command=lambda: ["finto"]), \
            patch.object(folder_picker.subprocess, "run", return_value=risultato)

    def test_scelta_e_annulla(self):
        a, b = self._con_comando(subprocess.CompletedProcess([], 0, b"C:\\Dati\\Pdf\r\n", b""))
        with a, b:
            self.assertEqual(folder_picker.pick_folder(), "C:\\Dati\\Pdf")
        a, b = self._con_comando(subprocess.CompletedProcess([], 1, b"", b""))
        with a, b:
            self.assertEqual(folder_picker.pick_folder(), "")          # annullato: nessun errore
        a, b = self._con_comando(subprocess.CompletedProcess([], 0, b"", b""))
        with a, b:
            self.assertEqual(folder_picker.pick_folder(), "")          # PowerShell annullato

    def test_comando_che_non_parte(self):
        with patch.multiple(folder_picker, _command=lambda: ["finto"]), \
                patch.object(folder_picker.subprocess, "run", side_effect=OSError("no")):
            with self.assertRaises(RuntimeError):
                folder_picker.pick_folder()


if __name__ == "__main__":
    unittest.main()
