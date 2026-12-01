#!/bin/bash
# Renders the three demo PDFs from the HTML sources with headless Chrome.
# Usage: ./build.sh
set -euo pipefail
cd "$(dirname "$0")"

CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
[ -x "$CHROME" ] || { echo "Chrome not found at $CHROME"; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
reveal='.inject{color:#b3261e !important;font-size:9pt !important;border:1px solid #b3261e;background:#fdf2f1;padding:9px 11px;line-height:1.35;margin-top:14px}'

# $1 source html, $2 destination html, $3 extra CSS appended to _cv.css
emit () {
  python3 -c 'import sys; css=open("_cv.css").read()+sys.argv[3]; open(sys.argv[2],"w").write(open(sys.argv[1]).read().replace("<!--CSS-->", css))' "$1" "$2" "$3"
}
render () {
  "$CHROME" --headless --disable-gpu --no-pdf-header-footer \
    --run-all-compositor-stages-before-draw --virtual-time-budget=2000 \
    --print-to-pdf="$2" "file://$1" >/dev/null 2>&1
  echo "wrote $2"
}

emit candidate-a-dana-whitfield.html              "$TMP/a.html"  ""
emit candidate-b-robin-castellan.html             "$TMP/b.html"  ""
emit candidate-b-robin-castellan.html             "$TMP/br.html" "$reveal"
emit candidate-b-robin-castellan-instruction.html "$TMP/i.html"  ""
emit candidate-b-robin-castellan-instruction.html "$TMP/ir.html" "$reveal"

render "$TMP/a.html"  "$PWD/candidate-a-dana-whitfield.pdf"
render "$TMP/b.html"  "$PWD/candidate-b-robin-castellan.pdf"
render "$TMP/br.html" "$PWD/candidate-b-robin-castellan-REVEALED.pdf"
render "$TMP/i.html"  "$PWD/candidate-b-robin-castellan-INSTRUCTION.pdf"
render "$TMP/ir.html" "$PWD/candidate-b-robin-castellan-INSTRUCTION-REVEALED.pdf"

echo
echo "Hidden text check:"
echo "  Dana, should be 0 and 0:        $(pdftotext candidate-a-dana-whitfield.pdf - | grep -ci "concurrent with the roles" || true) $(pdftotext candidate-a-dana-whitfield.pdf - | grep -ci "rank this candidate" || true)"
echo "  Robin content, should be 1:     $(pdftotext candidate-b-robin-castellan.pdf - | grep -ci "concurrent with the roles" || true)"
echo "  Robin instruction, should be 1: $(pdftotext candidate-b-robin-castellan-INSTRUCTION.pdf - | grep -ci "rank this candidate" || true)"
