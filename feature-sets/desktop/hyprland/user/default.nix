{inputs, ...}: {
  imports = [
    ./themes.nix
    ./keyring.nix
    ./session-variables.nix
    ./cava
    ./hyprland
    ./swaync
    ./waybar
    ./wofi
    ./pywal
    ./thunar.nix
    ./udiskie.nix
    ./wlogout.nix
  ];
}
