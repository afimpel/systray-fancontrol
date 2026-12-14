#!/bin/bash
# Instala el servicio root (copia a /usr/local/lib/fancontrol: root no corre código editable por el usuario).
# Uso: sudo ./instalar.sh
set -euo pipefail
# mensajes en inglés si el idioma del sistema lo es: t "español" "english"
t() { case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in en*) echo "$2" ;; *) echo "$1" ;; esac; }
[ "$(id -u)" = 0 ] || { t "Correr con sudo: sudo ./instalar.sh" "Run with sudo: sudo ./instalar.sh" >&2; exit 1; }
[ -n "${SUDO_UID:-}" ] || { t "Usar sudo (necesito saber qué usuario controla los ventiladores)" "Use sudo (I need to know which user controls the fans)" >&2; exit 1; }
aqui="$(cd "$(dirname "$0")" && pwd)"
modprobe dell_smm_hwmon 2>/dev/null || true
install -d /usr/local/lib/fancontrol
install -m755 "$aqui/fancontrold" /usr/local/lib/fancontrol/fancontrold
install -m755 "$aqui/fancontrol" /usr/local/lib/fancontrol/fancontrol
ln -sf /usr/local/lib/fancontrol/fancontrol /usr/bin/fancontrol
install -m644 "$aqui/nucleo.py" "$aqui/VERSION" /usr/local/lib/fancontrol/
# solo se reescribe la línea del usuario: lo demás (umbrales, temperatura de trabajo) es configuración del usuario y se conserva
touch /etc/fancontrol.env
sed -i '/^FANCONTROL_UID=/d' /etc/fancontrol.env
printf 'FANCONTROL_UID=%s\n' "$SUDO_UID" >> /etc/fancontrol.env
# la 1.3.0 las llamaba FANCONTROL_WORK_{TEMP,ABOVE,MINUTES,BELOW} (sin _CPU): se renombra conservando el valor
sed -i -E 's/^FANCONTROL_WORK_(TEMP|ABOVE|MINUTES|BELOW)=/FANCONTROL_WORK_\1_CPU=/' /etc/fancontrol.env
# temperatura de trabajo: se agregan los valores por defecto solo si faltan (los que ya editó el usuario no se tocan)
for kv in FANCONTROL_WORK_TEMP_CPU=39 FANCONTROL_WORK_ABOVE_CPU=7 FANCONTROL_WORK_MINUTES_CPU=10 FANCONTROL_WORK_BELOW_CPU=3; do
    grep -q "^${kv%%=*}=" /etc/fancontrol.env || echo "$kv" >> /etc/fancontrol.env
done
install -m644 "$aqui/fancontrold.service" /etc/systemd/system/fancontrold.service
install -Dm644 "$aqui/fancontrol.svg" /usr/share/icons/hicolor/scalable/apps/fancontrol.svg
install -Dm644 "$aqui/fancontrol.desktop" /usr/share/applications/fancontrol.desktop
sed -i "s|^Exec=.*|Exec=$aqui/fancontrol-tray|" /usr/share/applications/fancontrol.desktop
# sudo sin clave para el grupo wheel (el comando es root:root y no editable por el usuario).
# sudo usa la ÚLTIMA regla que coincide y lee sudoers.d en orden alfabético: el archivo va con "zz-" para quedar después
# de reglas generales como "%wheel ALL=(ALL:ALL) ALL" (/etc/sudoers.d/wheel), que si no lo pisarían y volverían a pedir clave.
rm -f /etc/sudoers.d/fancontrol-wheel
tmp="$(mktemp)"
echo '%wheel ALL=(ALL) NOPASSWD: /usr/bin/fancontrol' > "$tmp"
visudo -cf "$tmp" >/dev/null && install -m440 -o root -g root "$tmp" /etc/sudoers.d/zz-fancontrol-wheel
rm -f "$tmp"
systemctl daemon-reload
systemctl enable fancontrold.service
systemctl restart fancontrold.service
sleep 1
systemctl --no-pager --lines=3 status fancontrold.service || true
echo "$(t "Listo. Probá" "Done. Try"): fancontrol   ·   sudo fancontrol max cpu   ·   $aqui/fancontrol-tray"
