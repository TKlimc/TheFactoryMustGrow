{
  description = "TheFactoryMustGrow - System-Tools (Python/venv wird separat in VS Code verwaltet)";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          podman
          podman-compose
          just       # Befehlsläufer, Rezepte siehe ./justfile
          postgresql # nur Client-Tools (psql) zum lokalen Pruefen der Datenbank
          python3    # fuer `python3 -m venv .venv`, Pakete selbst kommen per pip/venv
          xhost      # fuer `xhost +local:docker` (RQT/Tkinter-GUIs aus dem Container, auch unter XWayland)
        ];

        shellHook = ''
          echo "TheFactoryMustGrow: System-Tools bereit (podman-compose, psql, just). Befehle: 'just'. Python-Venv separat per 'python3 -m venv .venv' anlegen."
        '';
      };
    };
}
