#!/usr/bin/env bash
# Cria um projeto novo: preparar.sh <pasta>
set -euo pipefail
A="$(cd "$(dirname "$0")/.." && pwd)"; P="$1"; mkdir -p "$P/lib"
cp -r "$A/motor" "$P/"; [ -f "$P/index.html" ] || cp "$A/exemplo/index.html" "$P/"
T="$(mktemp -d)"; (cd "$T" && npm init -y >/dev/null && npm i --silent --ignore-scripts three@0.188.0 @fontsource-variable/inter@6.0.1)
cp "$T"/node_modules/three/build/three*.js "$P/lib/"
cp "$T/node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2" "$P/lib/inter.woff2"
rm -rf "$T"
python3 -c "import playwright, numpy" 2>/dev/null || pip install -q --break-system-packages playwright numpy
echo "Projeto pronto em $P"
