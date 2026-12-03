#!/bin/sh
# src/app.html is the page body (also published as a Claude artifact).
# Builds the deployable site into ./public (Cloudflare Pages output directory).
set -e
cd "$(dirname "$0")"
mkdir -p public
{ printf '<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%%}[hidden]{display:none!important}</style>\n</head>\n<body>\n'; cat src/app.html; printf '\n</body>\n</html>\n'; } > public/index.html
cp src/sw.js src/manifest.webmanifest src/icon-192.png src/icon-512.png src/geo.json public/
