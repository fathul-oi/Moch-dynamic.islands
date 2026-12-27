#!/usr/bin/env bash
# Build dist/moch-island_<version>_all.deb
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' moch_island/__init__.py)
PKG=$(mktemp -d)
trap 'rm -rf "$PKG"' EXIT
APP="$PKG/opt/moch-island"
install -d "$APP" "$PKG/DEBIAN" "$PKG/usr/bin"
cp -r moch_island "$APP/"
find "$APP" -name __pycache__ -prune -exec rm -rf {} +
# On GitHub Actions, preconfigure the in-app updater with this repository.
if [ -n "${GITHUB_REPOSITORY:-}" ]; then
    sed -i "s|\"github_repo\": \"\"|\"github_repo\": \"$GITHUB_REPOSITORY\"|" "$APP/moch_island/config.py"
fi
cat > "$PKG/usr/bin/moch-island" <<'EOF'
#!/bin/sh
export PYTHONPATH=/opt/moch-island
exec /usr/bin/python3 -m moch_island "$@"
EOF
install -Dm644 packaging/moch-island.desktop "$PKG/usr/share/applications/moch-island.desktop"
install -Dm644 packaging/moch-island.desktop "$PKG/etc/xdg/autostart/moch-island.desktop"
install -Dm644 packaging/moch-island.svg "$PKG/usr/share/icons/hicolor/scalable/apps/moch-island.svg"
install -Dm644 LICENSE "$PKG/usr/share/doc/moch-island/copyright"
echo /etc/xdg/autostart/moch-island.desktop > "$PKG/DEBIAN/conffiles"
cat > "$PKG/DEBIAN/control" <<EOF
Package: moch-island
Version: $VERSION
Architecture: all
Maintainer: fathul <fathul@users.noreply.github.com>
Section: utils
Priority: optional
Depends: python3 (>= 3.10), python3-pyqt6, python3-pyqt6.qtwebchannel, python3-pyqt6.qtwebengine, python3-qrcode, python3-xlib, ffmpeg, playerctl, pulseaudio-utils, x11-xserver-utils, x11-utils
Recommends: brightnessctl, dbus-bin, fonts-inter, xfconf
Description: Dynamic Island for XFCE with a lapis lazuli mascot
 Media controls, lyrics, QR file drop, reminders and screen capture.
EOF
chmod -R u=rwX,go=rX "$PKG"
chmod 755 "$PKG/usr/bin/moch-island"
mkdir -p dist
dpkg-deb --root-owner-group --build "$PKG" "dist/moch-island_${VERSION}_all.deb"
