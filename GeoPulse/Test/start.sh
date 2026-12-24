#!/bin/sh
# Start the private staging service and the disposable installation.
set -eu
cd "$(dirname "$0")"
root=$PWD
unit=ensupd-startup
origin=https://localhost:8444
case "${1:-}" in
    --stop) exec systemctl --user stop "$unit.service" ;;
    --server-only|'') ;;
    *) echo "Usage: $0 [--server-only|--stop]" >&2; exit 2 ;;
esac

if ! systemctl --user is-active --quiet "$unit.service"; then
    systemd-run --user --quiet --collect --unit="$unit" \
        --property="StandardOutput=append:$root/Server/requests.log" \
        --property="StandardError=inherit" \
        /usr/bin/python3 -I "$root/Server/serve.py" "$origin" \
        "$root/Server/localhost.pem" "$HOME/.local/share/EnsUpdStartup/localhost.key"
fi
curl --noproxy '*' --cacert Server/ca.pem --fail --silent \
    --retry 3 --retry-connrefused --max-time 5 \
    "$origin/pcgeos/update/latest?channel=release&platform=pm32" >/dev/null || {
    echo "Cannot reach the staging service. Check $root/Server/requests.log." >&2
    exit 1
}
if [ "${1:-}" = --server-only ]; then exit 0; fi
exec "$root/ENSEMBLE/ensemble.sh"
