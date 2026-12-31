# -*- coding: utf-8 -*-
"""ONNX Runtime deve partire con la telemetria spenta.

Dalla 1.29 le build ufficiali la inviano a Microsoft di default. ORT_DISABLE_TELEMETRY=1
vale solo se c'e' gia' quando onnxruntime si inizializza: qui un onnxruntime finto annota
il valore al momento dell'import. Solo libreria standard, quindi gira anche in CI.
"""

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "src" / "app"

PROVA = """
import importlib.abc, importlib.machinery, os, sys
from unittest.mock import MagicMock

for nome in ("numpy", "yaml", "tokenizers"):
    sys.modules[nome] = MagicMock()

class Finto(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, nome, path, target=None):
        if nome == "onnxruntime":
            return importlib.machinery.ModuleSpec(nome, self)
    def create_module(self, spec):
        return None
    def exec_module(self, modulo):
        print("telemetria:", os.environ.get("ORT_DISABLE_TELEMETRY"))
        raise SystemExit(0)

sys.meta_path.insert(0, Finto())
sys.path.insert(0, sys.argv[1])
"""


def _valore_all_import(codice, cartella=APP, **env):
    pulito = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    r = subprocess.run([sys.executable, "-c", PROVA + codice, str(cartella)],
                       env={**pulito, **env}, capture_output=True, text=True, timeout=60)
    return r.stdout.strip() or r.stderr


class Telemetria(unittest.TestCase):
    def test_modello_pii(self):
        self.assertEqual(
            _valore_all_import("import onnx_ner; onnx_ner.OnnxTokenClassifier('x')"),
            "telemetria: 1")

    def test_ocr(self):
        # common.py da solo: docmd/__init__.py importa anche opencv
        self.assertEqual(_valore_all_import("import common", APP / "docmd"), "telemetria: 1")

    def test_scelta_esplicita_rispettata(self):
        self.assertEqual(
            _valore_all_import("import common", APP / "docmd", ORT_DISABLE_TELEMETRY="0"),
            "telemetria: 0")


if __name__ == "__main__":
    unittest.main()
