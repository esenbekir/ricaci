#!/bin/sh
# Subset Tinos (Apache 2.0; npm @expo-google-fonts/tinos) to Latin + Turkish for the PDF.
# Needs: pip install fonttools. Output base64 is pasted into src/app.html (Tinos script block).
set -e
for w in 400Regular 700Bold; do
  pyftsubset "Tinos_$w.ttf" --unicodes="U+0020-007E,U+00A0-017F,U+2010-2027,U+2030-203A,U+20AC,U+20BA,U+2116,U+2122" --layout-features='*' --output-file="Tinos-$w.ttf"
done
