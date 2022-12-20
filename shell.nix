{ pkgs ? import <nixpkgs> { } }:

with pkgs;

mkShell {
  buildInputs = [ mercurial pypy pkg-config gcc ];
  nativeBuildInputs =
    [ libffi zlib expat bzip2 libunwind sqlite ncurses gdbm tk lzma openssl ];
}
