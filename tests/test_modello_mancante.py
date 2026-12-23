# -*- coding: utf-8 -*-
"""Se il modello manca, l'errore deve nominare la cartella attesa (issue #144).

Senza nessuna cartella modello `app.py` stampava l'ultimo ripiego
(`models/pii_model_legacy`) invece di quella in cui il comando `hf download`
suggerito subito sotto mette i pesi.

`app.py` importa fitz e flask, che in CI non ci sono: qui si esegue il suo pezzo
VERO che sceglie MODEL_DIR, ritagliato dal file, in una repo finta usa e getta.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "src" / "app" / "app.py"


def scelta_del_modello():
    """Le righe di app.py da APP_MODEL_VERSION fino al controllo compreso."""
    src = APP.read_text(encoding="utf-8")
    pezzo = src[src.index("\nAPP_MODEL_VERSION = "):src.index("\nASSETS_DIR = ")]
    assert "modello non trovato" in pezzo, "il controllo non e' piu' li'"
    return "import os\nimport sys\nfrom pathlib import Path\n" + pezzo


class ModelloMancante(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()

    def avvia(self, versione=None, **extra):
        codice = scelta_del_modello()
        if versione is not None:
            riga = next(r for r in codice.splitlines() if r.startswith("APP_MODEL_VERSION = "))
            codice = codice.replace(riga, "APP_MODEL_VERSION = %r" % versione)
        script = self.repo / "src" / "app" / "_avvio.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(codice + "\nprint(MODEL_DIR)\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "PII_MODEL_DIR"}
        env.update(PYTHONIOENCODING="utf-8", **extra)
        return subprocess.run([sys.executable, str(script)], env=env, capture_output=True,
                              text=True, encoding="utf-8", timeout=30)

    def assert_manca(self, r, cartella):
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(r.stderr.splitlines()[0],
                         "ERRORE: modello non trovato in %s" % cartella)

    def test_nomina_la_cartella_della_versione_attesa(self):
        r = self.avvia()
        self.assert_manca(r, self.repo / "models" / "rizzo-pii-0.3B-v1.5.0")
        self.assertIn("--local-dir models/rizzo-pii-0.3B-v1.5.0", r.stderr)

    def test_senza_versione_fissata(self):
        r = self.avvia(versione="")
        self.assert_manca(r, self.repo / "models" / "rizzo-pii-0.3B-v1.5.0")

    def test_versione_data_come_percorso(self):
        r = self.avvia(versione="pesi/mio-modello")
        self.assert_manca(r, self.repo / "pesi" / "mio-modello")

    def test_pii_model_dir_resta_quella_indicata(self):
        r = self.avvia(PII_MODEL_DIR=str(self.repo / "altrove"))
        self.assert_manca(r, self.repo / "altrove")

    def test_i_ripieghi_esistenti_restano_validi(self):
        for nome in ("pii_model_legacy", "rizzo-pii-0.3B"):
            cartella = self.repo / "models" / nome
            cartella.mkdir(parents=True)
            r = self.avvia()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), str(cartella))


if __name__ == "__main__":
    unittest.main()
