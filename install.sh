#!/usr/bin/env bash
# Set up autostart and launch Moch Island in the background.
set -e
cd "$(dirname "$(readlink -f "$0")")"
[ -x .venv/bin/moch-island ] || { python3 -m venv .venv; .venv/bin/pip install -e .; }
.venv/bin/pip install -q -e .
echo "Opsional: sudo apt install ffmpeg brightnessctl pulseaudio-utils x11-xserver-utils x11-utils xfconf"
BIN="$PWD/.venv/bin/moch-island"
for dir in "$HOME/.config/autostart" "$HOME/.local/share/applications"; do
    mkdir -p "$dir"
    cat > "$dir/moch-island.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Moch Island
Exec="$BIN"
Terminal=false
EOF
done
setsid -f "$BIN" >/dev/null 2>&1
echo "Moch Island berjalan di latar dan akan menyala otomatis saat login."
