{
  config,
  pkgs,
  ...
}: {
  boot.extraModulePackages = [config.boot.kernelPackages.v4l2loopback];
  boot.kernelModules = ["v4l2loopback"];
  # exclusive_caps=1 is what makes browsers list this as a selectable camera.
  boot.extraModprobeConfig = ''
    options v4l2loopback card_label="Screen Capture" exclusive_caps=1
  '';
}
