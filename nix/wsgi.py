# -*- coding: utf-8 -*-
"""Punto di ingresso di gunicorn per rizzo-pii-server.

Se il modello manca, app.py esce con sys.exit(2). Gunicorn lo scambia per un worker
caduto e ne avvia un altro, senza fine. Un'eccezione, invece, ferma il server: chi lo
gestisce (systemd, per esempio) vede il guasto.
"""

try:
    from app import app  # noqa: F401
except SystemExit as e:
    raise RuntimeError(f"app.py si e' fermata all'avvio (codice {e.code})") from e
