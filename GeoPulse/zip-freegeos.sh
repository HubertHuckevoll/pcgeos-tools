#!/bin/sh
# Pack a completed FreeGEOS product tree. Do not run a product rebuild here.
set -eu
[ "$#" = 2 ] || { echo 'Usage: zip-freegeos.sh path/to/ENSEMBLE output.zip' >&2; exit 1; }
tree=$(CDPATH='' cd -- "$1" && pwd)
[ "${tree##*/}" = ENSEMBLE ] || { echo 'Expected an ENSEMBLE directory.' >&2; exit 1; }
[ -s "$tree/ENSEMBLE.BAT" ] && [ -s "$tree/FREEGEOS/SETUP.BAT" ] || exit 1
out=$(CDPATH='' cd -- "$(dirname -- "$2")" && pwd)/$(basename -- "$2")
[ ! -e "$out" ] && [ ! -L "$out" ] || { echo 'Output already exists.' >&2; exit 1; }
cd "$tree/.."
# Add setup only after the complete payload and stable launcher.
zip -r "$out" ENSEMBLE/ENSEMBLE.BAT ENSEMBLE/FREEGEOS -x ENSEMBLE/FREEGEOS/SETUP.BAT
zip "$out" ENSEMBLE/FREEGEOS/SETUP.BAT
