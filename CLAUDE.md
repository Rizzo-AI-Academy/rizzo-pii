# CLAUDE.md

Guida per Claude Code (claude.ai/code) quando lavora in questa repo. Panoramica e struttura
delle cartelle in **[README.md](README.md)**. Documenti di dettaglio:
**[docs/TASSONOMIA_TAG.md](docs/TASSONOMIA_TAG.md)** (i 22 tag),
**[docs/DATASET.md](docs/DATASET.md)** (composizione completa di train/validation) e
**[docs/TRAINING.md](docs/TRAINING.md)** (unione dei due dataset HF, accortezze sui tag,
iperparametri).

## Cos'è questo progetto

Pipeline per addestrare un modello **mmBERT** (`jhu-clsp/mmBERT-base`) a fare **token
classification di PII**, con focus su **testi legali italiani** (atti, contratti, sentenze)
ma con training **multilingue**. Obiettivo finale: anonimizzare documenti **in locale**
prima di mandarli a LLM closed (anonymize → placeholder + dizionario reversibile locale →
API → ricostruzione), per studi legali / compliance GDPR.

Scelta di mmBERT (encoder multilingue, architettura ModernBERT, context nativa 8192) e non
ModernBERT vanilla perché quest'ultimo è quasi solo inglese.

## Ambiente — vincoli critici e non ovvi

GPU **RTX 5060 Ti (Blackwell, sm_120)** su Windows; Python in `D:\programmi\python`.
Questi punti fanno fallire tutto se ignorati:

- **torch DEVE essere build cu128**: `torch 2.11.0+cu128` (da `https://download.pytorch.org/whl/cu128`).
  Le build cpu/cu121 non supportano sm_120 → `torch.cuda.is_available()` False o crash.
- **torchvision/torchaudio vanno disinstallati** se a versioni vecchie: rompono l'import di
  transformers con `operator torchvision::nms does not exist`. Non servono qui.
- **accelerate ≥ 1.14** (transformers 4.57 chiama `unwrap_model(keep_torch_compile=...)`).
- Windows: nel Trainer **`dataloader_num_workers=0`** (altrimenti `RuntimeError ... bootstrapping`).
- **seqeval non si compila** (bug setuptools_scm) → metriche entity-level (P/R/F1) calcolate
  a mano dentro gli script, nessuna dipendenza.
- Dipendenze extra installate: **`wandb`** (tracking) e **`python-dotenv`** (legge `.env`).
- **Log da PowerShell**: redirezioni `>` e `Tee-Object` scrivono **UTF-16** → leggerli con
  `Get-Content`/`python`, NON con lo strumento Read. Gli script forzano `sys.stdout` UTF-8.

## Mappa della repo

Struttura completa in [README.md](README.md). In breve: codice in `src/`, dati in `dataset/`,
modelli in `models/<versione>/`, artefatti dei run in `experiments/<run>/`, doc in `docs/`.
**I path negli script sono assoluti (risolti da `__file__`): girano da qualsiasi CWD.**

**Pipeline dati — `src/data_pipeline/` (ordine di esecuzione):**
- `llm_template_bank.py` — Gemini scrive documenti legali con soli segnaposto `{SLOT}` →
  `dataset/synthetic/legal_templates.json` (72 template). Guard scarta i template con nomi inline.
- `generate_synthetic_pii.py` — inietta nei template dati con **checksum validi** (CF/PIVA/IBAN)
  → `dataset/synthetic/synthetic_pii_it_200k.jsonl` (`tokens` + `bio_labels`).
- `augment_real_pii.py` — inietta entità sintetiche in **frasi reali** Ai4Privacy (it) in posizioni
  variabili → `dataset/synthetic/synthetic_pii_it_realaug.jsonl`. Spezza il legame template/posizione.
- `prepare_deepmount.py` — rimappa `DeepMount00/pii-masking-ita` (56 tipi Faker IT) sui 22 tag →
  `dataset/processed/deepmount_pii_it_{train,test}.jsonl`.
- `build_validation.py` — **unica validation reale** → `dataset/validation/validation_real.jsonl`.
- `build_subset.py` — subset stratificati (multilingua + tag) per smoke test →
  `dataset/subsets/{train_subset_10k,val_subset_5k}.jsonl`.

**Training — `src/training/`:**
- `train_pii.py` — fonde tutte le fonti, addestra, salva il modello, plotta la loss, stampa
  metriche train/val, logga su **W&B** (run `rizzo-pii:0.3B-v{VERSION}`). **Modello versionato**:
  ogni run grande salva in `models/rizzo-pii-0.3B-v{VERSION}/` (storico, niente sovrascrittura;
  `MODEL_VERSION` in cima al file o `--version`; storia in `models/registry.json`). Vedi "Parametri".
- `export_onnx.py` — esporta il modello in **ONNX fp32 (nessuna quantizzazione)** →
  `models/<versione>/onnx/model.onnx` + `model.onnx_data` (pesi separati = mmap, RAM ~mezza) e
  **verifica** contro la pipeline HF (logits + entità su 300 frasi di validation; exit 1 se divergono).
  Va rilanciato per ogni nuova versione prima di buildare il sidecar.
- `test_pii.py` — inferenza CLI sul modello salvato (entità + testo anonimizzato). Risolve in automatico
  l'**ultima** versione `rizzo-pii-0.3B-v*` (fallback al vecchio non versionato → legacy; override `PII_MODEL_DIR`).

**Utility / ispezione (read-only) — `src/inspect/`:**
- `validate_checksums.py` — ricalcola i checksum CF/IBAN/PIVA; **blueprint della rete regex+checksum**
  da affiancare al modello in produzione.
- `inspect_ai4privacy.py` (conteggi lingue/tag), `inspect_lengths.py` (lunghezze), `inspect_no_iban.py`.

**App di anonimizzazione locale — `src/app/` (+ packaging in `docs/BUILD.md`):**
- `server_config.py` — **configurazione host/porta** (+ `prefs.json` con tag esclusi e stato del
  dizionario) condivisa tra tutti gli entry point e con Tauri.
  Catena di precedenza: **CLI `--host`/`--port` > env `PII_HOST`/`PII_PORT` > `config.json` > default
  `127.0.0.1:5005`**. Il config.json è in `%LOCALAPPDATA%\rizzo-pii\` (Windows) /
  `~/.local/share/rizzo-pii/` (Linux) / `~/Library/Application Support/rizzo-pii/` (macOS), lo
  stesso file letto/scritto da Tauri (lib.rs). Include `port_available()` (pre-bind check) e il
  codice di uscita `EXIT_PORT_CONFLICT = 76`: i 3 entry point escono con 76 se la porta è occupata
  **prima di caricare il modello** (evita secondi sprecati). Tauri riconosce il codice 76 e mostra
  il form di configurazione nello splash screen.
- `app.py` — server Flask (la **UI** sta in `ui/index.html`, servita cosi' com'e', riletta a ogni
  richiesta in sviluppo): testo, PDF, **scansioni e immagini** (OCR) o file `.md`/`.txt`, chunking con overlap, offset
  globali + dedup. Anonimizzazione **reversibile** (ogni PII → `[FULLNAME_1]`/`[IBAN_1]`… +
  dizionario locale; tab "Ripristina"). Affianca al modello una **rete regex/checksum** (EMAIL/
  TELEFONO/IBAN/CF/PIVA/carta/importo/targa/**URL**; IBAN/CF/PIVA/carta validati con checksum, che ha
  priorità sul modello). `URL` è un **23° tag solo-regex**: il modello non lo conosce; matcha schema,
  `www.` e domini nudi solo su una **lista chiusa di TLD** (senza, `p.iva`/`S.r.l.` diventerebbero
  domini). `APP_VERSION`. Endpoint: `GET /health` (readiness senza inference, 200/503, + stato OCR),
  `POST /analyze`, `POST /pdf`, `POST /preview`, `POST /pdf/preview`, **`POST /ocr`**,
  `GET /doc/<id>/page/<n>.png`, `GET /doc/<id>/file.pdf`, `GET/POST /settings` (alias storico `/tags`),
  `GET/POST /config`, `GET /port-check`; CLI `--host`/`--port`/`--exclude-tags`/`--no-mapping`.
  Le sorgenti di una richiesta passano da `_read_source()`: file caricato (campo `file`/`pdf`) **oppure
  `doc_id`** di un documento gia' caricato con `/preview` (niente secondo upload; `410` + `code:
  doc_gone` se e' scaduto dalla LRU, l'UI lo ricarica da sola). Le immagini diventano subito un PDF
  (`ocr.image_to_pdf`, una pagina per fotogramma) e da li' seguono la strada dei PDF scansionati.
- **OCR delle scansioni** — `ocr.py` + `docmd/` (copia adattata della pipeline docmd: PaddleOCR in
  ONNX, solo CPU, onnxruntime + opencv + pyclipper + pyyaml, niente Paddle/torch).
  `ocr.ocr_pdf(pdf, mode, preset)`: `mode` = `auto` (solo pagine con < 20 caratteri alfanumerici nel
  layer di testo) | `force` (tutte) | `off`; `preset` = `fast` | `balanced` | `accurate`. Risultati in
  **cache LRU in memoria per hash del file**: `/preview` (che NON fa OCR, dice solo `ocr.needed`),
  `/ocr`, `/analyze`, `/pdf` sullo stesso file pagano l'OCR una volta. Per ogni pagina: testo
  Markdown + righe con **box per carattere** (dai passi temporali CTC, `docmd/text._char_spans`) gia'
  in punti PDF della pagina originale (matrice affine che annulla anche il raddrizzamento). Il testo
  OCR entra nell'analisi al posto del layer vuoto (`pdf_text.collect_readable_text(page_text=...)`).
  Nel PDF censurato le pagine OCR si redigono **sui pixel** (`pdf_export._redact_scanned_page`: stesso
  matcher dei PDF testuali, pixel sovrascritti, contenuto originale rimosso, pagina rimessa come JPEG
  coperto + placeholder come testo vero; timbri coperti se `ocr_redact_seals`). `POST /ocr`: file o
  `doc_id`, `mode`/`preset`/`pages`, `lines=1|boxes`, `stream=1` (NDJSON per l'avanzamento nell'UI).
  Pipeline configurata per l'anonimizzazione: legge anche intestazioni, pie' di pagina, timbri e
  loghi (`keep_page_furniture`, `read_figure_text`); ramo formule disattivato (modello non
  impacchettato). Modelli: `PII_OCR_MODELS` > `_MEIPASS/ocr_models` > `models/ocr/`, procurati con
  `scripts/fetch_ocr_models.py` (ufficiali da HF; PP-DocLayout-M non ha ONNX ufficiale → `--from-dir`
  o repo `rizzoaiacademy/rizzo-ocr`, altrimenti ripiego sul layout L). Prova senza scanner:
  `src/app/make_scanned_pdf.py`. Test: `tests/test_ocr_redazione.py`.
- **Anteprima del PDF a video, prima e dopo** — le due colonne mostrano il documento *renderizzato*,
  non solo il testo. A sinistra, appena si carica un PDF: `POST /preview` lo tiene in memoria e
  ritorna testo + numero di pagine, e la card offre due viste (**Pagine** default, **Testo**).
  A destra, dopo l'anonimizzazione, una **terza vista** accanto ad Anteprima/Testo: **PDF censurato**,
  cioè lo stesso documento redatto con i placeholder al posto delle PII.
  Il render è **server-side con PyMuPDF** (`page.get_pixmap` → PNG per pagina): dentro Tauri non c'è
  un viewer PDF affidabile (WebView2/WKWebView) e l'app è offline, quindi niente pdf.js da CDN.
  Le pagine sono **pigre** (`loading=lazy`) e messe in cache: un PDF di 200 pagine non costa 200 render.
  I documenti stanno in una **LRU in memoria** (`_DOCS`, `MAX_DOCS=6`) e **mai su disco**: valgono
  quanto il documento stesso e muoiono col processo.
  `POST /pdf/preview` fa lo stesso lavoro di `/pdf` ma lascia il binario nello store e ritorna
  `{doc_id, n_pages, residual, skipped}`: l'anteprima a destra e il bottone "Scarica PDF" usano
  **la stessa copia**, quindi guardare il PDF e poi scaricarlo costa **una sola** anonimizzazione
  (il download passa da `/doc/<id>/file.pdf`). `/pdf` resta invariato per chi usa l'API.
- **Ripristino per pagina (PDF)** — nella vista "PDF censurato" ogni riquadro viola e' cliccabile
  (clic, o trascina un rettangolo su un'area libera) e c'e' una lista "pagina per pagina" nella
  card del dizionario: un dato torna in chiaro **solo in quella pagina**. Unita' = coppia
  `(placeholder, pagina 0-based)`; param **`keep`** (JSON `[[ph, pagina], ...]`) di `/analyze` e
  `/pdf/preview`. `analyze(spans=, keep=)` (spans da `pdf_text.collect_readable_text(spans=)`)
  tiene la numerazione dei placeholder stabile, scrive in chiaro le entita' ripristinate e toglie
  dal dizionario solo i placeholder non piu' usati; `redact_pdf(keep_pages=)` salta quei valori in
  quelle pagine e ritorna `boxes` per l'UI. L'UI genera analisi, testo, dizionario e PDF sempre da
  `APPLIED` (ultima selezione applicata col bottone "Applica"), cosi' tutte le uscite coincidono;
  copia/download sono bloccati finche' ci sono modifiche non applicate. Test: `tests/test_keep_per_pagina.py`
  (modello finto: bastano flask, pymupdf, numpy; in CI gira nel job `unittest-app`).
- **Aree a mano e valori in chiaro (PDF)** — (1) `redact_pdf` ritorna `report["warn"]` = dove, nell'output,
  restano leggibili i valori dell'avviso "rimasti in chiaro" (`residual` + `skipped`, i troppo corti):
  l'UI li evidenzia in giallo (`.kw`); un clic li copre. (2) Trascinando su testo NON coperto l'UI chiama
  `POST /pdf/area` (`resolve_area`: parola intera sotto il rettangolo + n. d'ordine `k` dell'occorrenza
  nella pagina, o `empty`) e chiede conferma. Param **`manual`** (JSON `[{id,p,v,k,r,ph?}]`) di `/analyze` e
  `/pdf/preview`: `analyze(manual=)` crea entita' `MANUAL` (`[MANUAL_n]`, sorgente "manuale", vince sul
  modello; se tocca un dato riconosciuto si prende l'unione) sulla k-esima occorrenza di `v` nella pagina;
  `redact_pdf(covers=)` copre SOLO quella zona (testo: `loose_pattern` + k; area senza testo o giallo:
  rettangolo; scansioni: sui pixel). I `[MANUAL_n]` NON vanno in `mapping` passato a `redact_pdf` (si
  cercherebbero in tutto il PDF). Stato UI: `MAN`/`APPMAN`, nella stessa cronologia Indietro/Avanti di `KEEP`.
  Maiusc+trascina = copre solo l'area disegnata (senza, un trascinamento che tocca un riquadro prende i
  riquadri). Test: `tests/test_aree_manuali.py` (le prove su scansione servono PyMuPDF >= 1.24).
- **Preferenze di anonimizzazione** → `prefs.json` nella config dir (`EXCLUDED_TAGS`,
  `MAPPING_ENABLED`, `OCR_MODE`, `OCR_PRESET`, `OCR_REDACT_SEALS`; env `PII_OCR`, `PII_OCR_PRESET`). File **separato da `config.json`** perché Tauri riscrive quest'ultimo per
  intero quando si cambia porta dallo splash. Precedenza: campo nella richiesta > CLI > env > file.
- **UI**: divisorio trascinabile fra Documento e Risultato (`#splitter`, `--wl/--wr`, parte sempre
  al centro: la posizione non si salva), pulsante per aprire il Risultato a tutto schermo (`.card.big`, Esc chiude).
- **Guida rapida**: pulsante `?` (`#helpBtn`) accanto alle Impostazioni: legenda dei colori del PDF
  censurato e scorciatoie; testi in `T.it.help` / `T.en.help` (aggiornarli se cambiano colori o gesti).
- **Cartella di salvataggio** (Impostazioni → Salvataggio): pref `save_dir` in `prefs.json` ("" = comportamento di sempre, download del browser/Tauri). Se impostata, "PDF anonimizzato" fa `POST /doc/<id>/save` e il **server** scrive il file lì. Regole: il percorso viene SOLO da `prefs.json`, mai dalla richiesta; la rotta vuole `application/json` (415 altrimenti: forza il preflight CORS, una pagina di un altro sito non può chiamarla); un file esistente non si sovrascrive mai (`nome (1).pdf`, apertura `xb`); la richiesta ripetuta per lo stesso documento riconferma lo stesso file (il browser può rinviare una POST). Se il salvataggio fallisce, l'UI ricade sul download normale e lo dice. `folder_picker.py` apre la finestra di sistema (`POST /pick-folder`: PowerShell/osascript/zenity/kdialog, comandi fissi); se non c'è, il pulsante Sfoglia sparisce. Con server remoto/Docker salva sul server, non sul PC di chi guarda. La conferma è un velo sfocato con spunta animata sul riquadro Risultato (`#dlok`, `showDlOk()`, 1,8 s, non blocca i clic, rispetta `prefers-reduced-motion`) che dice «PDF salvato» + percorso o «Download avviato» + nome file; il toast resta solo per l'avviso dei valori rimasti in chiaro e per la ricaduta sul download normale.
- **Tag disattivabili**: i tag deselezionati vengono rilevati ma **non** sostituiti (restano in
  chiaro) — serve a confrontare gli importi o a tenere età/sesso in un caso clinico. Env
  `PII_EXCLUDE_TAGS`, campo `exclude_tags`. UI: icona 🏷️ nell'header → legenda dei 23 tag con
  toggle. La legenda (descrizioni IT/EN + esempi) vive in `TAGS` in cima a `app.py`.
- **Dizionario reversibile on/off** (`MAPPING_ENABLED`, default **on**; env `PII_MAPPING=0`, campo
  `include_mapping`): con off l'anonimizzazione è **definitiva**. Non è cosmetico — `analyze()` non
  costruisce la mappa, la risposta non ha `mapping`, e i segmenti-entità **perdono il campo `t`**
  (altrimenti il dizionario si ricostruirebbe dal payload); l'UI non scrive `pii_map` in
  localStorage e nasconde il download. La **numerazione resta** (`[FULLNAME_1]` due volte = stesso
  soggetto): è utile all'LLM e da sola non riporta al valore. UI: switch nella card di input, ambra
  quando è off. `source_text` continua a tornare — è il documento che hai appena mandato tu, non una
  chiave di ripristino.
- `pdf_export.py` + endpoint **`POST /pdf`** — **download del PDF anonimizzato** (issue #7, punto 1),
  bottone "📄 Scarica PDF anonimizzato" nella card Risultato. Due modalità: se l'input era un **PDF**
  si fa **redazione vera** del documento originale (`apply_redactions()`: il testo esce dal content
  stream, non ci si disegna sopra un rettangolo) con i placeholder al posto delle PII e il layout
  intatto; altrimenti (testo incollato, `.md`/`.txt`) si **ricostruisce** un PDF impaginando da zero
  il solo testo anonimizzato.
  **Il dizionario non viaggia sulla rete in nessuna direzione**: `/pdf` prende lo stesso input di
  `/analyze`, richiama `analyze(..., mapping_enabled=True)` internamente e la mappa muore con la
  richiesta. Per questo il bottone funziona identico anche con il **dizionario reversibile
  disattivato**, dove il client non ne ha nessuno (il costo è una seconda inferenza).
  Matching **char-preciso** con confini di parola (indice per carattere da `rawdict` + regex ancorate
  `(?<!\w)…(?!\w)`), tollerante alla **sillabazione a fine riga** e agli spazi tra token: "DE" non
  viene redatto dentro "CORDELLA". Unica eccezione alle ancore: se il valore ha **punteggiatura ai
  bordi** il modello ha tagliato a metà una parola spezzata a fine riga (su "Fran-\ncesco Cordella"
  etichetta `-\ncesco Cordella`) — lì il confine di parola è proprio ciò che impedirebbe di trovarlo,
  quindi si toglie, ma **solo** se il resto ha ≥ 4 caratteri alfanumerici (altrimenti `.it`
  matcherebbe "it" dentro ogni parola).
  Oltre al testo di pagina ripulisce ciò che `apply_redactions()` **non** tocca e in cui la PII
  sopravviverebbe: metadati + XMP, contenuto delle **annotazioni**, valore dei **campi modulo**,
  titoli dei **segnalibri**; gli **allegati incorporati** vengono rimossi in blocco.
  **Due casi in cui un valore resta in chiaro, entrambi segnalati con un avviso nell'UI** (header
  `X-PII-Residual` e `X-PII-Skipped`): (a) *residui* = valore ancora leggibile nell'output alla
  verifica finale; (b) *saltati* = valori con < 2 caratteri alfanumerici o di 2 sole cifre (es. "45"),
  non cercabili senza devastare il documento. Se in tutto il PDF non si trova **nessuna** occorrenza
  → `422`, non un PDF "anonimizzato" che non lo è. Le scansioni ora passano dall'OCR (vedi sopra).
  Nessuna dipendenza dal modello: `pdf_export.py` è testabile in isolamento (riceve le pagine OCR
  come dict).
- `onnx_ner.py` — **backend di inferenza senza torch/transformers** (onnxruntime + tokenizers +
  numpy): replica `pipeline("token-classification", aggregation_strategy="simple")`, stessa forma
  di output. `app.py` lo usa se trova `onnx/model.onnx` (o `model.onnx`) nella cartella del modello,
  altrimenti ricade sulla pipeline transformers; `PII_BACKEND=onnx|torch` forza; `/health` riporta
  `backend`. Gli spec PyInstaller impacchettano **solo** il modello ONNX + tokenizer/config ed
  **escludono torch/transformers** (sidecar 1,8 → 1,4 GB, avvio ~2× più rapido). Dettagli in
  `docs/BUILD.md` § Modello ONNX.
- `serve.py` — entry **headless** (solo Flask, niente browser): è il backend dell'app Tauri; log su
  `%LOCALAPPDATA%\rizzo-pii\backend.log`. Pre-check porta + `sys.exit(76)` se occupata.
  `desktop_app.py` — entry PyInstaller legacy (apre il browser); stesso pre-check.
  Gli spec impacchettano anche `ui/` e i modelli di `models/ocr/` in `ocr_models/` (si ferma se
  mancano; `PII_BUNDLE_OCR=0` per una build senza OCR) ed escludono il plugin ffmpeg di opencv e
  i classificatori Haar. **OpenCV minima**: `scripts/build_opencv_min.py` compila opencv-python-headless
  con i soli `core` + `imgproc` (niente video/BLAS/OpenCL/IPP/imgcodecs, `cv2.pyd` 82 → 13 MB): la CI la
  installa al posto della wheel ufficiale prima di PyInstaller. Quindi nel codice dell'app **niente
  `cv2.imencode`/`imdecode`** (usare PyMuPDF) e niente funzioni fuori da core/imgproc.
  `assets/` — mascotte (il riccio) + icone. `smoke_app.py`, `make_test_pdf.py`.

**App desktop Tauri — `tauri/`:** finestra nativa **Rizzo PII** (WebView2) che lancia il backend
`serve.py` impacchettato come **sidecar** (`build_sidecar.spec` → `tauri/src-tauri/backend/`).
All'avvio legge `config.json` (host/porta), passa i valori al sidecar via env `PII_HOST`/`PII_PORT`,
attende il server sulla porta configurata e mostra l'UI. Se il sidecar esce con codice **76** (porta
occupata), lo splash mostra un form di configurazione (host + porta) con "Salva e riprova": Tauri
scrive `config.json`, rilancia il sidecar e riprova. Splash con badge UE/GDPR + versione. `npx tauri build`
→ installer NSIS per-utente. Dettagli e comandi in `docs/BUILD.md`. Comandi Tauri esposti allo splash:
`save_config(host, port)`, `retry_backend`, `retry_download`, `open_model_folder`, `splash_sync`.

**Modello al primo avvio — `tauri/src-tauri/src/model.rs`:** due installer Windows dalla stessa build.
Il **leggero** (`Rizzo-PII-<ver>-Windows-Setup.exe`, ~90 MB dalla CI, sidecar con `PII_BUNDLE_MODEL=0`) non ha i
pesi: al primo avvio Tauri scarica da HF i 6 file ONNX (repo `rizzoaiacademy/rizzo-pii-0.3B`,
**commit fissato** `MODEL_COMMIT` + **sha256 per file** in `MODEL_FILES`), con ripresa (`.part` +
Range), 4 tentativi, proxy da `HTTPS_PROXY`, avanzamento nello splash. Li tiene in
`<config dir>/models/rizzo-pii-0.3B-v<ver>/` (marcatore `.verified` = niente re-hash agli avvii
successivi) e li passa al sidecar con **`PII_MODEL_DIR`**, che in `app.py` vince sul modello
impacchettato. L'**offline** (`…-Setup-offline.exe`) ha i pesi in `_internal/pii_model/`: Tauri lo
riconosce e non scarica nulla. **Nuova versione del modello** = pubblicare l'ONNX su HF, poi
aggiornare `MODEL_VERSION`/`MODEL_COMMIT`/`MODEL_FILES` in `model.rs` (+ `MODEL_REV` in CI).

**Config:** `.env` (segreti W&B, **gitignorato**), `.gitignore`, `build.spec`/`build_sidecar.spec`/
`installer.iss` + `tauri/` (packaging).
**Artefatti non versionati** (gitignored): `dataset/`, `models/`, `experiments/`, `wandb/`, `build_env/`,
`dist/`, `build/`, `tauri/node_modules/`, `tauri/src-tauri/{target,gen,backend}/`.

## Idea architetturale chiave: "LLM autore, codice etichettatore"

Il cuore della generazione sintetica: **l'LLM scrive solo la prosa con segnaposto, il codice
inietta i dati**. Risolve insieme tre problemi: label BIO esatte (sappiamo dove iniettiamo),
checksum matematicamente validi, nessuna PII reale rigurgitata dall'LLM. **Non far mai scrivere
all'LLM i dati sensibili veri.**

## Tassonomia: 22 tag (dettaglio in TASSONOMIA_TAG.md)

`TAG_MAP` + `DROP_TYPES` + `normalize_labels()` in `train_pii.py` rimappano **al caricamento**
(file grezzi intatti). Per cambiare la tassonomia si edita **solo** `TAG_MAP`/`DROP_TYPES`.

Fusioni: nomi+ruoli legali → `FULLNAME`; `SEX`→`GENDER`; `TAXNUM`→`PIVA`; `PEC`→`EMAIL`;
`RG`→`DOCID`; `IDCARDNUM`/`PASSPORTNUM`/`DRIVERLICENSENUM`/`SOCIALNUM`→`ID_DOC`; `CONTO`→`IBAN`.
Rimossi (→`O`): `TITLE` (appellativo), `TRIBUNAL` (ente pubblico, non PII).
Tag aggiunti via sintetico: `ORG`, `DOCID`, `CATASTO`, `CONTO`(→IBAN), `PROVINCE`.

I 5 tag legali IT-specifici (`CF`, `PIVA`, `CATASTO`, `DOCID`, `PROVINCE`) non esistono come
dato reale da nessuna parte → vengono solo dai sintetici.

## Fonti dati (dettaglio in DATASET.md)

Quattro fonti, tutte ricondotte ai 22 tag al caricamento:
1. **Ai4Privacy** `open-pii-masking-500k` — reale, **8 lingue**, ~464k righe train (it ~55k).
   `hf download ai4privacy/open-pii-masking-500k-ai4privacy`. Ha `mbert_tokens`+`mbert_token_classes`.
2. **Sintetico da template** — `generate_synthetic_pii.py`, 200k righe, copre i tag legali IT.
3. **Augment** — `augment_real_pii.py`, 40k, entità sintetiche in frasi reali it.
4. **DeepMount** `DeepMount00/pii-masking-ita` — Faker IT, 41k; dà contesto reale a IBAN/ORG/AMOUNT/TARGA.

Train pool ≈ **745k righe** (multilingue; italiano rinforzato al ~45%). ~38% sintetico.

## Validation: UNA validation reale unificata

`validation_real.jsonl` (7k righe, **solo italiano**, da `build_validation.py`):
- base reale held-out = Ai4Privacy val (it) + DeepMount test;
- i 5 tag senza dato reale sono **iniettati in frasi reali held-out** (frasi della validation
  Ai4, non nel training) → contesto reale, niente leakage.

Tutti i sintetici e il DeepMount **train** stanno nel pool di training; il DeepMount **test**
è consumato solo nella validation. Scelta: validation italiana perché l'uso reale è il dominio
legale IT (il training resta multilingue; le altre lingue non sono validate).

## Parametri di training importanti (`src/training/train_pii.py`)

- `LANG = None` → **multilingue** (8 lingue Ai4Privacy); `"it"` = solo italiano. Synth/DeepMount
  sempre inclusi (già italiani, rinforzo).
- `MAX_LEN = 768` → copre i sintetici (max 771 subword) e DeepMount (660); con 512 si troncava il
  **33% dei sintetici**. Padding dinamico.
- `BATCH = 16` + `GRAD_ACCUM = 2` (batch **effettivo 32**) → a MAX_LEN 768 su una 16 GB **condivisa
  col desktop**, batch più grandi saturano la VRAM e causano **thrashing** (allocatore CUDA che
  libera/ri-alloca ad ogni batch lungo → 24-37 s/step). Con 16 il picco di attivazioni resta ~8-9 GB.
  Altre mitigazioni: `group_by_length=True` (`LengthGroupedTrainer` usa lunghezze precalcolate per
  non ri-tokenizzare il dataset lazy) e `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
  Chiudere le app che usano la GPU (Chrome/WhatsApp/…) libera 1-2 GB.
- `EPOCHS = 1`. L'eval **non** gira durante il training: train loss a ogni step, **metriche P/R/F1
  ALLA FINE** su validation e su un campione di train (`TRAIN_EVAL_N`).
- **Modalità del run** (`--type {full,subset}`, default `full`; anche `PII_SUBSET=1` forza subset):
  `subset` = smoke test / tuning sui subset `dataset/subsets/` (10k/5k), MAX_LEN 256, BATCH 32,
  ~3 min → `experiments/subset_smoke/`. `full` = run grande.
- Output run grande: `models/rizzo-pii-0.3B-v{VERSION}/` (+ tokenizer) e `experiments/full_run_v{VERSION}/`
  (loss + out/) + append a `models/registry.json`. La versione viene da `MODEL_VERSION` o `--version`.

## Weights & Biases

`train_pii.py` carica `.env` con `load_dotenv()`; se c'è `WANDB_API_KEY` attiva
`report_to=["wandb"]` (progetto da `WANDB_PROJECT`, default impostato a `pii-mmbert-it`).
Logga la **train loss live a ogni step** e le **metriche finali** (`final/train_*`, `final/val_*`).
Il `.env` è **gitignorato**: non committarlo. Senza chiave, W&B si disattiva da solo.

## Comandi

Tutti gli script forzano UTF-8 e risolvono i path da soli (girano da qualsiasi CWD; i comandi
sotto si lanciano dalla root per comodità).

```powershell
# 1) (opz.) template legali via Gemini   (richiede GEMINI_API_KEY)
python src/data_pipeline/llm_template_bank.py --per-type 5 --append

# 2) sintetico da template (200k)
python src/data_pipeline/generate_synthetic_pii.py -n 200000 --out dataset/synthetic/synthetic_pii_it_200k.jsonl

# 3) augment in testo reale (40k)
python src/data_pipeline/augment_real_pii.py -n 40000 --out dataset/synthetic/synthetic_pii_it_realaug.jsonl

# 4) DeepMount rimappato 56->22 tag  (richiede login HF: hf auth login)
python src/data_pipeline/prepare_deepmount.py

# 5) validation reale unificata (7k)
python src/data_pipeline/build_validation.py

# 6) subset stratificati per smoke test (10k/5k)
python src/data_pipeline/build_subset.py

# 7a) smoke test / tuning sul subset (~3 min)  -> experiments/subset_smoke/
python src/training/train_pii.py --type subset
# 7b) run grande su tutto  -> models/rizzo-pii-0.3B-v{VERSION}/ + experiments/full_run_v{VERSION}/ + W&B
python src/training/train_pii.py --type full                  # usa MODEL_VERSION nel file
python src/training/train_pii.py --type full --version 1.2.0  # oppure versione esplicita

# inferenza / app
python src/training/test_pii.py "Mi chiamo Mario Rossi, IBAN ..."
python src/app/app.py            # http://127.0.0.1:5005  (PII_PORT per override; 5000 = AirPlay su macOS)

# ispezione read-only
python src/inspect/inspect_ai4privacy.py
python src/inspect/inspect_lengths.py
```

## Limiti noti / aspettative oneste

- **Overfit strutturale**: i tag che vengono solo dai template rischiano di imparare la
  *struttura* invece dell'entità. Mitigazioni in atto: 72 template (non più ~29), augment in
  testo reale, e il contesto vario di DeepMount per IBAN/ORG/AMOUNT/TARGA.
- **Validation solo italiana**: non misura le 7 lingue non-it (scelta voluta).
- **Tag legali IT-only** (`CF`/`PIVA`/`CATASTO`/`DOCID`/`PROVINCE`): in validation sono entità
  generate in frasi reali → buon proxy, non eval completamente cieco. `PROVINCE` nel train ha
  poca diversità di contesto (quasi solo dai template).
- **Sbilanciamento di classe**: FULLNAME ≫ CREDITCARDNUMBER (~66×) → i tag rari sono più rumorosi.
- **Valori off-domain di DeepMount**: nomi/indirizzi USA; utili per forma/contesto, non come
  valori italiani.
- In produzione affiancare **sempre** la rete regex+checksum (`src/inspect/validate_checksums.py`) al modello.
