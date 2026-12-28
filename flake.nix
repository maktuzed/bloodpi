{
  description = "bloodpi — native Blood rewrite of the pi 1.12.0 core with frozen oracle, judge and bench gates";

  # No remote inputs: the flake is intentionally offline and evaluates with builtins only.
  inputs = {};

  outputs = { self }: let
    systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];

    buildPackage = system: mode: builtins.derivation {
      name = "bloodpi-${mode}-${system}";
      inherit system;
      builder = "/bin/sh";
      args = [ "-c" ''
        set -eu
        mkdir -p "$out/bin"
        cp -r ${self} work
        chmod -R u+w work
        cd work
        scripts/build.sh ${mode}
        cp "build/${mode}/bloodpi" "$out/bin/bloodpi"
      '' ];
    };
  in {
    packages = builtins.listToAttrs (map (system: {
      name = system;
      value = {
        default = buildPackage system "release";
        dev = buildPackage system "dev";
      };
    }) systems);
  };
}
