#!/bin/sh
# Export the printable parts to case/stl. Needs OpenSCAD (sudo apt install openscad).
# Set OPENSCAD to use another copy of it.
set -e
cd "$(dirname "$0")"
mkdir -p stl
for part in box lid clamp fit_test; do
    "${OPENSCAD:-openscad}" -q -D "part=\"$part\"" -o "stl/$part.stl" case.scad
    echo "stl/$part.stl"
done
