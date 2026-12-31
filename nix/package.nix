# L'app e l'API, con i modelli gia' dentro: dopo la build non serve la rete.
#
#   rizzo-pii          server locale, stesse opzioni di `python src/app/app.py`
#   rizzo-pii-server   lo stesso servizio dietro gunicorn, come nel Dockerfile
{
  lib,
  stdenvNoCC,
  makeWrapper,
  python3,
  models,
}:

let
  # Solo il backend ONNX: niente torch ne' transformers, come nell'app impacchettata.
  pythonDeps =
    ps: with ps; [
      flask
      gunicorn
      numpy
      onnxruntime
      opencv4
      pyclipper
      pymupdf
      pyyaml
      tokenizers
    ];
  python = python3.withPackages pythonDeps;
in
stdenvNoCC.mkDerivation {
  pname = "rizzo-pii";
  inherit (lib.importJSON ../tauri/src-tauri/tauri.conf.json) version;

  src = lib.fileset.toSource {
    root = ../src/app;
    fileset = lib.fileset.fileFilter (f: !f.hasExt "pyc") ../src/app;
  };

  nativeBuildInputs = [ makeWrapper ];

  dontConfigure = true;
  dontBuild = true;

  installPhase = ''
    runHook preInstall

    app=$out/share/rizzo-pii
    mkdir -p "$app"
    cp -r . "$app/"
    cp ${./wsgi.py} "$app/wsgi.py"

    # --set-default: PII_MODEL_DIR e PII_OCR_MODELS restano sostituibili dall'utente.
    # onnxruntime di nixpkgs e' gia' compilato senza telemetria; la variabile copre
    # chi lo sostituisce con una build ufficiale.
    common=(
      --set-default PII_MODEL_DIR ${models}/${models.piiName}
      --set-default PII_OCR_MODELS ${models}/ocr
      --set ORT_DISABLE_TELEMETRY 1
      --set PYTHONDONTWRITEBYTECODE 1
      --set PYTHONUNBUFFERED 1
    )

    makeWrapper ${python}/bin/python "$out/bin/rizzo-pii" "''${common[@]}" \
      --add-flags "$app/app.py"

    # Un solo worker: ognuno terrebbe in memoria una copia del modello.
    # Se systemd passa un socket gia' aperto, gunicorn usa quello e ignora --bind.
    # L'indirizzo viene solo da PII_HOST e PII_PORT, non da config.json. Il ":-" conta:
    # con un PII_HOST vuoto gunicorn ascolterebbe su tutte le interfacce.
    makeWrapper ${python}/bin/gunicorn "$out/bin/rizzo-pii-server" "''${common[@]}" \
      --add-flags "--chdir $app --workers 1 --threads 4 --timeout 600 --graceful-timeout 30" \
      --add-flags '--no-control-socket --bind "''${PII_HOST:-127.0.0.1}:''${PII_PORT:-5005}"' \
      --add-flags wsgi:app

    runHook postInstall
  '';

  passthru = { inherit models pythonDeps; };

  meta = {
    description = "Anonimizzazione locale e reversibile dei dati personali nei testi italiani";
    homepage = "https://github.com/Rizzo-AI-Academy/rizzo-pii";
    # Il codice e' MIT, ma il pacchetto include PyMuPDF: vedi THIRD_PARTY_LICENSES.md.
    license = with lib.licenses; [
      mit
      agpl3Only
    ];
    mainProgram = "rizzo-pii";
    platforms = lib.platforms.linux ++ [ "aarch64-darwin" ];
  };
}
