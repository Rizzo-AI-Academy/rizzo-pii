# La suite in tests/ con le dipendenze dell'app: girano anche i test che la CI su GitHub
# salta perche' non le installa. Il modello non serve.
{
  lib,
  stdenvNoCC,
  python3,
  writeTextDir,
  rizzo-pii,
}:

let
  # I test che importano app.py usano pesi finti, ma app.py fa comunque `import torch`
  # per sapere se c'e' una GPU. Questo sostituto evita di scaricare torch.
  torchFinto = writeTextDir "torch.py" ''
    class cuda:
        @staticmethod
        def is_available():
            return False
  '';
in
stdenvNoCC.mkDerivation {
  name = "rizzo-pii-tests";

  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../src
      ../tests
      ../reports
    ];
  };

  nativeBuildInputs = [ (python3.withPackages rizzo-pii.pythonDeps) ];

  buildPhase = ''
    runHook preBuild
    export HOME=$TMPDIR PYTHONPATH=${torchFinto}
    python -m unittest discover tests
    runHook postBuild
  '';

  installPhase = "touch $out";
  dontFixup = true;
}
