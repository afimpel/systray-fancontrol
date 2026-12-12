#!/bin/bash
# Quita el servicio (los ventiladores quedan en Auto). Uso: sudo ./desinstalar.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in en*) echo "Run with sudo" >&2 ;; *) echo "Correr con sudo" >&2 ;; esac; exit 1; }
systemctl disable --now fancontrold.service 2>/dev/null || true
rm -f /usr/bin/fancontrol /etc/sudoers.d/fancontrol-wheel /etc/sudoers.d/zz-fancontrol-wheel
rm -rf /usr/local/lib/fancontrol /etc/fancontrol.env /etc/systemd/system/fancontrold.service \
  /usr/share/icons/hicolor/scalable/apps/fancontrol.svg /usr/share/applications/fancontrol.desktop
systemctl daemon-reload
