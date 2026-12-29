#!/usr/bin/env bash
# Rebuilds ../roof.js after a change in this folder. Needs Node and internet the first time.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=${TMPDIR:-/tmp}/roofing-quote-kit
mkdir -p "$kit" && cd "$kit"
[ -f package.json ] || npm init -y >/dev/null
[ -d node_modules/three ] || npm i --silent --ignore-scripts three@0.180.0 gsap@3.13.0 lenis@1.3.11 esbuild@0.25.10
NODE_PATH="$kit/node_modules" node_modules/.bin/esbuild "$here/page.js" --bundle --minify --format=iife --loader:.jpg=dataurl --legal-comments=eof --outfile="$here/../roof.js"
