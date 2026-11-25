{
  description = "Printable relief tiles of Dresden from open geodata";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { self, nixpkgs, ... }:
    let
      forAllSystems =
        f:
        nixpkgs.lib.genAttrs [
          "aarch64-darwin"
          "x86_64-linux"
        ] (system: f nixpkgs.legacyPackages.${system});

      pythonFor =
        pkgs:
        pkgs.python3.withPackages (
          p: with p; [
            hypothesis
            lxml
            manifold3d
            numpy
            pytest
            rasterio
            scipy
          ]
        );
    in
    {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [
            pkgs.gdal
            pkgs.ruff
            (pythonFor pkgs)
          ];
          shellHook = ''
            export PYTHONPATH="$PWD/src"
          '';
        };
      });

      checks = forAllSystems (pkgs: {
        default =
          pkgs.runCommand "cityscape-checks"
            {
              nativeBuildInputs = [
                pkgs.ruff
                (pythonFor pkgs)
              ];
            }
            ''
              cd ${self}
              export RUFF_NO_CACHE=true
              export HYPOTHESIS_STORAGE_DIRECTORY=$TMPDIR/hypothesis
              ruff check
              ruff format --check
              pytest -p no:cacheprovider
              touch $out
            '';
      });

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
