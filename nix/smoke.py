# -*- coding: utf-8 -*-
"""Prova dal vivo dei comandi installati: smoke.py <scansione.pdf> <comando>...

Avvia ogni comando su una porta libera, aspetta /health e controlla che un testo e una
scansione escano senza i valori inseriti. Tutti i dati sono inventati.
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

TESTO = "Il sig. Mario Rossi, CF RSSMRA85M01H501Q, IBAN IT60X0542811101000000123456."
VALORI = ("Mario Rossi", "RSSMRA85M01H501Q", "IT60X0542811101000000123456")
VALORI_SCANSIONE = ("Mario Rossi", "RSSMRA85H12F839X", "giulia.bianchi@pec.studiobianchi.it")


def porta_libera():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def richiesta(url, dati=None, tipo="application/json"):
    req = urllib.request.Request(url, data=dati, headers={"Content-Type": tipo})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def aspetta(base, proc, secondi=180):
    fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        if proc.poll() is not None:
            sys.exit(f"il server e' uscito con codice {proc.returncode}")
        try:
            return json.loads(richiesta(base + "/health"))
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(0.5)
    sys.exit(f"nessuna risposta da /health dopo {secondi} s")


def multipart(corpo):
    confine = "----rizzo-pii-smoke"
    testa = (f'--{confine}\r\nContent-Disposition: form-data; name="file"; '
             'filename="scansione.pdf"\r\nContent-Type: application/pdf\r\n\r\n')
    return (testa.encode() + corpo + f"\r\n--{confine}--\r\n".encode(),
            f"multipart/form-data; boundary={confine}")


def prova_modello_mancante(comando):
    """Con un modello che non c'e' il server deve uscire, non restare su senza rispondere."""
    env = dict(os.environ, PII_MODEL_DIR="/nessuno", PII_PORT=str(porta_libera()))
    proc = subprocess.Popen([comando], env=env)
    try:
        assert proc.wait(timeout=60) != 0
    finally:
        proc.kill()
    print(f"OK {comando}: esce se il modello manca")


def leggi_ocr(base, pdf):
    """Testo di un PDF riletto dai pixel, ignorando il layer di testo (mode=force)."""
    return richiesta(base + "/ocr?mode=force", *multipart(pdf)).decode()


def prova(comando, scansione):
    porta = porta_libera()
    base = f"http://127.0.0.1:{porta}"
    env = dict(os.environ, PII_HOST="127.0.0.1", PII_PORT=str(porta))
    proc = subprocess.Popen([comando], env=env)
    try:
        stato = aspetta(base, proc)
        assert stato["backend"] == "onnx", stato
        assert stato["ocr"]["available"], stato
        assert stato["model"].startswith("rizzo-pii-"), stato

        esito = json.loads(richiesta(base + "/analyze", json.dumps({"text": TESTO}).encode()))
        for v in VALORI:
            assert v not in esito["anonymized_text"], f"{v!r} ancora in: {esito['anonymized_text']}"

        # L'OCR deve leggere i valori nell'originale e non trovarli piu' nel PDF prodotto.
        prima = leggi_ocr(base, scansione)
        dopo = leggi_ocr(base, richiesta(base + "/pdf", *multipart(scansione)))
        assert "FULLNAME" in dopo, f"nessun segnaposto nel PDF: {dopo}"
        for v in VALORI_SCANSIONE:
            assert v in prima, f"{v!r} non letto nella scansione di partenza: {prima}"
            assert v not in dopo, f"{v!r} ancora leggibile nel PDF: {dopo}"
        print(f"OK {comando}: testo e scansione")
    finally:
        proc.terminate()
        proc.wait(timeout=60)


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        pdf = f.read()
    for c in sys.argv[2:]:
        prova(c, pdf)
        prova_modello_mancante(c)
