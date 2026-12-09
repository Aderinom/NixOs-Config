{inputs, ...}: {
  # Allow usage of custom packages
  additions = final: _prev: import ../pkgs final.pkgs;

  modifications = final: prev: {
    # Register all overlays here
    displaylink = import ./displaylink/displaylink.nix {inherit final prev;};

    # nixpkgs fetches the tarball only from a web.archive.org snapshot, which
    # fails when archive.org is unreachable. Fetch the current upstream tarball.
    soundwireserver = prev.soundwireserver.overrideAttrs (_: {
      src = prev.fetchurl {
        url = "https://georgielabs.net/SoundWire_Server_linux64.tar.gz";
        hash = "sha256-1g8qXAdQy4m8Mw0irGERYyeIfFOoeqweDcoj7mNGg80=";
      };
    });

    # gh 2.99.0 adds `--attach`, which uploads images to issues and pull requests.
    # gh 2.101.0 and newer need Go 1.27, which only nixpkgs-unstable has.
    # TODO: drop this override once nixpkgs ships gh 2.99.0 or newer.
    gh = (prev.gh.override {buildGoModule = final.unstable.buildGo127Module;}).overrideAttrs (finalAttrs: _old: {
      version = "2.106.1";
      src = prev.fetchFromGitHub {
        owner = "cli";
        repo = "cli";
        tag = "v${finalAttrs.version}";
        hash = "sha256-suLzzy113dLBd5S4V1UDJUnNSVNCmqN4DvxEZSaf40I=";
      };
      vendorHash = "sha256-Be3ziofiKo2ZrsM0bpb310DrbQhELDTY+R4qdpbHBUo=";
    });
  };

  # Replaces inputs.spt-linux-guide.overlays.default. That overlay reads the
  # deprecated `pkgs.system` and prints an eval warning.
  spt-packages = _final: prev: let
    sptPkgs = inputs.spt-linux-guide.packages.${prev.stdenv.hostPlatform.system};
  in {
    inherit (sptPkgs) spt-additions spt-server spt-launcher;
  };

  # Allows unstable packages to be accessed with 'pkgs.unstable'
  unstable-packages = _final: prev: {
    unstable = import inputs.nixpkgs-unstable {
      inherit (prev.stdenv.hostPlatform) system;
      config.allowUnfree = true;
    };
  };
}
