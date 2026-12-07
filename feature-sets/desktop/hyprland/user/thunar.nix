# Thunar user settings. The system side, with the package and its plugins,
# is in ../system/default.nix.
{...}: {
  xdg.mimeApps.enable = true;
  xdg.mimeApps.defaultApplications."inode/directory" = "thunar.desktop";

  # Home-manager writes these on each activation, so changes in the
  # Thunar preferences last only until the next switch.
  xfconf.settings.thunar = {
    default-view = "ThunarDetailsView";
    last-side-pane = "ThunarTreePane";
    misc-expandable-folders = true;
  };
}
