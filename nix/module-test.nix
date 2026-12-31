# Il servizio in una macchina virtuale: risponde, conserva le preferenze, non ha rete.
{
  testers,
  lib,
  runCommand,
  writeText,
  python3,
  rizzo-pii,
  module,
}:

let
  scansione = runCommand "scansione.pdf" {
    nativeBuildInputs = [ (python3.withPackages rizzo-pii.pythonDeps) ];
  } "python ${rizzo-pii}/share/rizzo-pii/make_scanned_pdf.py $out";

  # Gira con le stesse restrizioni del servizio: ogni strada verso l'esterno deve fallire.
  sonda = writeText "sonda.py" ''
    import socket

    def bloccata(nome, prova):
        try:
            prova()
        except OSError as e:
            print(f"bloccata: {nome}: {e}")
        else:
            raise SystemExit(f"NON bloccata: {nome}")

    def nscd():
        with socket.socket(socket.AF_UNIX) as s:
            s.connect("/run/nscd/socket")

    bloccata("TCP", lambda: socket.create_connection(("192.168.1.1", 80), timeout=5))
    bloccata("UDP", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
    bloccata("DNS", lambda: socket.getaddrinfo("esempio.invalid", 80))
    bloccata("nscd", nscd)
  '';
in

testers.runNixOSTest {
  name = "rizzo-pii-module";

  nodes.machine =
    { config, pkgs, ... }:
    {
      imports = [ module ];
      services.rizzo-pii.enable = true;
      systemd.services.sonda.serviceConfig =
        removeAttrs config.systemd.services.rizzo-pii.serviceConfig [
          "Restart"
          "RestartSec"
        ]
        // {
          Type = lib.mkForce "oneshot";
          ExecStart = lib.mkForce "${python3}/bin/python3 ${sonda}";
          StateDirectory = lib.mkForce "sonda";
        };
      specialisation.modello-rotto.configuration.services.rizzo-pii.environment.PII_MODEL_DIR =
        "/nessuno";
      environment.systemPackages = [ pkgs.jq ];
      virtualisation = {
        memorySize = 4096;
        cores = 2;
      };
    };

  testScript = ''
    import json

    machine.wait_for_unit("rizzo-pii.service")
    machine.wait_for_open_port(5005)

    # la richiesta resta in coda sul socket finche' il modello non e' caricato
    health = json.loads(machine.succeed("curl -fsS --max-time 600 http://127.0.0.1:5005/health"))
    assert health["backend"] == "onnx", health
    assert health["ocr"]["available"], health

    with subtest("il testo esce senza i valori"):
        out = machine.succeed(
            "curl -fsS --max-time 600 http://127.0.0.1:5005/analyze"
            " -H 'Content-Type: application/json'"
            " -d '{\"text\": \"Mario Rossi, CF RSSMRA85M01H501Q\"}' | jq -r .anonymized_text"
        )
        assert "[" in out and "Rossi" not in out and "RSSMRA85M01H501Q" not in out, out

    with subtest("una scansione passa dall'OCR con le restrizioni del servizio"):
        machine.succeed(
            "curl -fsS --max-time 900 -F file=@${scansione} -o /tmp/out.pdf http://127.0.0.1:5005/pdf"
        )
        out = machine.succeed(
            "curl -fsS --max-time 900 -F file=@/tmp/out.pdf http://127.0.0.1:5005/preview"
        )
        assert "FULLNAME_1" in out and "RSSMRA85H12F839X" not in out, out

    with subtest("le preferenze restano dopo un riavvio"):
        machine.succeed(
            "curl -fsS http://127.0.0.1:5005/settings -H 'Content-Type: application/json'"
            " -d '{\"excluded_tags\": [\"AGE\"]}'"
        )
        machine.succeed("systemctl restart rizzo-pii.service")
        health = json.loads(
            machine.succeed("curl -fsS --max-time 600 http://127.0.0.1:5005/health")
        )
        assert health["excluded_tags"] == ["AGE"], health

    with subtest("nessuna rete dentro il servizio"):
        pid = machine.succeed("systemctl show -P MainPID rizzo-pii.service").strip()
        links = json.loads(machine.succeed(f"nsenter -t {pid} -n ip -j link"))
        assert [link["ifname"] for link in links] == ["lo"], links
        routes = json.loads(machine.succeed(f"nsenter -t {pid} -n ip -j route"))
        assert routes == [], routes

    with subtest("il servizio non puo' contattare nessuno"):
        # senza restrizioni il socket di nscd risponde: la prova che segue ha senso
        machine.succeed(
            "${python3}/bin/python3 -c"
            " 'import socket; socket.socket(socket.AF_UNIX).connect(\"/run/nscd/socket\")'"
        )
        machine.succeed("systemctl start sonda.service")
        print(machine.succeed("journalctl -u sonda.service -o cat | grep bloccata"))

    with subtest("con un modello mancante il servizio risulta fallito"):
        machine.succeed(
            "/run/current-system/specialisation/modello-rotto/bin/switch-to-configuration test || true"
        )
        machine.wait_until_succeeds(
            "test \"$(systemctl show -P Result rizzo-pii.service)\" != success", timeout=300
        )
        machine.wait_until_succeeds("systemctl is-failed rizzo-pii.service", timeout=300)

    print(machine.succeed("systemd-analyze security rizzo-pii.service --no-pager | tail -1"))
  '';
}
