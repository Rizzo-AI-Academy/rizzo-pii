# services.rizzo-pii: l'API come servizio di sistema, senza accesso alla rete.
#
# La porta la apre systemd (rizzo-pii.socket) e la passa al servizio, che gira in un
# namespace di rete vuoto (PrivateNetwork) e non puo' creare socket di nessun tipo
# (RestrictAddressFamilies=none), neanche verso i servizi locali che la rete ce l'hanno,
# come nscd per il DNS. Risponde a chi si collega, ma non puo' contattare nessuno.
self:
{
  config,
  lib,
  pkgs,
  ...
}:

let
  cfg = config.services.rizzo-pii;
in
{
  options.services.rizzo-pii = {
    enable = lib.mkEnableOption "rizzo-pii, anonimizzazione locale dei dati personali";

    package = lib.mkOption {
      type = lib.types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.rizzo-pii;
      defaultText = lib.literalExpression "rizzo-pii.packages.\${system}.rizzo-pii";
      description = "Pacchetto da usare.";
    };

    host = lib.mkOption {
      type = lib.types.str;
      default = "127.0.0.1";
      example = "[::1]";
      description = ''
        Indirizzo IP su cui ascoltare; gli IPv6 vanno fra parentesi quadre.
        L'API non ha autenticazione: fuori da localhost serve un proxy che la aggiunga.
      '';
    };

    port = lib.mkOption {
      type = lib.types.port;
      default = 5005;
      description = "Porta su cui ascoltare.";
    };

    openFirewall = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "Apre la porta nel firewall.";
    };

    environment = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = { };
      example = {
        PII_EXCLUDE_TAGS = "AGE,GENDER";
        PII_MAPPING = "0";
      };
      description = ''
        Variabili d'ambiente dell'app. Hanno la precedenza sulle preferenze salvate
        dall'interfaccia in `/var/lib/rizzo-pii/prefs.json`.
      '';
    };
  };

  config = lib.mkIf cfg.enable {
    assertions = [
      {
        # Senza questo controllo l'errore arriverebbe solo all'avvio del socket.
        assertion = builtins.match "[0-9]+([.][0-9]+){3}|[[][0-9a-fA-F:.]+[]]" cfg.host != null;
        message = "services.rizzo-pii.host: serve un IPv4 o un IPv6 fra parentesi quadre, non \"${cfg.host}\".";
      }
    ];

    networking.firewall.allowedTCPPorts = lib.mkIf cfg.openFirewall [ cfg.port ];

    systemd.sockets.rizzo-pii = {
      description = "rizzo-pii (socket)";
      wantedBy = [ "sockets.target" ];
      listenStreams = [ "${cfg.host}:${toString cfg.port}" ];
      # Permette l'avvio anche se l'indirizzo non e' ancora assegnato all'interfaccia.
      socketConfig.FreeBind = true;
    };

    systemd.services.rizzo-pii = {
      description = "rizzo-pii, anonimizzazione locale dei dati personali";
      # Parte all'avvio, senza aspettare la prima richiesta: il modello va caricato.
      wantedBy = [ "multi-user.target" ];
      requires = [ "rizzo-pii.socket" ];
      after = [ "rizzo-pii.socket" ];
      # Se il modello non si carica, dopo qualche tentativo l'unita' risulta fallita.
      startLimitIntervalSec = 300;
      startLimitBurst = 3;

      environment = {
        # server_config.py scrive in $XDG_DATA_HOME/rizzo-pii, cioe' nella StateDirectory.
        XDG_DATA_HOME = "/var/lib";
        HOME = "/var/lib/rizzo-pii";
      }
      // cfg.environment;

      serviceConfig = {
        Type = "exec";
        ExecStart = lib.getExe' cfg.package "rizzo-pii-server";
        Restart = "on-failure";
        RestartSec = 5;

        DynamicUser = true;
        StateDirectory = "rizzo-pii";
        StateDirectoryMode = "0700";
        UMask = "0077";

        PrivateNetwork = true;
        RestrictAddressFamilies = "none";

        CapabilityBoundingSet = "";
        LockPersonality = true;
        MemoryDenyWriteExecute = true;
        NoNewPrivileges = true;
        PrivateDevices = true;
        PrivateTmp = true;
        PrivateUsers = true;
        ProtectClock = true;
        ProtectControlGroups = true;
        ProtectHome = true;
        ProtectHostname = true;
        ProtectKernelLogs = true;
        ProtectKernelModules = true;
        ProtectKernelTunables = true;
        ProtectProc = "invisible";
        ProtectSystem = "strict";
        RestrictNamespaces = true;
        RestrictRealtime = true;
        RestrictSUIDSGID = true;
        SystemCallArchitectures = "native";
        SystemCallFilter = [
          "@system-service"
          "~@privileged"
        ];
        # Un testo con dati personali non deve finire in un core dump.
        LimitCORE = 0;
      };
    };
  };
}
