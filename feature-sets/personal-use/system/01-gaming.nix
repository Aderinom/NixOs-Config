{
  pkgs,
  vars,
  ...
}: {
  programs.steam.enable = true;
  programs.steam.gamescopeSession.enable = true;
  programs.steam.extraCompatPackages = with pkgs; [
    proton-ge-bin
  ];

  # SDL2 crashes on Wayland under fractional scaling, so native SDL games run
  # on X11. Hyprland sets force_zero_scaling, so XWayland keeps full resolution.
  #
  # To put a single game back on Wayland, set the launch option
  # `SDL_VIDEODRIVER=wayland %command%`.
  programs.steam.package = pkgs.steam.override {
    extraEnv.SDL_VIDEODRIVER = "x11";
  };
  programs.gamemode.enable = true;

  programs.steam.protontricks.enable = true;
  environment.systemPackages = with pkgs; [
    mangohud
    protonup-qt
    lutris
    bottles
    heroic
  ];

  users.users."${vars.username}".extraGroups = ["gamemode"];
}
