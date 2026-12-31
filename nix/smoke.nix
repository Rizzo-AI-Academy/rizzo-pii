# Avvia i due comandi con i modelli veri e manda un testo e una scansione inventati.
{
  runCommand,
  python3,
  rizzo-pii,
}:

runCommand "rizzo-pii-smoke"
  {
    nativeBuildInputs = [
      (python3.withPackages rizzo-pii.pythonDeps)
      rizzo-pii
    ];
    __darwinAllowLocalNetworking = true;
  }
  ''
    export HOME=$TMPDIR
    python ${rizzo-pii}/share/rizzo-pii/make_scanned_pdf.py scansione.pdf
    python ${./smoke.py} scansione.pdf rizzo-pii rizzo-pii-server
    touch $out
  ''
