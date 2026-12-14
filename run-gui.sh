#!/bin/sh
set -eu
AUTOMATA_ROOT=$(cd "$(dirname "$0")" && pwd)
export AUTOMATA_ROOT
export PATH="$AUTOMATA_ROOT/tools/ubuntu:$PATH"
exec "$AUTOMATA_ROOT/build/gui/gui"
