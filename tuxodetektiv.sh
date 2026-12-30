#!/bin/sh
# Tuxo Detektív indító - használat: ./tuxodetektiv.sh [--lang hu|en] [--mute]
cd "$(dirname "$0")" && exec python3 -m tuxodetektiv "$@"
