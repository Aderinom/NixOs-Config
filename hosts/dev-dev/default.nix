{...}: {
  imports = [
    ./hardware-configuration.nix
    ./power-config.nix
  ];

  myConfig.enableBluetooth = true;

  # Miracast for gnome-network-displays: RTSP on 7236 and 7250, mDNS on 5353.
  networking.firewall.allowedTCPPorts = [7236 7250];
  networking.firewall.allowedUDPPorts = [7236 5353];
}
