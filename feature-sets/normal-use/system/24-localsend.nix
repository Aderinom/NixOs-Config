# LocalSend, with its port open only while the app runs.
{
  config,
  lib,
  pkgs,
  vars,
  ...
}: let
  port = toString 53317;
  unit = "localsend-firewall.service";
  nft = lib.getExe pkgs.nftables;
  systemctl = "${config.systemd.package}/bin/systemctl";
  app = "${pkgs.localsend}/bin/localsend_app";

  # The port closes only when no other LocalSend instance runs.
  wrapper = pkgs.writeShellScript "localsend_app" ''
    close_port() {
      ${pkgs.procps}/bin/pgrep -f ${app} >/dev/null || ${systemctl} stop ${unit}
    }
    trap close_port EXIT
    trap exit INT TERM HUP

    ${systemctl} start ${unit}
    ${app} "$@"
  '';
in {
  programs.localsend = {
    enable = true;
    openFirewall = false;

    # The desktop entry runs `localsend_app` from PATH, so it gets the wrapper.
    package = pkgs.symlinkJoin {
      name = "localsend-${pkgs.localsend.version}";
      paths = [pkgs.localsend];
      postBuild = ''
        rm $out/bin/localsend_app
        cp ${wrapper} $out/bin/localsend_app
      '';
    };
  };

  # The NixOS firewall accepts each protocol and port in its `temp-ports` set.
  # A reload of nftables empties the set, so the unit restarts with it.
  systemd.services.localsend-firewall = {
    description = "Open the LocalSend port";
    after = ["nftables.service"];
    partOf = ["nftables.service"];
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
      ExecStart = "${nft} add element inet nixos-fw temp-ports '{ tcp . ${port}, udp . ${port} }'";
      ExecStop = "-${nft} delete element inet nixos-fw temp-ports '{ tcp . ${port}, udp . ${port} }'";
    };
  };

  # The wrapper runs as the user, so polkit lets the user start and stop the unit.
  security.polkit.extraConfig = ''
    polkit.addRule(function(action, subject) {
      if (action.id == "org.freedesktop.systemd1.manage-units" &&
          action.lookup("unit") == "${unit}" &&
          subject.user == "${vars.username}") {
        var verb = action.lookup("verb");
        if (verb == "start" || verb == "stop") {
          return polkit.Result.YES;
        }
      }
    });
  '';
}
