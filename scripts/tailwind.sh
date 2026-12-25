#!/usr/bin/env bash
# Builds src/planner/static/app.css with the standalone Tailwind CLI (no Node).
# Extra arguments are passed on, for example: scripts/tailwind.sh --watch
set -euo pipefail
cd "$(dirname "$0")/.."

version=v4.3.5
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) name=tailwindcss-linux-x64 ;;
  Linux-aarch64 | Linux-arm64) name=tailwindcss-linux-arm64 ;;
  Darwin-x86_64) name=tailwindcss-macos-x64 ;;
  Darwin-arm64) name=tailwindcss-macos-arm64 ;;
  *) echo "Unsupported platform: $(uname -sm)" >&2; exit 1 ;;
esac

binary=".bin/$name-$version"
if [ ! -x "$binary" ]; then
  mkdir -p .bin
  url="https://github.com/tailwindlabs/tailwindcss/releases/download/$version"
  curl -fsSL "$url/$name" -o "$binary.part"
  expected=$(curl -fsSL "$url/sha256sums.txt" | awk -v n="$name" '{ sub(/^\.\//, "", $2) } $2 == n { print $1 }')
  actual=$( (sha256sum "$binary.part" 2>/dev/null || shasum -a 256 "$binary.part") | cut -d' ' -f1)
  if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
    echo "Checksum mismatch for $name" >&2; rm -f "$binary.part"; exit 1
  fi
  chmod +x "$binary.part"
  mv "$binary.part" "$binary"
fi

exec "$binary" -i src/planner/styles/app.css -o src/planner/static/app.css --minify "$@"
