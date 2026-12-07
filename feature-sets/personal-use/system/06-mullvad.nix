# Mullvad VPN, with the daemon and the GUI.
{pkgs, ...}: {
  services.mullvad-vpn = {
    enable = true;

    # The default package holds only the CLI.
    package = pkgs.mullvad-vpn;
  };

  # Mullvad and Tailscale both rewrite /etc/resolv.conf, so the last one
  # wins. With systemd-resolved, each sets DNS only on its own link:
  # Tailscale for the tailnet domains, Mullvad for all other names.
  services.resolved.enable = true;

  # The Mullvad firewall drops all traffic outside its tunnel, so the tailnet
  # needs an exclusion. Mullvad lets a packet pass if it carries the
  # split-tunnel marks: ct mark 0x00000f41 and meta mark 0x6d6f6c65.
  #
  # Source: https://mullvad.net/en/help/split-tunneling-with-linux-advanced
  networking.nftables.tables.mullvad-tailscale = {
    family = "inet";
    content = ''
      chain exclude-outgoing {
        type route hook output priority 0; policy accept;
        ip daddr 100.64.0.0/10 ct mark set 0x00000f41 meta mark set 0x6d6f6c65;
        ip6 daddr fd7a:115c:a1e0::/48 ct mark set 0x00000f41 meta mark set 0x6d6f6c65;
      }

      chain allow-incoming {
        type filter hook input priority -100; policy accept;
        iifname "tailscale0" ct mark set 0x00000f41 meta mark set 0x6d6f6c65;
      }

      # MagicDNS answers on 100.100.100.100.
      chain exclude-dns {
        type filter hook output priority -10; policy accept;
        ip daddr 100.100.100.100 udp dport 53 ct mark set 0x00000f41 meta mark set 0x6d6f6c65;
        ip daddr 100.100.100.100 tcp dport 53 ct mark set 0x00000f41 meta mark set 0x6d6f6c65;
      }
    '';
  };
}
