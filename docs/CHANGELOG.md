# Changelog / note di modifica

Registro delle modifiche significative alla pipeline di training, con motivazione.
Le voci più recenti in alto. (Codice: `src/training/train_pii.py` salvo diverso.)

---

## 2026-12-04 — Guida rapida aggiornata alle ultime funzioni (`ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Solo testi (IT/EN) della guida `?`.
Aggiunti: sezione «Più documenti» (Documento Multiplo, fino a 10 file, scelta dei documenti,
Salva tutti, X e Pulisci); la riga «Copri tutte le occorrenze»; le aree a mano per pezzi su
tabelle (max 50); le due frecce circolari Indietro/Avanti e la barra delle modifiche che compare
solo se servono; la cartella di salvataggio (Impostazioni → Salvataggio). Corretta la frase sul
trascinamento, che diceva «solo quel punto, non le ripetizioni».

---

## 2026-12-03 — Guida rapida: legenda dei colori e scorciatoie (`ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Solo interfaccia. Il pulsante `?`
accanto alle Impostazioni apre una guida (IT/EN) che spiega come si usa il programma: i passi,
la legenda dei colori del PDF censurato (viola pieno, giallo, verde tratteggiato, viola
tratteggiato, selezione), le etichette `[TIPO_n]`, `[MANUAL_n]`, `[AREA]`, i gesti del mouse
(clic, trascina, Maiusc+trascina, Ctrl+rotella) e le scorciatoie da tastiera. I testi stanno in
`T.it.help` / `T.en.help`.

## 2026-12-04 — «Copri tutte le occorrenze» nell'area a mano (`pdf_export.py`, `app.py`, `ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Caso d'uso: il modello non riconosce un
valore (un cognome) in un punto; selezionandolo con un'area, un clic lo copre in **tutto** il
documento invece che solo lì.

- **Server.** `POST /pdf/area` ritorna in più `all`: `[{p, k, r}]`, una voce per ogni occorrenza del
  valore in tutte le pagine (stesso `loose_pattern` e stesso numero d'ordine `k` di `analyze`; pagine
  OCR col testo OCR; `r` come vista, anche su pagine ruotate). `all` è vuoto se il valore è troppo
  corto (`_too_noisy`) o se l'area dà più pezzi; tetto 300 occorrenze. `v`, `k`, `r`, `parts` invariati.
- **UI.** Nel riquadro di conferma, se le occorrenze sono più di una, secondo pulsante «Copri tutte
  le occorrenze (N)»: aggiunge un'area per occorrenza con un solo passo di Indietro/Avanti.
- **Test.** 6 nuovi in `tests/test_aree_manuali.py` (più righe e pagine, una sola occorrenza, valore
  troppo corto, confini di parola, copertura reale, pagina ruotata).

---

## 2026-12-04 — Aree a mano precise sulle tabelle; Indietro/Avanti come icone (`pdf_export.py`, `ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Si appoggia alle aree a mano (voce qui sotto).

- **Un pezzo per valore.** Trascinando su più celle di una tabella l'area copriva tutto il testo
  fra la prima e l'ultima cella toccata, cioè righe intere. `area_selections` ora divide in pezzi
  quando fra due caratteri c'è altro testo, un a capo o un vuoto largo (oltre ~1,5 altezze di
  carattere): una colonna di numeri dà un pezzo per numero (massimo 50, oltre si chiede un'area più
  piccola). `POST /pdf/area` ritorna anche `parts` ([{v, k, r}]); `v`, `k`, `r` restano il primo pezzo.
- **UI.** Indietro/Avanti diventano due icone ad arco a sinistra del pulsante schermo intero; la
  barra col suggerimento sopra il PDF compare solo quando ci sono modifiche da applicare.
- **Test.** 3 nuovi in `tests/test_aree_manuali.py`.

---

## 2026-12-03 — Divisorio trascinabile e Risultato a tutto schermo (`ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Solo interfaccia, nessun cambio al
server né ai formati: con un PDF di molte pagine la scheda "Risultato" era troppo stretta per
leggere i riquadri.

- **Divisorio** fra Documento e Risultato (`#splitter`): si trascina, si muove con le frecce
  sinistra/destra, doppio clic = metà e metà. All'avvio parte sempre a metà e metà: la
  posizione (20%–80%) vale finché l'app è aperta e non viene salvata. Sotto i 960 px di larghezza le schede si impilano e il divisorio sparisce.
- **Tutto schermo**: il pulsante in alto a destra della scheda Risultato la porta a tutto schermo
  (`.card.big`); si chiude con Esc o con lo stesso pulsante. Senza un risultato da mostrare non fa niente.
## 2026-12-04 — Documento Multiplo: anonimizzare più file in un colpo (`app.py`, `ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Si appoggia a ripristino per pagina, aree a mano
e cartella di salvataggio (#165, #167, #169).

- **Schede.** Sezione 1: «Documento Singolo» (come prima) e «Documento Multiplo» (contatore e menu a
  tendina dei file, nomi troncati a metà). Fino a 10 file con selettore, trascinamento o incolla.
- **Anonimizza** in multiplo apre un velo con la scelta dei documenti (Seleziona/Deseleziona tutti), poi
  li fa uno dopo l'altro con avanzamento, «Interrompi» e riepilogo.
- **Risultato.** «PDF censurato» diventa un menu con i documenti fatti (✓ o ⚠ se restano valori in chiaro);
  «Salva tutti» salva ogni PDF (nella cartella delle Impostazioni, o come download).
- **Come.** Un solo documento è attivo: le variabili globali si salvano e si ricaricano al cambio,
  dopo aver aspettato OCR e PDF in corso; dizionario separato per documento.
- **Server.** `MAX_DOCS` (documenti in memoria) diventa `PII_MAX_DOCS`, default 24 (era 6: ogni file ne usa 2).

---

## 2026-12-03 — PDF censurato: valori rimasti in chiaro in giallo e aree coperte a mano (`app.py`, `pdf_export.py`, `ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Si appoggia al ripristino per pagina
(voce qui sotto). Un valore che il modello o l'OCR non hanno riconosciuto restava leggibile e non
c'era modo di coprirlo dal PDF; ora c'è.

- **Giallo.** `redact_pdf` restituisce in `report["warn"]` dove sono finiti i valori residui o
  saltati (quelli dell'avviso "N valori sono rimasti in chiaro"); l'UI li evidenzia in giallo e un
  clic li copre.
- **Aree a mano.** Trascinando su testo non coperto, `POST /pdf/area` risolve cosa c'è sotto
  (parola intera, o niente: logo, immagine, testo non letto dall'OCR) e propone di coprirlo.
  Parametro `manual` di `/analyze` e `/pdf` (opzionale: senza, comportamento invariato); etichetta
  `MANUAL`, segnaposto `[MANUAL_n]` nel dizionario o `[AREA]` per un'area senza testo (non
  ripristinabile). Vale per **una** occorrenza, non per tutte le uguali. Sulle pagine scansionate
  l'area si dipinge sui pixel.
- **Maiusc+trascina** copre solo l'area disegnata anche se tocca un riquadro vicino.
  **Indietro/Avanti** valgono anche per le aree a mano.
- **Test.** `tests/test_aree_manuali.py` (modello finto, come `test_keep_per_pagina.py`). Le prove
  su scansione richiedono PyMuPDF >= 1.24 (`remove_rotation`).

## 2026-12-03 — PDF censurato: ripristino per pagina (`app.py`, `pdf_export.py`, `pdf_text.py`, `ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Nel "PDF censurato" un falso positivo
(un CAP, un numero di articolo, una data di un curriculum) restava coperto in tutto il documento:
l'unica via era disattivare l'intero tag. Ora si corregge dal PDF stesso, pagina per pagina.

- **Ripristino per pagina.** Un clic su un riquadro viola (o un rettangolo trascinato su più
  riquadri) mostra il dato in chiaro **solo in quella pagina**. L'unità è la coppia
  (segnaposto, pagina), parametro opzionale `keep` di `/analyze`, `/pdf/preview` e `/pdf`: senza,
  il comportamento è quello di prima. Accanto al PDF c'è la lista "pagina per pagina" (pagine
  richiudibili, "Tutta la pagina").
- **Una sola selezione per tutte le uscite.** PDF, testo anonimizzato, "Copia per ChatGPT" e
  dizionario nascono dalla stessa selezione, applicata col pulsante **Applica**; **Indietro/Avanti**
  annullano e rifanno le modifiche non ancora applicate, **Annulla** le scarta. Se si lascia in
  chiaro tutto, `/pdf` risponde 422.
- **Dietro le quinte.** `collect_readable_text(spans=)` registra a che pagina cade ogni pezzo di
  testo; `analyze(spans=, keep=)` tiene stabile la numerazione dei segnaposto; `redact_pdf(keep_pages=)`
  salta i valori ripristinati e restituisce in `report["boxes"]` la posizione dei riquadri.
- **Test.** `tests/test_keep_per_pagina.py` importa `app.py` con un modello finto (niente torch, niente
  pesi). Nuovo job CI `unittest-app` (flask, pymupdf, numpy) perché in CI non si saltino.
- **Limite noto.** Il clic su un riquadro ripristina tutte le occorrenze dello stesso dato **in quella pagina**.
## 2026-12-03 — Divisorio trascinabile e Risultato a tutto schermo (`ui/index.html`)

Contributo di [@Emanuele9](https://github.com/Emanuele9). Solo interfaccia, nessun cambio al
server né ai formati: con un PDF di molte pagine la scheda "Risultato" era troppo stretta per
leggere i riquadri.

- **Divisorio** fra Documento e Risultato (`#splitter`): si trascina, si muove con le frecce
  sinistra/destra, doppio clic = metà e metà. La proporzione (20%–80%) resta fra una sessione e
  l'altra in `localStorage`. Sotto i 960 px di larghezza le schede si impilano e il divisorio sparisce.
- **Tutto schermo**: il pulsante in alto a destra della scheda Risultato la porta a tutto schermo
  (`.card.big`); si chiude con Esc o con lo stesso pulsante. Senza un risultato da mostrare non fa niente.
## 2026-12-03 — Cartella di salvataggio del PDF e conferma di download (`app.py`, `ui/index.html`)

Problema: nell'app desktop (Tauri/WebView2) «PDF anonimizzato» scarica in silenzio nella
cartella Download; l'unico avviso visibile era quello dei valori rimasti in chiaro, che
copriva il messaggio «scaricato». Chi non lo trova pensa che il download non funzioni.

- Impostazioni → **Salvataggio**: cartella scelta dall'utente (campo + «Sfoglia…» che apre la
  finestra di sistema, dove disponibile). Preferenza `save_dir` in `prefs.json`; vuota = come prima.
- Con la cartella impostata `POST /doc/<id>/save` scrive il file lì (percorso solo da
  `prefs.json`, solo `application/json`, mai sovrascrive: `nome (1).pdf`, richiesta ripetuta =
  stesso file). Se fallisce l'UI ricade sul download normale e lo dice.
- Conferma a ogni clic su «PDF anonimizzato»: velo sfocato con spunta animata sul riquadro
  Risultato (1,8 s, non blocca i clic) con «PDF salvato» + percorso o «Download avviato» + nome
  file. Il toast resta solo per i valori rimasti in chiaro e per la ricaduta sul download normale.
- Nuovo `folder_picker.py` (finestra di scelta cartella, senza dipendenze nuove). Test in
  `tests/test_cartella_salvataggio.py`.

---

## 2026-10-22 — Il PDF protetto da password si riconosce già al caricamento (`app.py`)

Completa la voce del 2026-09-25: lì il server rispondeva già col messaggio chiaro, ma
appena si trascinava o sceglieva il file l'UI diceva solo "Anteprima del PDF non
disponibile", teneva il file e lasciava premere "Anonimizza" per ricevere l'errore dopo.
Ora `_text_from_bytes()` alza `PdfLocked` (sottoclasse di `ValueError`, quindi le altre vie
non cambiano) e `/preview` lo segnala con `"code": "pdf_locked"`: l'UI lo riconosce dal
codice e non dal testo, che è solo in italiano, avvisa nella lingua scelta e toglie il file
dalla dropzone. Test in `tests/test_pdf_protetto.py`.

Nella stessa passata, la pillola dello zoom (voce sotto) resta ferma a destra anche
scorrendo in orizzontale una pagina ingrandita (`left:0` sullo sticky): prima scorreva via
insieme alla pagina.

---

## 2026-10-22 — anteprima PDF: zoom sulle pagine ([issue #92](https://github.com/Rizzo-AI-Academy/rizzo-pii/issues/92))

Le due colonne di anteprima PDF (documento originale e "PDF censurato") mostravano le pagine
sempre alla stessa dimensione: su un documento con testo piccolo o un layout denso (moduli,
tabelle) non c'era modo di ingrandire per verificare cosa fosse stato anonimizzato senza
scaricare il file. Aggiunta una barra di zoom (`−`/`+`/percentuale, che resetta a 100%) sticky
in alto a destra di ciascuna anteprima, più `Ctrl`/`Cmd` + rotellina come scorciatoia; le due
colonne zoomano in modo indipendente, dal 50% al 300%. Puro frontend: le pagine restano le
stesse PNG renderizzate server-side, lo zoom è solo CSS (`width` della pagina in funzione di
una custom property `--z`) — nessuna modifica al backend, nessun modello coinvolto.

---

## 2026-09-25 — Su Windows il drag & drop dei file non funzionava (`tauri/src-tauri/src/lib.rs`)

Issue #96. La dropzone è HTML5 (`drop.addEventListener('drop', ...)` in `app.py`), ma la
finestra principale nasceva col gestore nativo di drag & drop di Tauri attivo, che su
Windows si prende i file trascinati: l'evento non arriva mai alla pagina. La documentazione
di `WebviewWindowBuilder::disable_drag_drop_handler()` lo dice testualmente: *"This is
required to use HTML5 drag and drop APIs on the frontend on Windows."* L'app non usa gli
eventi di drop di Tauri, quindi disattivarlo non toglie niente. La chiamata va in tutti e
due i punti che creano la finestra (avvio e "Salva e riprova" dello splash).

Provato sull'app vera, build di debug su Windows 11 con il backend e il modello v1.5.0: un
trascinamento OLE di un PDF sulla dropzone, lo stesso meccanismo di Esplora risorse,
ripetuto tre volte per build. Con `main` il drop viene accettato da Tauri e la pagina non
riceve niente (0 anteprime su 3); con la correzione il file arriva, parte `POST /preview` e
il PDF compare nell'anteprima (3 su 3). Non provato su macOS e Linux: la issue riguarda
Windows 11.

---

## 2026-09-25 — Un PDF protetto da password rispondeva "document closed or encrypted" (`app.py`)

`pdf_export` aveva già il messaggio chiaro, ma l'estrazione del testo fallisce prima: con un
PDF che chiede la password di apertura `/analyze`, `/pdf` e `/pdf/preview` rispondevano
l'errore grezzo di PyMuPDF, e l'UI lo mostrava così com'era premendo "Anonimizza".
`_text_from_bytes()`, da cui passano tutte e quattro le vie, controlla `needs_pass` appena
aperto il documento e risponde *"PDF protetto da password: rimuovi la protezione e
riprova."*, lo stesso testo di `pdf_export`. Un PDF con la sola password del proprietario
(stampa o copia bloccate) si apre come prima. Al caricamento l'anteprima continua a dire
"Anteprima del PDF non disponibile": è il messaggio generico che l'UI dà a ogni errore di
`/preview`. Test: `tests/test_pdf_protetto.py`.

---

## 2026-09-01 — PDF fillable: i campi modulo entrano in `/analyze` (`pdf_text.py`)

`_text_from_bytes` leggeva solo `page.get_text()`. Nei PDF con AcroForm (moduli
pagoPA, dichiarazioni compilabili) il valore sta nel widget, non nel content
stream: l'estrazione tornava vuota e `POST /analyze` rispondeva 400
"Nessun testo da analizzare" (issue #85, secondo punto).

`pdf_export._readable_text` gia' raccoglieva widget, annotazioni e segnalibri,
ma solo *dopo* l'analisi, per i residui. La stessa raccolta e' ora in
`src/app/pdf_text.py` (niente fitz/torch: testabile in CI) e la usano sia
l'estrazione per `/analyze`/`/preview` sia la verifica residui.

Non risolve il primo punto della issue (FULLNAME spezzato su campi Nome/Cognome):
quello e' un limite del modello, non dell'estrazione.
## 2026-09-10 — `reverse()`: confine di parola ASCII, asterischi condivisi, sostituzione di secondo ordine (`app.py`)

Review indipendente della riga toccata il 2026-08-04, con cinque difetti concreti trovati e
riprodotti prima di toccare il codice:

- **`\b` di JS è ASCII-only**: su un placeholder senza parentesi incollato a una lettera
  accentata (`CF_1è`) il confine di parola non scattava, e il valore tornava incollato al
  testo — esattamente il difetto già chiuso ad agosto, riaperto in modo asimmetrico sulle
  parole italiane. Il caso ASCII (`ilCF_1`) restava correttamente intatto: la guardia era
  asimmetrica.
- **asterischi di grassetto condivisi fra due placeholder adiacenti** (`**CF_1****CF_2**`)
  davano un esito diverso a seconda di quale chiave veniva elaborata prima nel ciclo:
  un placeholder finiva corrotto o non risolto.
- lo stesso `\**` avido mangiava grassetto markdown **non correlato** al placeholder quando
  lo toccava senza separatore.
- una chiave vuota o non testuale in un file dizionario caricato (nessuna validazione)
  degenerava il pattern in un match quasi universale e corrompeva l'intero documento, non
  solo un placeholder.
- il ciclo sostituiva le chiavi una alla volta su un `out` che si riaccumulava: se il valore
  di una chiave conteneva per coincidenza il nome di una chiave successiva (es. una ragione
  sociale con dentro `CF_2`), il replace seguente lo ri-sostituiva — un falso positivo di
  secondo ordine che nessuna delle due chiavi, presa da sola, produce.

Il fix sostituisce il ciclo per-chiave con **una sola passata** sul testo originale: un
pattern con alternanza su tutte le chiavi, confine di parola Unicode-aware (specchia
`_is_word()` lato Python, che tratta le lettere accentate come interne alla parola), e
asterischi assorbiti in coppie **simmetriche** (stesso numero prima e dopo, via
backreference) invece che avidamente. Una singola passata sul testo originale chiude anche
la sostituzione di secondo ordine per costruzione: il valore sostituito non viene mai
ri-scandito. Il caricamento del dizionario ora rifiuta un file le cui chiavi non siano tutte
`[NOME]` con valore stringa.

Un placeholder incollato a una lettera accentata resta ora **non risolto e visibile**,
simmetrico al caso ASCII già corretto — coerente col principio tutto-o-niente di questa
funzione ("un segnaposto rimasto si vede, un valore sbagliato no"). Il caso della parentesi
orfana (`CF_1]`, e ora anche `[[CF_1]]`) resta **invariato**: il valore torna, la parentesi
in più resta visibile invece di essere assorbita — stesso trade-off già accettato ad agosto.

Verificato con la `reverse()` vera estratta dal file (`tests/test_ripristino_placeholder.py`,
nuovo — prima non esisteva nessun test per questa funzione) più un confronto diretto
vecchio-vs-nuovo su 20.000 documenti generati con le sole forme legittime: **zero
differenze**.
## 2026-08-20 — `/tags`: gli esempi CF e PIVA ora passano il proprio checksum

Gli esempi mostrati da `/tags`/`/settings` per `CF` (`RSSMRA85H12F205Z`) e `PIVA`
(`12345678901`) erano etichettati "checksum verificato" ma non passavano `cf_ok()`/`piva_ok()`
in `src/app/detectors.py`. Chi li usava per un primo test di `/analyze` (come in [issue #89](
https://github.com/Rizzo-AI-Academy/rizzo-pii/issues/89)) vedeva sempre `validated: false` e
concludeva che la validazione fosse rotta — non lo era, era solo l'esempio a essere sbagliato
(`IBAN`, il cui esempio *è* valido, tornava `validated: true` sulla stessa richiesta).
Sostituiti con `RSSMRA85H12F205Y` (CF) e `12345678903` (PIVA), gli stessi valori usati dalla
PR #36 per i corrispondenti esempi in `README.md`/`docs/`, così l'esempio nell'API live e
quello nella documentazione restano lo stesso codice fiscale.

---

## 2026-08-07 — `Dockerfile`: l'app come webapp in un container

Finora l'unico modo di far girare l'app era l'installer desktop o `python src/app/app.py` con
il venv giusto; chi la voleva su una macchina condivisa (workstation dello studio, server
interno) doveva ricostruirsi l'ambiente a mano. Ora c'è un `Dockerfile` alla root:

```bash
docker build -t rizzo-pii .
docker run --rm -p 127.0.0.1:5005:5005 rizzo-pii
```

Scelte che contano:

- **modello dentro l'immagine** (`snapshot_download` da `rizzoaiacademy/rizzo-pii-0.3B` in
  build) e `HF_HUB_OFFLINE=1`/`TRANSFORMERS_OFFLINE=1` a runtime: il container non ha bisogno
  della rete per lavorare, che è l'intero punto del progetto;
- **torch e transformers pinnati** (`torch==2.13.0+cpu`, `transformers==5.14.1`, le versioni con
  cui l'immagine è stata verificata) e presi **dall'indice CPU**: la wheel di default di torch si
  porta dietro ~2,5 GB di CUDA inutili qui;
- **gunicorn, 1 worker e 4 thread**: ogni worker sarebbe una copia del modello (~1,2 GB), e il
  server di sviluppo di Flask non ha timeout; `--timeout 600` perché un PDF lungo su CPU sono
  minuti, non secondi;
- **bind `0.0.0.0` dentro, `127.0.0.1:5005:5005` fuori**: il confine di rete lo mette docker,
  documentato nel README perché un `-p 5005:5005` distratto esporrebbe l'anonimizzatore alla LAN;
- `HEALTHCHECK` su `/health`, che è readiness senza inferenza (503 finché il modello carica).

`Dockerfile.linux` resta quello che era: l'ambiente di **build** dei bundle .deb/AppImage, non
un modo di far girare l'app. Il `.dockerignore` ora riammette `src/app/` (era `*`, pensato per
il contesto vuoto di `Dockerfile.linux`, che infatti non fa nessun `COPY`).
## 2026-08-04 — Un file di testo veniva letto con la codifica sbagliata (`app.py`)

`_text_from_bytes()` provava le codifiche in ordine `utf-8-sig`, `utf-16`, `latin-1`. Ma il
codec `utf-16` **senza BOM accetta qualunque sequenza di lunghezza pari**: un `.txt` o un `.md`
in latin-1 con un numero pari di byte non arrivava mai al terzo tentativo.

    vero   : "Nicolò: Con atto di citazione l'avvocato Susanna Grassi, nell'interesse..."
    letto  : "楎潣›潃⁮瑡潴搠⁩楣慴楺湯⁥❬癡潶慣潴匠獵湡慮䜠慲獳Ⱪ渠汥❬湩整敲獳..."

Non è un difetto cosmetico: su un file letto così i rilevatori trovano **zero** entità. Il
documento non viene anonimizzato, viene reso illeggibile.

Ma anche `utf-8` accetta troppo: il **byte nullo** è un carattere legittimo, quindi in testa
alla catena si prende gli `utf-16` di testo ASCII e li rende mojibake allo stesso modo. Nessuno
dei due codec può fare da guardia all'altro.

Il rimedio non è indovinare la codifica: è **togliere i byte nulli dal testo restituito**.
In un utf-16 latino il byte alto è proprio quello nullo, quindi un file finito su una
codifica a 8 bit esce `M\0a\0r\0i\0o` — e tolti i nulli il testo torna **esatto**, con le
PII di nuovo trovabili. Vale anche per i file misti: la parte cinese o greca resta sporca,
ma il corpo italiano con le PII no.

Riconoscere l'utf-16 contando i byte nulli, invece, sbaglia in entrambe le direzioni, e le
due versioni che ci ho provato erano **peggio di `main`**: un utf-16 con dentro del cinese
ne ha pochi e resta mojibake, un file con la testa azzerata ne ha tanti e viene distrutto,
e una tabella disegnata a cornice (`─`, U+2500) ne ha abbastanza su entrambe le parità da
mandare in stallo qualunque soglia.

Resta il resto della catena: `utf-16` solo col BOM, e `cp1252` prima di `latin-1` — è quello
che scrivono Word e il Blocco note italiani, e i due differiscono su euro e virgolette
tipografiche.

Su 300 atti sintetici, metà con accenti italiani (`letto male` = il round-trip fallisce):

| codifica del file caricato | prima | dopo |
|---|---:|---:|
| utf-8, utf-8 col BOM, utf-16 col BOM | 0 | **0** |
| cp1252 (Windows italiano) | 30,7% | **0** |
| latin-1 | 30,7% | **0** |
| **utf-16-le senza BOM** | 50,0% | **0** |
| **utf-16-be senza BOM** | 100% | **0** |

Su questo corpus `latin-1` e `cp1252` coincidono, perché gli accenti italiani hanno gli stessi
byte nelle due codifiche: a distinguerle sono l'euro e le virgolette tipografiche, e lì `main`
sbaglia dove ora si legge bene.

Il metro giusto però non è il round-trip, è **se le PII restano trovabili**. Su 36 file
costruiti apposta (utf-16 LE e BE di varie lunghezze, bilingui con intestazione cinese, thai
e a cornice, file a 8 bit con NUL vaganti, teste azzerate, export a record NUL-terminati,
blob binari, degeneri), contando i casi in cui il testo resta leggibile a schermo ma i
rilevatori non trovano più nulla — cioè il documento esce in chiaro e l'utente non se ne
accorge:

| | casi "falso pulito" | PII trovata |
|---|---:|---:|
| main | 8 | 17 |
| dopo | **0** | **30** |

`tests/test_codifiche.py` ritaglia la funzione vera dal sorgente con `ast` — `app.py` non è
importabile senza torch — e misura la **trovabilità della PII**, non solo il round-trip: utf-16
senza BOM, contorni non latini, NUL vaganti, teste azzerate, degeneri. Sul codice di `main`
**4 dei 6 falliscono**.
## 2026-08-04 — La carta con la scadenza attaccata restava in chiaro (`detectors.py`)

Il modo normale di scrivere una carta è numero **e scadenza di seguito**. Il detector
`CREDITCARDNUMBER` è avido e ingloba il mese, il Luhn fallisce sulla sequenza allungata, e
`strict=True` scarta tutto: il numero resta **in chiaro** nel documento anonimizzato.

    'Carta 4111 1111 1111 1111 12/26'  ->  nessun match
    'PAN 4111-1111-1111-1111 12/26'    ->  nessun match
    'Carta 4111 1111 1111 1111 scadenza 12/26'  ->  trovata (basta una parola in mezzo)

Quando il Luhn fallisce si riprova tagliando la coda, con tre vincoli che la tengono stretta:
il taglio deve cadere su un **separatore già presente**, quel che resta fuori dev'essere fra
**due e quattro cifre**, e deve **somigliare a una scadenza** (mese fra 1 e 12). Le lunghezze
provate, dalla più lunga, sono le stesse che accetta `luhn_ok` (19…13): se la lista si ferma
prima, di un PAN di 17 cifre se ne coprono 16 e l'ultima resta leggibile **accanto al
segnaposto**, che è peggio di non mascherare affatto.

Il minimo di due cifre non è un dettaglio: una cifra sola supera «mese fra 1 e 12» nove volte
su dieci, e da sola faceva quasi raddoppiare i falsi positivi sui numeri di 17 cifre.

Misure su PAN **sintetici** col Luhn calcolato apposta: 8.400 numeri, lunghezze da 13 a 19,
tre spaziature (compatta, spazi, trattini), quattro code (`12/26`, `12 26`, `1226`, `03/28`).

| | main | dopo |
|---|---:|---:|
| PAN con la scadenza attaccata, in chiaro | 65,8% (5.524/8.400) | **0** |
| PAN **senza** scadenza attaccata, in chiaro (controllo) | 0 | **0** |
| falsi positivi, 16 cifre + 1 (15.000 numeri di pratica) | 9,79% | **9,79%** |
| falsi positivi, 16 cifre + 2 | 9,70% | 10,97% |
| falsi positivi, 16 cifre + 3 | 10,27% | 11,40% |
| match su **120.911 testi reali** (Ai4Privacy) | 891 | **891, span identiche** |

Sul corpus reale non cambia niente: stesse 891 span, **zero differenze** su 120.911 testi. Il
costo si paga solo dove il Luhn ha già fallito, quindi sulla prosa è nel rumore; su un documento
fitto di numeri lunghi (estratto conto, tabulato) è dell'ordine del 20%, non zero.

`tests/test_carta_scadenza.py` copre i due modi di sbagliare del taglio; due dei cinque test
falliscono su `main`.

---

## 2026-08-04 — L'ora perdeva i minuti (`detectors.py`)

`TIME` è il tag più debole della valutazione indipendente della issue #18 (69,4%). Il modello
**taglia i minuti** e la metà che resta finisce in chiaro accanto al placeholder:

    'Ingresso ore 18:28, uscita ore 19:30.'  ->  'Ingresso ore [TIME_1], uscita ore 18[TIME_2]30.'

La forma dell'ora è chiusa (0-23, due punti o punto, 0-59, secondi opzionali) e si presta a una
regex deterministica. **Ma la regex non gira da sola sul testo**: `complete_time()` parte solo
dalle span `TIME` che il **modello** ha già trovato, e le allarga all'ora intera che le contiene
o le tocca. Il contesto ("è un'ora") lo porta il modello, la regex porta i confini esatti.

Perché ancorata e non una voce in più della rete regex (la prima stesura della PR #69):

- **niente falsi positivi senza contesto**. Da sola la regex mascherava 6 frasi su 16 senza
  alcuna ora: scale catastali (`Scala 1:25`), versetti (`Giovanni 3:16`), riferimenti
  (`normativa 4:12`), coordinate sessagesimali;
- **si può accettare il punto** (`ore 18.30`), che da sola la regex doveva rifiutare perché ha
  la stessa forma di `versione 1.30` o `euro 10.30`;
- **nessun conflitto con le date**: nel timestamp ISO (`2026-03-15T10:30:00`) il modello
  marca tutto come `DATE`, non c'è nessun `TIME` da completare e la span non viene toccata.
  Non serve più mettere `TIME` in `SOFT_REGEX_LABELS`;
- l'intervallo col trattino attaccato (`9:00-12:30`) ora si riconosce: le guardie escludono
  solo "cifra" e "cifra + separatore" ai lati, non il trattino.

Solo allargamenti: una span del modello non si restringe mai e non ne nasce una nuova. Il
prezzo, dichiarato: un'ora che il modello non vede affatto resta scoperta come prima.

`tests/test_ora.py` copre i minuti tagliati a destra e a sinistra, i secondi, il punto,
l'intervallo, le frasi senza ora (nessun match senza il modello), i pezzi di data, le ore fuori
scala, la `DATE` ISO del modello e — con `app.py` importabile — `analyze()` con un modello finto
che taglia i minuti.

---

## 2026-08-04 — Il ripristino incollava le parole fra loro (`app.py`)

`reverse()` accetta il placeholder anche **senza parentesi** — l'LLM a volte le toglie — ma la
regex era `\[?\s*NOME\s*\]?`: senza parentesi lo `\s*` si portava via anche gli spazi
**intorno**, e il testo ripristinato tornava con le parole attaccate.

    'Il FULLNAME_1 ha firmato.'  ->  'IlMario Rossiha firmato.'
    'col1	FULLNAME_1	col3'     ->  'col1Mario Rossicol3'   (la tabella perde le colonne)
    'riga
FULLNAME_1
riga'     ->  'rigaMario Rossiriga'   (e il testo perde le righe)

La stessa riga aveva un **secondo difetto, peggiore**, segnalato in review da @LangiuAlessio:
con ogni parentesi opzionale per conto suo, un indice che il modello **si inventa** matchava a
metà. Con `CF_1` in mappa e `[CF_12]` nella risposta, il ripristino scriveva
`RSSMRA78S03L750K2]`: non un segnaposto saltato — quello si vede — ma un **codice fiscale
sbagliato scritto con sicurezza**.

La forma finale chiude entrambi: `(?:\[\s*NOME\s*\]|\bNOME\b)`. Gli spazi si consumano **solo
dentro le parentesi**, le parentesi ci sono **entrambe o nessuna**, e la forma nuda ha i
confini di parola — così anche `CF_1a` e `ilCF_1` (suffisso o prefisso incollati) restano
com'erano invece di diventare valori.

Eseguendo la `reverse()` vera, presa dal file prima e dopo, su una matrice di casi (parentesi
presenti, assenti, grassetto markdown, spazi dentro, a-capo e tab intorno, `_1` accanto a
`_10`, indici inventati con e senza parentesi, valori con `$` e con quadre) più 20.000
documenti generati con le sole forme legittime: **le forme legittime escono identiche, gli
indici inventati restano intatti**. Unico cambio voluto: con mezza parentesi (`CF_1]`) il
valore torna ma la parentesi orfana resta **visibile** invece di essere assorbita.
## 2026-08-05 — Il riavvio cancellava il log dell'avvio fallito (`serve.py`)

Quando il backend non parte, lo splash di Tauri scrive *"Vedi il log in
`%LOCALAPPDATA%\rizzo-pii\backend.log`"* (`lib.rs`). Ma `serve.py` apriva quel file in
**troncamento** (`"w"`), e il sidecar viene rilanciato: da `retry_backend`, o dall'utente
che riapre l'app per riprodurre il problema. Il rilancio azzerava il log dell'avvio
fallito — cioè esattamente quello che il messaggio chiede di andare a leggere. Il lato
Rust (`tlog`) scrive già in append: fuori linea era solo il lato Python.

Ora il log è in **append**, con un'intestazione datata per avvio (`===== avvio … (pid …)`)
per distinguere le sessioni, e rotazione su `backend.log.1` oltre 1 MB.

Il controllo della dimensione avviene **solo all'avvio**, quindi non è un tetto sulla singola
sessione: un backend che gira a lungo scrive quanto vuole. È il ripetersi degli avvii a restare
limitato — 60 avvii da 60 KB (3,6 MB scritti) lasciano 1,56 MB su disco. Nota che `main`,
troncando ogni volta, teneva al massimo una sessione; così ne tiene due.

Dopo una rotazione il log fresco dice dove è finito il precedente. Serve: lo splash manda
l'utente su `backend.log`, e senza quella riga chi arriva subito dopo il superamento della
soglia non trova la traccia dell'avvio fallito, che la rotazione ha appena spostato in `.1`.

La rotazione è in un `try` suo: se `os.replace` non riesce si accoda al file esistente senza
perdere niente. Su Windows questo copre anche il caso di un'altra istanza che tiene il file
aperto (sharing violation); su Linux e macOS `rename` ignora i descrittori aperti, quindi lì la
rotazione riesce comunque e l'istanza già in esecuzione continua a scrivere sull'inode che ora
si chiama `.1`.

`tests/test_log_backend.py` (5 test) esegue il **preambolo vero** ritagliato da `serve.py`
in un `LOCALAPPDATA` usa e getta — il file non è importabile, a import time carica il
modello. Sul codice di `main` **3 dei 5 falliscono**.
## 2026-08-04 — Anche `hard_split()` era quadratica (`pdf_export.py`)

`text_to_pdf()` impagina il testo anonimizzato quando l'input non è un PDF (incolla, `.md`,
`.txt`). `hard_split()` spezza le "parole" più larghe della riga e a **ogni giro** misurava e
ricopiava tutta la stringa residua: O(n²) sulla lunghezza della parola. Basta una riga senza
spazi — un JSON incollato, un base64, una riga di tabella con i soli tab — perché "Scarica PDF
anonimizzato" diventi inutilizzabile.

Le due colonne sono misurate **nello stesso giro sulla stessa macchina**, mediana di 3; conta
il rapporto, non i secondi assoluti, e cresce con la lunghezza perché la vecchia è quadratica:

| caratteri di una parola | prima | dopo | |
|---:|---:|---:|---:|
| 2.000 | 0,18 s | **0,070 s** | 3x |
| 8.000 | 3,75 s | **0,434 s** | 9x |
| 16.000 | 14,36 s | **0,915 s** | 16x |
| 32.000 | 60,44 s | **1,76 s** | 34x |
| 128.000 | ~16 min (estrapolata dalla curva) | **7,25 s** | |
| 1.000.000 | — | **73 s** | |

In una riga larga `width` non entrano più di `cap` caratteri qualunque essi siano: oltre quel
punto non c'è niente da misurare. Si lavora su un prefisso lungo `cap` e si avanza con un
indice invece di ricopiare la coda. Sul testo normale si esce dopo una sola misura, come prima:
lo scarto misurato sta dentro la banda di rumore del banco, che con **lo stesso codice nei due
bracci** dà +8,4%.

`cap` si ricava dal glifo **più stretto** del repertorio, non da `"l"`. Il testo è già forzato
in latin-1 poche righe sopra, quindi il repertorio è chiuso e il minimo si misura (191 chiamate,
0,8 ms una volta per documento). Con `"l"` il conto sbagliava per difetto: in helv l'apostrofo
misura 2,0055 pt a corpo 10,5 contro i 2,331 di `"l"`, quindi `cap` valeva 209 dove in colonna
ne entrano 240 — una parola di apostrofi stava dentro la finestra, il ciclo usciva subito e
accodava tutta la coda su **una riga sola**, larga fino a 2.022 pt su una colonna di 483 in una
pagina di 595. I caratteri oltre il bordo sparivano dal PDF scaricato senza nessun errore: su
300 apostrofi se ne rileggevano 269.

Comportamento identico a prima, verificato sulla `text_to_pdf()` vera confrontando il **testo
estratto** dai due PDF (i byte non sono confrontabili, l'`/ID` è casuale): 444 casi in 11
alfabeti, compresi quelli dominati dal glifo più stretto, **0 differenze** e **0 righe fuori
pagina**. `tests/test_pdf_hard_split.py` copre il caso, e con il `cap` calibrato su `"l"`
fallisce. `smoke_pdf_export.py` 23/23 PASS.
## 2026-08-04 — Un modello lento interrompeva la generazione dei template (`llm_template_bank.py`)

Il timeout di lettura di `urllib` scade **dentro** `getresponse()` e solleva `TimeoutError`,
che deriva da `OSError` e **non** da `urllib.error.URLError`. I due `except` intercettavano
`(urllib.error.URLError, KeyError, IndexError)`: una singola generazione lenta — normale con
un modello locale su CPU o molto quantizzato — non consumava un tentativo, propagava e
fermava tutta l'esecuzione, buttando i template già scritti.

Segnalato da **@p3pp01** con Gemma servito da Ollama, sulla PR #20.

Ora si intercetta `OSError`, che è la classe base sia di `URLError` sia di `TimeoutError`, e
copre per giunta la connessione rifiutata quando il server locale non è avviato. Il messaggio
d'errore stampa anche il tipo dell'eccezione, che era l'informazione che mancava per capirlo.

Test: `tests/test_backend_llm_timeout.py` sostituisce `urlopen` con quattro errori di rete
(timeout, timeout come `OSError`, connessione rifiutata, host irraggiungibile) e verifica che
la chiamata **ritorni `None`** invece di propagare, su entrambi i backend e su `call_llm()`.
Senza la correzione i test danno 7 errori.

---

## 2026-08-03 — `_merge()` era quadratica: 100 s su un documento lungo (`app.py`)

Il controllo delle sovrapposizioni confrontava **ogni** candidato con **tutta** la lista già
tenuta, e `analyze()` chiama `_merge()` una volta sull'**intero documento**, non per chunk.
Il costo esplode dopo l'inferenza, quando l'utente crede di aver finito (issue #61):

| entità nel documento | prima | dopo |
|---:|---:|---:|
| 5.000 | 1,14 s | **0,025 s** |
| 20.000 | 21,25 s | **0,181 s** |
| 40.000 | 111,35 s | **0,398 s** |
| 100.000 | non misurata (ore) | **2,08 s** |

Le entità tenute sono per costruzione ordinate e non sovrapposte, quindi un candidato può
accavallarsi solo con i due vicini: una ricerca binaria li trova subito.

Comportamento invariato, verificato confrontando l'output della funzione intera fra vecchia e
nuova implementazione: **60.000 casi casuali** (span sovrapposti, annidati, densi, punteggi
tutti uguali per far contare la stabilità del `sorted`, 64.822 candidati di lunghezza zero) e
**48 casi costruiti** (lista vuota, lunghezza zero dentro e fuori un altro span, candidati
identici, stesso `start`, annidamento nei due ordini, adiacenti, sovrapposti di un carattere)
→ **0 output diversi**.

Non risolve da solo la issue #61: lì il grosso è l'inferenza su CPU. Questo è il pezzo che
resta lento anche dopo.
## 2026-08-02 — "Pulisci" non cancellava il dizionario PII (`src/app/app.py`)

Il bottone **Pulisci** nascondeva la card del dizionario ma lasciava i valori in `MAP` e in
`localStorage['pii_map']`: nomi, CF e IBAN in chiaro restavano sul disco, e dall'interfaccia
non c'era nessun modo di toglierli (`removeItem` non compariva da nessuna parte nel repo).

Non è solo igiene. All'avvio il dizionario della sessione precedente viene ricaricato in `MAP`,
quindi la guardia di `reverse()` — «Nessun dizionario: caricane uno .json» — non scatta mai:
chi riapre l'app e incolla la risposta dell'LLM di oggi **senza** caricare il `.json` si vede
sostituire i valori del caso precedente, con l'esito «Valori ripristinati».

    dizionario rimasto sul disco: {"[FULLNAME_1]": "Mario Rossi", "[IBAN_1]": "IT60X054…"}
    "Il ricorrente [FULLNAME_1] chiede il bonifico su [IBAN_1]."
      ->  "Il ricorrente Mario Rossi chiede il bonifico su IT60X054…"

Ora «Pulisci» azzera `MAP`, rimuove `pii_map` da `localStorage` e ripulisce l'etichetta: è
quello che l'UI già dichiara in italiano e in inglese («il dizionario **di questa sessione**…
se hai chiuso e riaperto l'app, **carica il dizionario .json**»). Nient'altro cambia.
## 2026-08-03 — La porta poteva risultare libera mentre era occupata (`src/app/server_config.py`)

`port_available()` provava a legare solo `host:porta`. Se un altro programma ascolta su
`0.0.0.0:5005`, il bind su `127.0.0.1:5005` riesce lo stesso: il controllo diceva **libera**,
l'app partiva, e da quel momento non è definito chi serve le connessioni — l'utente può
ritrovarsi sul server dell'altro programma. È il sintomo riportato nella #17: «You're speaking
plain HTTP to an SSL-enabled server port».

Ora si prova a legare anche l'indirizzo jolly, **senza** `SO_REUSEADDR`: quando ce l'ha anche
il socket dell'altro programma — Werkzeug la imposta di default, quindi vale per qualsiasi
Flask — su Windows il bind riesce lo stesso, ed è proprio il caso da rilevare. Se il jolly
risulta occupato si guarda, con una connessione, se qualcuno risponde davvero su `host:porta`:
potrebbe ascoltare su un'altra interfaccia, e allora la nostra è libera.

| chi occupa la porta | prima | dopo |
|---|---|---|
| nessuno | libera | libera |
| `127.0.0.1:5005` | occupata | occupata |
| **`0.0.0.0:5005`** | **libera** | **occupata** |
| un'altra interfaccia | libera | libera |

Costo: 0,12 ms a chiamata quando la porta è libera. Vale per i tre entry point (`app.py`,
`serve.py`, `desktop_app.py`), che escono con `EXIT_PORT_CONFLICT`, e per `/port-check`.
## 2026-08-03 — Con host `localhost` l'app desktop non partiva mai (`tauri/src-tauri/src/lib.rs`)

`is_our_backend()` costruiva `"{host}:{port}"` e lo passava a `parse::<SocketAddr>()`, che
accetta **solo IP letterali**: con `host = localhost` (valore che si può scrivere nel form
dello splash o passare in `PII_HOST`) il parse fallisce e la funzione restituisce sempre
`false`. Il backend parte e scrive nel log che è pronto, ma `poll_backend` non lo riconosce:
900 iterazioni × 200 ms → **~180 secondi** di splash, poi «il backend non si è avviato».

Ora l'indirizzo si risolve con `to_socket_addrs()` e si provano **tutti** gli indirizzi
restituiti, non il primo: su Windows `localhost` risolve prima `::1` e poi `127.0.0.1`, e il
backend può ascoltare solo sul secondo. I 500 ms restano il budget dell'**intera chiamata** e
vengono divisi fra gli indirizzi: `poll_backend` la ripete 900 volte, e senza questo l'attesa
prima dell'errore sarebbe passata da ~10 a ~18 minuti.

| host | prima | dopo |
|---|---|---|
| `127.0.0.1` | riconosciuto | riconosciuto |
| **`localhost`** | **mai riconosciuto** | riconosciuto |
| servizio estraneo sulla porta | `false` | `false` |
| nessuno in ascolto | `false` | `false` |

Il controllo che distingue il nostro Flask da un servizio estraneo (`GET /config` → il corpo
contiene `config_path`) resta invariato.
## 2026-07-31 — Span delle entità allineate ai confini di parola (`app.py`)

Il modello etichetta i **sotto-token** e a volte ne copre solo una parte: `' No'` di
`' No' + 'vara'`. Sostituendo la span così com'è, l'`anonymized_text` conservava frammenti
leggibili — `Direzione Provinciale di [CITY_2]vara` — da cui il valore originale è banalmente
ricostruibile. In un anonimizzatore è **peggio di un falso negativo pulito**: l'utente vede il
segnaposto e conclude che il dato sia stato rimosso.

`_merge` ora, dopo aver rifilato gli spazi, **estende ogni span fino a coprire per intero le
parole che tocca**, e fonde le span che l'estensione rende sovrapposte o adiacenti con la stessa
etichetta (prima `foglio 21` → `[CATASTO_1][CATASTO_2]`). L'estensione è sempre nella direzione
sicura: nel dubbio si maschera un carattere in più. Nessun impatto sul training.

Riscontrato su 5 documenti sintetici (perizia CTU, ricorso tributario, relazione dell'organo di
controllo, istanza di composizione negoziata, verbale assembleare): spariscono tutti i frammenti
osservati su `CITY`/`DATE`/`DOCID`/`CATASTO`/`ORG`/`TARGA`, le PII dirette restano mascherate
23/23. Resta fuori portata il caso del richiamo parziale su entità multi-parola
(`Guardia di Finanza` → `Guardia di [ORG_2]`), che è un problema del modello, non della
sostituzione. Rif. issue #11.
## 2026-08-03 - Rete regex: i formati con cui gli identificativi sono stampati

La rete regex+checksum copriva la **forma compatta** degli identificativi ma non quella
**stampata sui documenti**, e i due insiemi non coincidono. Un IBAN su una fattura o su una
carta intestata è scritto a gruppi di quattro (`IT60 X054 2811 …`), un codice fiscale può
essere **omocodico** (le cifre sostituite da lettere quando due contribuenti collidono), una
carta è separata anche da punti, un telefono anche da trattini. Nessuno di questi veniva
rilevato. I **validatori erano già corretti** su tutti quei valori: `iban_ok` normalizza gli
spazi come prima cosa, `cf_ok` calcola l'omocodia, `luhn_ok` scarta i non-numeri. Erano le
regex a non passargli mai un caso con i separatori, e su IBAN/PIVA/carta `strict=True`
significa che **non esiste fallback**: senza checksum il valore resta in chiaro.

Le regex ora accettano i separatori che i validatori già normalizzavano. Sull'IBAN i gruppi
dopo il primo devono contenere almeno una cifra, altrimenti il match ingloberebbe la parola
successiva e il mod-97 farebbe cadere tutto; `iban_ok` normalizza ora **gli stessi**
separatori che la regex ammette, altrimenti il resto non servirebbe a niente. Il CF omocodico
è una **voce a parte** con `strict=True`, non un allargamento della voce esistente: quella è
`strict=False` e redige sulla sola forma, e sette posizioni che accettano lettere sarebbero
troppo generiche per fidarsi. Sulla carta il match termina ora per forza su una cifra, così il
punto di fine frase non entra nel placeholder.

La rete è stata spostata in **`src/app/detectors.py`**, stesso principio già applicato a
`pdf_export.py`: nessun import di `torch`/`transformers`/`fitz`, quindi è verificabile in
isolamento. Prima non lo era, perché importare `app.py` carica il modello. `app.py` ri-esporta
i nomi, il comportamento pubblico non cambia. Aggiunti `tests/test_detector_formats.py`
(39 casi, valori sintetici) e una **CI** che esegue `python -m unittest discover tests` senza
installare nulla. Su 200.000 documenti di `generate_synthetic_pii.py` le entità già rilevate
restano identiche e le rilevazioni su span non-PII non aumentano; riformattando gli stessi
identificativi come su un documento vero si passa da 0 a 7.830 IBAN, 24.304 CF e 16.070
telefoni.

Il costo è che i due separatori aggiunti ereditano l'esposizione che gli altri avevano già,
e non di più: una sequenza di 13-19 cifre separate da punti diventa candidata carta e supera
Luhn per caso in circa un caso su dieci (misurato: 493 su 5.000, contro 488 con lo spazio e
480 col trattino, invariati); un numero amministrativo scritto `0521-123456` viene letto come
telefono, esattamente come già accadeva per `0521.123456` e `0521 123456`. Nessun impatto sul
training e nessuna modifica alla tassonomia.
## 2026-08-03 — La targa scritta col trattino restava in chiaro (`app.py`)

Il detector TARGA ammetteva come separatore **solo lo spazio** (`\s?`), quindi `AB-123-CD` —
la forma dei moduli, dei gestionali e degli export — non veniva vista dalla regex. Senza la
rete regex resta il solo modello, che su quella forma sbaglia i confini:

    HK-105-NS  ->  "...ha registrato HK-[TARGA_1]0[TARGA_2]-[TARGA_3] alle ore..."

Il documento resta insieme **leggibile** (la coppia di lettere sopravvive) e **non
ripristinabile** (il dizionario non ricompone la targa).

Su 120 documenti con targa col trattino, contesti presi dallo stress test (`analyze()`,
modello `rizzo-pii-0.3B`): **8 targhe intere in chiaro e 20 sbriciolate come sopra** — il
23% — contro **0 e 0** dopo la modifica. Le forme `AB123CD` e `AB 123 CD` erano e restano a 0.

Con `src/training/evaluate_targa_stress.py` sullo stress test (300 righe, 200 targhe,
tre varianti identiche tranne la forma), modello+regex:

| forma | prima | dopo |
|---|---:|---:|
| `AB123CD` | R 1,000 · F1 0,800 | invariata |
| `AB 123 CD` | R 1,000 · F1 0,800 | invariata |
| **`AB-123-CD`** | **R 0,280 · F1 0,165** | **R 1,000 · F1 0,800** |
| mix delle tre (come il baseline) | R 0,910 · P 0,593 · F1 0,718 | **R 1,000 · P 0,667 · F1 0,800** |

Sale anche la precisione, perché le span sbagliate del modello vengono sostituite da quella
esatta della regex.

Falsi positivi: **0 match nuovi** su 120.911 testi reali di Ai4Privacy (tutte le lingue) e su
100.000 atti legali sintetici senza targa; 0 entità di altri tag toccate su 20.000 documenti;
costo di scansione invariato. Sullo stress test i documenti con falso positivo restano
100/100 sul mix e sulle forme compatta e a gruppi; sulla variante tutta col trattino passano
da 70/100 a 100/100, perché i codici a forma di targa col trattino ora vengono redatti come
già oggi lo sono quelli compatti (`PR450AB`). La regex non distingue una targa da un codice
che ne ha la forma in nessuna delle due scritture, e per un anonimizzatore sovra-redigere è
la direzione sicura.

Limite: `\b` tratta il trattino come confine, quindi una forma di targa **dentro** un codice
più lungo col trattino (`PROT-2024-AB-123-CD-XY`) viene ritagliata. Nei 120.911 testi reali
non se ne trova nessuna.
## 2026-08-03 — Codice fiscale omocodico: riconosciuto dalla rete regex, prodotto dal sintetico

Un codice fiscale **omocodico** finiva in chiaro nel testo anonimizzato.

Quando due persone otterrebbero lo stesso codice, l'Agenzia delle Entrate ne differenzia uno
sostituendo le cifre con una lettera a partire da destra (`0=L 1=M 2=N 3=P 4=Q 5=R 6=S 7=T 8=U
9=V`) e ricalcolando il carattere di controllo. Quello che ne esce è un codice fiscale valido, e
sui documenti compare come qualsiasi altro. In Italia i casi sono circa 24.000, con circa 1.400
nuovi ogni anno, concentrati proprio negli atti anagrafici e fiscali.

Il detector `CF` pretendeva cifre in posizione fissa
(`[A-Za-z]{6}\d{2}[A-Za-z]\d{2}[A-Za-z]\d{3}[A-Za-z]`), quindi un codice omocodico non diventava
nemmeno candidato. `cf_ok()` lo avrebbe validato senza modifiche, ma non veniva mai chiamato.

**1. Detector** (`app.py`). Una seconda voce `CF` in `DETECTORS` accetta `[\dLMNPQRSTUV]` nelle
sette posizioni numeriche. È l'unica voce `CF` con `strict=True`: sulla forma ordinaria si continua
a redigere anche quando il checksum fallisce (comportamento invariato), mentre la forma allargata da
sola non basta a decidere, perché una parola di sedici lettere può combaciare. Lì si redige solo con
il checksum valido.

**2. Sintetico** (`generate_synthetic_pii.py`). `codice_fiscale()` accetta `omocodia=n`, cioè quante
cifre sostituire, e `cf_piece()` ne produce una quota (`OMOCODIA_RATE = 0.05`). La quota non imita
la frequenza reale: a quella frequenza il modello non ne incontrerebbe nessuno. Il carattere di
controllo si calcola dopo la sostituzione, come fa l'Agenzia.

Il punto cieco stava anche a monte del detector: il generatore non aveva mai prodotto un codice
omocodico, quindi il training non ne conteneva e nessun benchmark del progetto poteva accorgersene.
Il `CF` 567/567 della valutazione indipendente in #18 è misurato su una distribuzione che esclude il
caso che fallisce.

**3. Test** (`tests/test_cf_omocodia.py`). Dieci test senza dipendenze esterne, che coprono le sette
profondità di sostituzione, l'ordine da destra, la tabella di conversione e il fatto che la forma
ordinaria si comporti esattamente come prima. Il checksum è riverificato da un'implementazione
scritta nel test e non importata dal generatore, altrimenti direbbe solo che il generatore concorda
con se stesso. I detector vengono letti da `app.py` con `ast` invece che importati: `app.py`
costruisce la pipeline del modello a import-time, e importarlo vorrebbe dire scaricare i pesi per
provare una regex.
## 2026-08-03 — Augment: il secondo frammento cadeva dentro il primo (`augment_real_pii.py`)

`augment()` ricalcolava i confini di frase **dopo ogni inserimento**. Ma `sentence_boundaries()`
considera confine ogni `.` o `;` etichettato `O`, e i frammenti ne contengono: il punto di
`P.IVA`, di `prot. n.`, di `C.F.`. Così il secondo frammento veniva inserito **dentro** il
primo, spezzandolo:

    frammento: 'R . G . n . 15592 / 2018'
    risultato: '... settembre 6º , 1961 R . G . n . IBAN IT31A9653013434814655221101 15592 / 2018'

Le etichette BIO restano valide — l'entità non viene tagliata — ma il contesto sì: il modello
vede «P.» seguito da un IBAN e impara l'associazione sbagliata, proprio sui tag che l'augment
serve a insegnare.

Ora le posizioni si scelgono **una volta sola** sul testo originale e si inserisce da destra a
sinistra, così gli indici già scelti restano validi.

Misurato su 40000 righe generate dalle frasi reali italiane di Ai4Privacy, verificando che i
token di ogni frammento inserito restino contigui nella riga prodotta:

| | prima | dopo |
|---|---:|---:|
| frammenti spezzati, k=2 | 9,87% | **0** |
| frammenti spezzati, k=3 | 14,04% | **0** |
| righe con almeno un frammento spezzato (`--max-inject 2`, il default) | 9,67% | **0** |

Numero di frammenti inseriti, lunghezze e validità BIO invariati (0 anomalie). Per avere
effetto va rigenerato l'augment: `python src/data_pipeline/augment_real_pii.py -n 40000`.
## 2026-08-03 — I sintetici scrivevano il nome in un ordine solo (issue #40)

`full_name()` e `role()` producevano **sempre** `Nome Cognome`: su 20.000 chiamate, 100%.
Ma negli atti, nei moduli e nelle intestazioni il nome si scrive anche `Cognome Nome`
(«Egr. Rossi Mario»), e il modello quell'ordine non lo ha mai visto.

Effetto misurato su `rizzo-pii-0.3B` con `analyze()`, stessi nomi e stesse frasi, cambiato
solo l'ordine — «in chiaro» = almeno metà del nome ancora leggibile dopo l'anonimizzazione:

| | `Mario Rossi` | `Rossi Mario` |
|---|---:|---:|
| frasi con appellativo (`Egr.`, `Spett.le`, `Gentile`) | 2,5% (8/320) | **27,8% (89/320)** |
| frasi senza appellativo | 0,0% (0/640) | **4,2% (27/640)** |

    'Egr. Coppola Dario'   ->  'Egr. Coppola [FULLNAME_1],'
    'Brambilla Ilaria'     ->  'Brambilla [FULLNAME_1], residente in [STREET_1]...'

Ora il 30% dei nomi sintetici esce in ordine invertito (`INVERTED_NAME_P`), con le label
`SURNAME`/`GIVENNAME` scambiate di conseguenza — la tassonomia non cambia, `normalize_labels()`
li fonde in `FULLNAME` in entrambi i casi. Non 50%: nella prosa l'ordine diretto resta il più
frequente, l'inverso domina solo in intestazioni ed elenchi.

Verificato sul generatore: 70,3% / 29,7% su 20.000 nomi, 0 label scambiate su 5.000, e su
20.000 documenti 0 sequenze BIO non valide e 0 offset sbagliati. **Per avere effetto serve
rigenerare i sintetici e riaddestrare** (come per la fix `PROVINCE`):

```powershell
python src/data_pipeline/generate_synthetic_pii.py -n 200000 --out dataset/synthetic/synthetic_pii_it_200k.jsonl
python src/training/train_pii.py --type full
```
## 2026-07-31 — Detector regex DATE e DOCID nell'app (niente più frammentazione)

Il modello da solo frammentava date e numeri di registro in più span, lasciando
**caratteri in chiaro** nel testo anonimizzato (es. `12/06/2025` → `[DATE_1][DATE_2]2[DATE_3]`,
`R.G. 1234/2024` → quattro frammenti + `4` finale scoperta) e corrompendo il ripristino
(`1234/202` al posto di `1234/2024`). Aggiunti in `src/app/app.py` due detector
deterministici alla rete regex+checksum (stesso meccanismo di CF/IBAN, priorità sul modello):

- **`DATE`**: date numeriche (`12/06/2025`, `12-06-25`, `12.06.2025`) e letterali (`12 giugno 2025`)
- **`DOCID`**: `R.G.`/`RG`/`R.G.N.R.`, `Prot.`/`protocollo`, `Rep.`/`repertorio` + numero (con anno opzionale)

Nessun impatto su training e pipeline dati.
## 2026-08-03 — Fix allineamento colonne su paste Excel/TSV (issue #54)

Incollando un intervallo multi-riga/multi-colonna da Excel, il testo anonimizzato
usciva con celle "sfasate": frammenti di placeholder mescolati a pezzi del valore
originale (`VER[FULLNAME_2]`, `[DATE_1][DATE_2]26`, `13[BUILDINGNUM_1]2`).

**Causa**: non era l'ordine di sostituzione dei placeholder (`analyze()` ricostruiva
già il testo in un unico pass sugli offset). Su TSV densi il modello spezza spesso
le entità a metà token; il merge greedy teneva i frammenti non sovrapposti e la
sostituzione lasciava residui nella stessa cella.

**Fix** (`src/app/app.py`): prima del merge, `_snap_to_token_spans()` espande gli
span `source=modello` ai confini dei token `\S+` che sovrappongono. Frammenti nello
stesso token collassano e ne resta uno. La rete regex non viene snappata (span già
precisi; allargarli a `\S+` ingloberebbe punteggiatura, es. la virgola dopo un CF).
Regressione in `tests/test_tsv_anonymize.py` con l'esempio dell'issue. Nessun impatto
sul training.
## 2026-07-30 — I template si possono scrivere con un LLM **locale** (senza chiave Gemini)

Per contribuire dati serviva una chiave Google, e i prompt uscivano dalla macchina: attrito
d'ingresso per chi vuole aiutare, e una stonatura in un progetto il cui punto è **non mandare
niente a terzi**. `llm_template_bank.py` ha ora un secondo backend: se è impostata
**`LLM_BASE_URL`** (endpoint OpenAI-compatibile — llama.cpp server, Ollama, vLLM, LM Studio) i
template li scrive quel modello, in locale. Senza la variabile nulla cambia: si usa Gemini
esattamente come prima.

`call_llm()` smista tra i due backend; `backend_name()` lo stampa nei log; `have_backend()`
sostituisce il controllo della sola `GEMINI_API_KEY` in `contribute_dataset.py`, che ora spiega
entrambe le strade. Le guardie sui template (segnaposto ammessi, nomi inline) sono le stesse:
il testo di un modello locale passa gli stessi controlli.

**Dettaglio non ovvio, costato una diagnosi:** un modello *reasoning* servito in locale può
mettere **tutto** l'output in `reasoning_content` e restituire `content` **vuoto** (visto con
gemma-4-12B su llama.cpp: 175 s di pensiero, zero testo). La richiesta manda quindi
`chat_template_kwargs: {enable_thinking: false}` e, per sicurezza, accetta `reasoning_content`
come ripiego.

**Nuova guardia `non_latin_char()`** in `clean_and_validate()`: un modello locale quantizzato può
infilare un **ideogramma** in mezzo alla prosa italiana (`"oltre a槽 interessi"`), e il template
passava tutti i controlli esistenti — il carattere finiva poi in **ogni** esempio generato da quel
template (visto: 87 righe su 5.000 da un solo template). Ora un template con caratteri non latini
viene scartato. La guardia è utile anche col backend Gemini, ma è coi modelli locali che il caso
si presenta davvero.
## 2026-07-30 — `contribute_dataset.py`: scrittura incrementale invece di accumulo in RAM

`generate()` accumulava **tutte** le righe in una lista e solo alla fine `write_local()` le
scriveva. Con `MAX_N = 200_000` e template lunghi — documenti interi, non frasi: ~4-5 KB per riga —
significa ~1 GB di JSON come oggetti Python, cioè diversi GB di heap, prima che venga scritto il
primo byte. Su una macchina che stia già facendo altro (nel caso reale: server LLM locali che
occupavano 22 GB su 30) il processo va in swap o viene ucciso, e si perde tutta la generazione.

Ora le righe vengono scritte **mano a mano** su un file temporaneo, rinominato alla fine col numero
di righe valide (che si conosce solo al termine, perché il self-check può scartarne). La memoria
resta costante qualunque sia `--n`: misurato su 20.000 righe, **picco 25 MB** invece di ~1 GB, in
2,3 s. Progresso stampato ogni 25.000 righe. `write_local()` è stata rimossa: non serviva più.

Nessun cambio di formato né di interfaccia: stessi argomenti, stesso nome di file finale.
## 2026-07-30 — Una label sconosciuta in un contributo aggiunge una classe al modello, in silenzio

`train_pii.py` costruisce la tassonomia **dai dati**: `label_set` è l'unione delle label presenti
in train + validation e `num_labels = len(label_list)` (righe 315-319). `normalize_labels()` lascia
passare invariata ogni label che non sia in `TAG_MAP` (`TAG_MAP.get(l[2:], l[2:])`).

Conseguenza: un file contribuito che contenga una label non prevista — anche solo un errore di
battitura, `CREDITCARD` invece di `CREDITCARDNUMBER`, `FULLNAM` invece di `FULLNAME` — **non produce
alcun errore**. Diventa una classe nuova della testa di classificazione, con dati di training e zero
support in validation: invisibile nelle metriche, e le percentuali per-tag pubblicate non sono più
confrontabili coi run precedenti. Un cambio di tassonomia può quindi avvenire come effetto
collaterale di un upload, mentre `docs/TASSONOMIA_TAG.md` e `CONTRIBUTING.md` lo descrivono
giustamente come una decisione deliberata (si edita solo `TAG_MAP`/`DROP_TYPES`).

`contribute_dataset.py` ora rifiuta le righe con label fuori dai **22 tag finali** o dai tag grezzi
che `TAG_MAP` sa rimappare, controllando sia `entities` sia `bio_labels`. Il messaggio d'errore
rimanda a `docs/TASSONOMIA_TAG.md`. Chi vuole davvero proporre un tag nuovo apre una PR sul codice,
che è dove la decisione va discussa: cambia la dimensione della testa, impone un riaddestramento e
invalida il confronto con le metriche pubblicate.

---

## 2026-07-30 — Forme nuove sotto `DOCID`: CIG, CUP, polizza, matricola (nessun tag nuovo)

Allargando i tipi di documento oltre gli atti civili compaiono identificativi che il modello non
ha **mai** visto: il **CIG** e il **CUP** di un appalto, il numero di **polizza** in un sinistro, la
**matricola INPS** in un rapporto di lavoro.

Non servono tag nuovi, e questa è la parte importante: identificano una *procedura*, un *contratto*
o una *posizione* — non l'identità di una persona — quindi hanno la stessa politica di mascheramento
di `DOCID`, su cui `TAG_MAP` li rimappa al caricamento. Nessun cambio di `num_labels`, nessun
riaddestramento imposto, metriche pubblicate ancora confrontabili. Il numero previdenziale
**personale** resta invece su `ID_DOC` via `SOCIALNUM`: è un documento della persona, non un codice
di procedura.

Quello che cambia è la **forma**, ed è il punto: oggi `DOCID` conosce solo `NNNN/AAAA` e cifre nude.
Un CIG è alfanumerico a 10 caratteri (`9MUGDORPHV`), un CUP a 15, una polizza ha spesso lettere e
barre (`AB/1234567`), una matricola 10 cifre. Sono grafie che in produzione oggi passerebbero
inosservate. Aggiunti i quattro generatori, gli slot in `ALLOWED_SLOTS`/`SLOT_HINTS` e 5 template
built-in (procedura aperta, denuncia di sinistro, comunicazione di assunzione, reclamo su polizza,
determina a contrarre).

Questa voce dipende dalla validazione della tassonomia (voce sotto): le quattro label grezze vanno
aggiunte all'insieme ammesso, altrimenti il validatore le rifiuta — che è esattamente il
comportamento desiderato per una label non prevista.
## 2026-08-01 — Banca template offline (+60 template, senza Gemini)

Nuovi script `author_templates.py` e `author_templates2.py` (root del repo): scrivono
template legali italiani con **soli segnaposto** `{SLOT}` (nessuna PII reale), seguendo il
principio *"LLM autore, codice etichettatore"*. I template sono validati con la **guardia del
repo** (`llm_template_bank.clean_and_validate` + slot ∈ `generate_synthetic_pii.SLOTS`, niente
nomi inline) e accodati a `dataset/synthetic/legal_templates.json`.

Motivazione: consentono di **arricchire il pool offline da 25 a 85 template senza
`GEMINI_API_KEY`**, aumentando la varietà strutturale (incl. slot lista `NAMELIST`/`ORGLIST`/
`MIXEDLIST` e `PROVINCE`) per mitigare l'overfit strutturale sui tag IT-legali rari
(`CATASTO`/`DOCID`/`CF`/`TARGA`). Complementare al percorso Gemini raccomandato in
`CONTRIBUTING.md`, non sostitutivo. Nessun impatto sul training.
## 2026-07-31 — Esempi con checksum non validi + fix smoke test

Gli esempi CF/PIVA nella documentazione non superavano i validatori del progetto
(`cf_ok`/`piva_ok`), in contraddizione con il claim "checksum matematicamente validi".

- **CF `RSSMRA85H12F205Z` → `RSSMRA85H12F205Y`** e **`RSSMRA85M01H501Z` → `RSSMRA85M01H501Q`**:
  cifre di controllo ricalcolate con l'algoritmo ufficiale (le vecchie fallivano `cf_ok`).
- **PIVA `12345678901` → `12345678903`**: la vecchia falliva `piva_ok` e, essendo il detector
  PIVA `strict=True`, **non sarebbe stata anonimizzata** dalla rete regex se presentata in un
  testo (l'avrebbe presa solo il modello).
- **`smoke_app.py`**: `r["censored_text"]` → `r["anonymized_text"]` (chiave reale di `analyze()`;
  lo smoke test crashava con KeyError).
- Aggiornati README, docs/TASSONOMIA_TAG.md, docs/FORMATO_DATI.md, docs/index.html,
  report/rizzo-pii.typ. Il PDF compilato (`report/rizzo-pii-report.pdf`) va rigenerato con typst.

Nessun impatto su training e pipeline dati.

---

## 2026-06-30 — Porta del backend 5000 → 5005 (conflitto AirPlay su macOS)

Gli utenti macOS vedevano una **pagina bianca**: la porta **5000** è occupata di default
dall'**AirPlay Receiver** (ControlCenter), quindi il WebView Tauri si collegava al servizio
sbagliato. Backend spostato su **5005** (`app.py`, `serve.py`, `desktop_app.py` con default
`PII_PORT=5005`; `lib.rs` `ADDR`/`URL` aggiornati). Override sempre possibile con la env
`PII_PORT`. Nessun impatto sul training. Richiede rebuild/ri-notarizzazione del bundle macOS.

---

## 2026-06-28 — App di anonimizzazione: revisione completa + app desktop Tauri

Riscrittura dell'app locale (`src/app/`) e nuovo packaging desktop. Nessun impatto su training.

**1. Anonimizzazione reversibile** (`app.py`). Ogni PII riceve un **ID univoco** (`[FULLNAME_1]`,
`[IBAN_1]`…); valori identici condividono lo stesso ID → l'LLM resta coerente e il **reverse è 1:1**.
Si genera un **dizionario locale** `{placeholder → valore}` scaricabile in `.json`; nuovo tab
**"Ripristina"** che rimette i valori veri nella risposta dell'LLM (matching tollerante a parentesi
alterate / grassetto markdown). Tutto in locale.

**2. Rete regex + checksum** a supporto del modello (`detect_regex` + `_merge`). Detector per
EMAIL/TELEFONO/IBAN/CF/PIVA/carta/importo/targa. IBAN/PIVA/carta richiedono il **checksum valido**
(mod-97 / Luhn) per non avere falsi positivi; il CF si redige sulla sola forma (molto specifica) e
prende il ✓ solo se il checksum passa. Priorità in caso di sovrapposizione: **checksum-valido ›
regex › modello** (risolve la frammentazione di CF/IBAN del modello).

**3. UI rifatta** (tema chiaro, flusso a 2 step, highlight a colori per tag, hover col valore
originale, legenda cliccabile, drag&drop PDF). **Fix layout**: altezza fissa a finestra → lo scroll
avviene **dentro la textarea e l'anteprima**, non sulla pagina.

**4. Mascotte** (il riccio): logo header + favicon (`mascot_shield`) ed empty state (`mascot_doc`),
serviti da `/assets/` con fallback emoji. Asset in `src/app/assets/`.

**5. App desktop Tauri** (`tauri/`). Architettura **sidecar**: il backend Python/Flask
(`serve.py`, headless) è impacchettato con PyInstaller (`build_sidecar.spec`, CPU, ~1,8 GB col
modello) in `tauri/src-tauri/backend/`; la finestra nativa **Rizzo PII** (WebView2) lo lancia come
processo figlio, attende il server su `127.0.0.1:5000`, mostra l'UI e lo termina alla chiusura.
Splash con badge **UE / GDPR compliant**, **versione** (iniettata da Rust dalla config) e crediti
nell'app (Simone Rizzo · Rizzo AI Academy). `npx tauri build` → **installer NSIS per-utente**
(`Rizzo PII_1.0.0_x64-setup.exe`, ~1,3 GB, non firmato → avviso SmartScreen atteso).

**6. Pulizia repo.** Rimossi output/cache rigenerabili: vecchia build PyInstaller `dist/`, intermedi
`build/`, `__pycache__/`, `_archive/`, e log W&B stray in `src/training/`. `.gitignore` esteso agli
artefatti Tauri. README/CLAUDE/BUILD aggiornati.

---

## 2026-06-28 — Primo run grande `rizzo-pii:0.3B`: risultati e fix PROVINCE

Primo training completo (1 epoca, ~1h40, BATCH 16 ×2). Modello salvato in
`models/rizzo-pii-0.3B/`. Valutazione per-tag su `validation_real.jsonl` (nuovo
`src/training/evaluate_pii.py`, report in `experiments/full_run/eval_validation.*`):

- **F1 micro (overall) = 0,977** · precision 0,989 · recall 0,965 · token-acc 0,997. Forte.
- Quasi tutti i tag 0,95-1,00; `CATASTO`/`CF`/`PIVA`/`ID_DOC`/`DOCID`/`GENDER`/`TARGA` = 1,000.
- **`PROVINCE` = 0,000** (support 400): unico fallimento totale.

Causa-radice (diagnosticata): nei sintetici `PROVINCE` appare **quasi solo** come `Citta' (XX)`
(sigla tra parentesi dopo una città), e nell'**augment era del tutto assente** (0 occorrenze) —
l'unico tag IT-only mai mostrato in testo reale con connettori vari. La validation la testa come
`in provincia di XX` / `prov. XX` → contesto mai visto → il modello predice `O`. Overfit
strutturale puro (gli altri 8 tag iniettati stanno nell'augment → fanno ~1,0).

Fix applicato: aggiunti snippet `PROVINCE` a `INJECTION_SNIPPETS` in `augment_real_pii.py`
(`in provincia di {PROVINCE}`, `prov. {PROVINCE}`, `Prov. di {PROVINCE}`, `in provincia ({PROVINCE})`).
**Per avere effetto serve rigenerare l'augment + riaddestrare** (vedi comandi sotto).
Nota pratica: in produzione `PROVINCE` è un set chiuso (~110 sigle valide) → catturabile con
gazetteer/regex nella rete di sicurezza, quindi è il tag meno critico da sbagliare.

Inoltre: il salvataggio di `metrics.{json,txt}` ora avviene anche per il run **full** (prima
solo subset) → i prossimi run grandi scrivono le metriche in `experiments/full_run/`.

Rigenerare + riaddestrare per la fix PROVINCE:
```powershell
python src/data_pipeline/augment_real_pii.py -n 40000 --out dataset/synthetic/synthetic_pii_it_realaug.jsonl
python src/data_pipeline/build_subset.py        # opz., aggiorna i subset
python src/training/train_pii.py --type full
```

---

## 2026-06-28 — VRAM al limite durante il run grande: BATCH 16 + accumulo gradiente

Sintomo (run grande, osservato): ETA ~1h che di colpo schizza a ~23h in concomitanza col
caricamento dei batch lunghi. Diagnosi con `nvidia-smi` durante il training: **memoria GPU a
16006/16311 MiB (98%, satura)**. Causa: a `BATCH=24`/`MAX_LEN=768` i batch di documenti lunghi
(raggruppati da `group_by_length`) chiedono ~12 GB di attivazioni; con la VRAM già piena — anche
per le app desktop che usano la GPU (Chrome, WhatsApp, Claude, ecc., ~1-2 GB) — l'allocatore CUDA
va in thrashing sui cambi di batch. (RAM di sistema 51 GB: non è quello il limite.)

Fix:
- `BATCH` 24 → **16**: picco attivazioni ~8-9 GB, margine ampio anche col desktop sulla GPU.
- `gradient_accumulation_steps = 2` (`GRAD_ACCUM`): **batch effettivo 32**, a costo VRAM di 16
  (qualità del gradiente invariata/migliore, niente thrashing).
- `EVAL_EVERY` ora calcolato sugli **step ottimizzatore** (`microbatches // GRAD_ACCUM`), così
  l'eval intermedia resta a ~4 valutazioni reali.

Consiglio operativo: chiudere le app che usano la GPU (Chrome/WhatsApp/Video) per liberare 1-2 GB.

---

## 2026-06-28 — Flag `--type {full,subset}` per scegliere il run

La modalità si seleziona da riga di comando invece che con la variabile d'ambiente:
`python src/training/train_pii.py --type full` (default) o `--type subset`. Per compatibilità
`PII_SUBSET=1` continua a forzare la modalità subset. Implementato con `argparse` (parse_known_args)
in cima allo script.

---

## 2026-06-28 — Iperparametri di training: warmup, weight decay, eval intermedia

Tre fix standard al `TrainingArguments` del run grande, decisi prima del primo run completo
di `rizzo-pii:0.3B`. Applicati anche al subset (modalità `PII_SUBSET=1`).

| Modifica | Prima | Dopo | Perché |
|---|---|---|---|
| `warmup_ratio` | assente (0) | **0.05** | ~5% di step di riscaldamento (~1.300 su ~27k). La testa di classificazione è inizializzata da zero: partire a LR pieno destabilizza i primi step. È la mancanza più importante. |
| `weight_decay` | 0.0 | **0.01** | Regolarizzazione AdamW canonica per il fine-tuning di transformer. Piccolo guadagno atteso, rischio nullo. |
| `eval_strategy` | `"no"` | `"steps"`, `eval_steps = steps_per_epoch // 4` | ~4 valutazioni (solo `eval_loss`) durante l'epoca → su W&B si vede la curva **train-vs-val** e si colgono overfit/anomalie senza aspettare la fine del run (4-5h). Le metriche **P/R/F1 entity-level restano calcolate ALLA FINE** (sezione 6 dello script), come prima. |

**Costo dell'eval intermedia**: trascurabile. ~4 pass forward sulla validation (7k righe, run
grande) a `EVAL_BATCH=64` → ~minuto a valutazione, contro 4-5h di training.

**Note di implementazione**:
- `EVAL_EVERY = max(1, steps_per_epoch // 4)`: cadenza relativa, così vale sia per il run grande
  (~27k step → eval ogni ~6.700) sia per il subset (313 step → eval ogni ~78).
- `save_strategy="no"` invariato: niente checkpoint su disco, niente selezione del best model.
  L'eval intermedia serve solo a **osservare** la curva, non a fare early-stopping.
- Il plot di fine run continua a usare solo i punti di *train* loss (le voci di eval nel
  `log_history` hanno chiave `eval_loss`, non `loss`, quindi non inquinano il plot).
- `EVAL_BATCH` 64 → **32**: con l'eval ora *durante* il training (optimizer residente in VRAM),
  un batch di eval 64×768 rischiava OOM. 32 lo evita; l'eval è infrequente, costo trascurabile.

**LR lasciato a 5e-5**: scelta sicura per mmBERT/ModernBERT. Da rivedere solo guardando W&B.

### Da valutare DOPO il primo baseline (non ancora applicati)
Decisioni rimandate, da prendere guardando le metriche **per-tag** su W&B:
- `EPOCHS=2` se a fine epoca 1 la val F1 sta ancora salendo (occhio all'overfit sui sintetici).
- `gradient_accumulation_steps=2` (batch effettivo 48) per gradienti più lisci, costo ~nullo.
- `LR=8e-5` se converge lento; `3e-5` se instabile.
- Pesi di classe / focal loss se i tag rari (`TARGA`, `CREDITCARDNUMBER`) hanno recall basso
  (sbilanciamento FULLNAME ≫ CREDITCARDNUMBER ~66×).

> ⚠️ Il subset 10k **non** è il banco per tunare LR/epoche: le dinamiche (numero di step ~30×
> minore, regime di scheduler diverso) non rispecchiano 645k×1epoca. Serve solo a validare la
> pipeline. Il tuning vero si fa sul run grande osservando W&B.

---

## 2026-06-28 — Performance VRAM: fix del thrashing a MAX_LEN 768

Diagnosi (misurata con micro-benchmark): a `MAX_LEN=768` un batch denso da 32 usa **15,5 GB su
17,1** → l'allocatore CUDA, vicino al tetto, libera/ri-alloca blocchi grossi a ogni batch lungo
(padding dinamico) causando **thrashing**: primi 2 step veloci, poi 24-37 s/step (~3h per 10k).
L'attenzione era già `sdpa` (non era quello il problema).

Fix applicati:
- `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` (impostato in cima allo script, prima di
  importare torch) — riduce la frammentazione. Vale per tutti i run.
- `BATCH` 32 → **24** per il run grande (margine VRAM).
- `group_by_length=True` + `LengthGroupedTrainer`: raggruppa sequenze di lunghezza simile (meno
  padding sprecato, batch a memoria uniforme). Usa **lunghezze precalcolate** (conteggio parole)
  per non ri-tokenizzare il dataset lazy — il difetto del `group_by_length` standard.
- Modalità SUBSET: `MAX_LEN=256`, `BATCH=32` → smoke test da ~3 min (era ~3h).

Risultato subset: training in ~108 s, VRAM picco 9,2 GB.

---

## 2026-06-28 — Subset rappresentativi per smoke test/tuning

Nuovo `src/data_pipeline/build_subset.py`: genera `dataset/subsets/train_subset_10k.jsonl` e
`val_subset_5k.jsonl`, stratificati per `(fonte × lingua)` + floor sui tag rari (proporzionale +
floor). Attivati nel training con `PII_SUBSET=1` → artefatti in `experiments/subset_smoke/`.
Servono a validare la pipeline e fare cicli rapidi prima del run grande.

---

## 2026-06-28 — Riorganizzazione della repo

Struttura professionale: codice in `src/{data_pipeline,training,inspect,app}/`, dati in
`dataset/{raw,synthetic,processed,validation,subsets}/`, modelli in `models/<versione>/`,
artefatti dei run in `experiments/<run>/`, documentazione in `docs/`. Tutti i path negli script
sono assoluti (risolti da `__file__`): girano da qualsiasi CWD. Modello di produzione rinominato
`models/rizzo-pii-0.3B` (precedente conservato in `models/pii_model_legacy`). `build.spec`,
`app.py`, `.gitignore` e i doc aggiornati di conseguenza. Dettaglio struttura in
[../README.md](../README.md).
