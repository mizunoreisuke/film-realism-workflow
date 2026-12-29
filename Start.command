#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python3 setup_studio.py --install-tools --open
