# -*- coding: utf-8 -*-
"""Finestra di scelta cartella del sistema operativo, aperta dal server locale.

Serve alle Impostazioni ("Cartella di salvataggio" -> Sfoglia): la pagina web non puo'
conoscere il percorso vero di una cartella scelta dall'utente, ma il server gira sulla
stessa macchina e puo' aprire la finestra nativa.

Nessun input dell'utente finisce nel comando: i comandi sono fissi. Nessuna dipendenza
nuova: PowerShell su Windows, osascript su macOS, zenity o kdialog su Linux (se ci
sono). Dove non c'e' niente di questo (Docker, server senza schermo) `available()` e'
False e l'interfaccia nasconde il pulsante: resta il campo da scrivere a mano.
"""

import shutil
import subprocess
import sys

TIMEOUT_S = 300        # la finestra resta aperta finche' l'utente non sceglie (o annulla)

_WIN_SCRIPT = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "Add-Type -AssemblyName System.Windows.Forms;"
    "$o=New-Object System.Windows.Forms.Form;$o.TopMost=$true;"       # in primo piano, non dietro l'app
    "$f=New-Object System.Windows.Forms.FolderBrowserDialog;"
    "$f.ShowNewFolderButton=$true;"
    "if($f.ShowDialog($o) -eq 'OK'){[Console]::Out.Write($f.SelectedPath)}"
)


def _command():
    """Comando da lanciare per la piattaforma corrente, o None se non ce n'e'."""
    if sys.platform == "win32":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        return [ps, "-NoProfile", "-NonInteractive", "-STA", "-Command", _WIN_SCRIPT] if ps else None
    if sys.platform == "darwin":
        return ["osascript", "-e", "POSIX path of (choose folder)"] if shutil.which("osascript") else None
    if shutil.which("zenity"):
        return ["zenity", "--file-selection", "--directory"]
    if shutil.which("kdialog"):
        return ["kdialog", "--getexistingdirectory", "."]
    return None


def available() -> bool:
    return _command() is not None


def pick_folder() -> str:
    """Apre la finestra e ritorna il percorso scelto ('' se l'utente annulla).
    Alza RuntimeError se non c'e' modo di aprirla o se il comando fallisce."""
    cmd = _command()
    if cmd is None:
        raise RuntimeError("Su questo computer non posso aprire la finestra di scelta cartella.")
    kw = {}
    if sys.platform == "win32":
        kw["creationflags"] = 0x08000000          # CREATE_NO_WINDOW: niente console che lampeggia
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT_S, **kw)
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"Finestra di scelta cartella non riuscita: {e}") from e
    out = r.stdout.decode("utf-8", "replace").strip()
    if r.returncode != 0 and not out:             # annullare = codice != 0 e nessun output (zenity/osascript)
        return ""
    return out
