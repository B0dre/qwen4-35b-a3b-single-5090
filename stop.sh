#!/usr/bin/env bash
# Stop the background server started by ./run.sh start.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$HERE/run.sh" stop
