{
  description =
    "Programs for turning python interpreters into JIT interpreters and compilers";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-22.11";

  outputs = { self, nixpkgs }: {

    defaultPackage.x86_64-linux =
      with import nixpkgs { system = "x86_64-linux"; };
      stdenv.mkDerivation {
        name = "pypypypy";
        src = self;
        buildPhase = ''
          make
        '';
        installPhase = ''
          mkdir -p $out/bin
          install -t $out/bin compyle specializer
          cp -R pypy $out/bin/pypy
        '';
        buildInputs = [ mercurial pypy pkg-config gcc ];
        nativeBuildInputs = [
          libffi
          zlib
          expat
          bzip2
          libunwind
          sqlite
          ncurses
          gdbm
          tk
          lzma
          openssl
        ];
      };

  };

}
