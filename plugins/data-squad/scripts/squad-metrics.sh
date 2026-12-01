#!/usr/bin/env bash
# Wrapper POSIX para squad-metrics.py (mantido para compatibilidade com chamadas legadas).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 "${SCRIPT_DIR}/squad-metrics.py" "$@"
