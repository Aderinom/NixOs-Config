{
  inputs,
  lib,
  pkgs,
  config,
  vars,
  ...
}: let
  # hyprDarkwindowPkgs = inputs.hypr-darkwindow.packages.${pkgs.system};
  # hyprPlugins = inputs.hyprland-plugins.packages.${pkgs.system};
  # hyprLockPkgs = inputs.hyprlock.packages.${pkgs.system};
  # hyprPkgs = inputs.hyprland.packages.${pkgs.system};
  hyprDir = "${vars.flakeRoot}/feature-sets/desktop/hyprland/user/hyprland";
  scriptsDir = "${vars.flakeRoot}/feature-sets/desktop/hyprland/user/scripts";
in {
  wayland.windowManager.hyprland.enable = true;
  wayland.windowManager.hyprland.configType = "hyprlang";
  wayland.windowManager.hyprland.systemd.enable = true;
  wayland.windowManager.hyprland.portalPackage = null; #https://wiki.hyprland.org/Nix/Hyprland-on-Home-Manager/#using-the-home-manager-module-with-nixos
  wayland.windowManager.hyprland.package = null;

  wayland.windowManager.hyprland.systemd.enableXdgAutostart = true;
  wayland.windowManager.hyprland.xwayland.enable = true;
  wayland.windowManager.hyprland.plugins = [
  ];

  wayland.windowManager.hyprland.settings = {
    # Let hypr directly source the file from the nix flake
    source = "${hyprDir}/hyprland-dyn.conf";
    "$scriptsDir" = scriptsDir;
    # Browser of the SUPER+C scratchpad.
    "$browser" = lib.mkDefault "firefox";
    # Messenger of the SUPER+M scratchpad.
    "$messenger" = lib.mkDefault "discord";
    env = "HYPRCURSOR_THEME,rose-pine-hyprcursor";
    input = {
      kb_layout = vars.kbdLayout;
    };
  };

  xdg.configFile."hypr/hyprlock.conf".source =
    config.lib.file.mkOutOfStoreSymlink "${hyprDir}/hyprlock.conf";

  xdg.configFile."hypr/pyprland.toml".source =
    config.lib.file.mkOutOfStoreSymlink "${hyprDir}/pyprland.toml";

  xdg.configFile."hypr/hypridle.conf".source =
    config.lib.file.mkOutOfStoreSymlink "${hyprDir}/hypridle.conf";

  home.packages = with pkgs; [
    wayland
    rose-pine-hyprcursor

    gnome-disk-utility

    hyprcursor
    hyprlock
    hypridle
    hyprpicker
    hyprshot
    hyprpolkitagent
    pyprland

    nwg-displays #GUI to manage displays
    nwg-look # GTK settings

    # Controls
    brightnessctl
    poweralertd

    awww # Wallpapaer backend
    wf-recorder

    cliphist
    wl-clip-persist
    wl-clipboard

    qogir-icon-theme
  ];
}
