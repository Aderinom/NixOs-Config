# Sunshine serves the screen of this host to Moonlight clients on the network, for example the TV box.
{...}: {
  services.sunshine = {
    enable = true;

    # This also opens 47990, the web UI. You set the password there on the first visit.
    openFirewall = true;

    # Sunshine picks its capture method at startup, and DRM/KMS capture needs CAP_SYS_ADMIN.
    capSysAdmin = true;
  };
}
