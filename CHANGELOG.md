# Cambios / Changelog

## 1.3.1 (2026-12-14)

- Las cuatro variables de la temperatura de trabajo llevan `_CPU` (`FANCONTROL_WORK_TEMP_CPU`, `_WORK_ABOVE_CPU`, `_WORK_MINUTES_CPU`, `_WORK_BELOW_CPU`), como `FANCONTROL_LIMIT_CPU`. El instalador renombra las líneas conservando los valores y los nombres de la 1.3.0 siguen valiendo.
- The four working-temperature variables now carry `_CPU` (`FANCONTROL_WORK_TEMP_CPU`, `_WORK_ABOVE_CPU`, `_WORK_MINUTES_CPU`, `_WORK_BELOW_CPU`), like `FANCONTROL_LIMIT_CPU`. The installer renames the lines keeping their values and the 1.3.0 names still work.

## 1.3.0 (2026-12-14)

- Temperatura de trabajo (todo configurable en `/etc/fancontrol.env`): si la CPU pasa 39 + 7 °C durante 10 min seguidos, los ventiladores del PC van al 100 % (255) hasta que baje a 39 − 3 °C, y vuelve el modo elegido. Variables `FANCONTROL_WORK_TEMP`, `_ABOVE`, `_MINUTES`, `_BELOW`. El estado expone `refuerzo`. `instalar.sh` ya no pisa el resto de `/etc/fancontrol.env`. Los umbrales pasan a `FANCONTROL_LIMIT_CPU` y `FANCONTROL_LIMIT_GPU` (los `FANCONTROL_LIMITE_*` siguen valiendo).
- Working temperature (all configurable in `/etc/fancontrol.env`): if the CPU stays above 39 + 7 °C for 10 straight minutes, the PC fans go to 100 % (255) until it drops to 39 − 3 °C, then the chosen mode comes back. Variables `FANCONTROL_WORK_TEMP`, `_ABOVE`, `_MINUTES`, `_BELOW`. The status exposes `refuerzo`. `instalar.sh` no longer overwrites the rest of `/etc/fancontrol.env`. The thresholds are now `FANCONTROL_LIMIT_CPU` and `FANCONTROL_LIMIT_GPU` (the old `FANCONTROL_LIMITE_*` still work).

## 1.2.4 (2026-12-12)

- El nombre pasa a mostrar los seis niveles, que se mantienen: «Fancontrol: Auto / Mín / Mín-medio / Medio / Medio-máx / Máx» en el título de los README, en el comentario del acceso directo y del inicio con la sesión, y en la descripción del servicio.
- The name now shows all six levels, which stay: "Fancontrol: Auto / Min / Min-mid / Mid / Mid-max / Max" in the README titles, in the shortcut and session-autostart comment, and in the service description.

## 1.2.3 (2026-12-12)

- Documentación con los cinco niveles medidos en el T7610: dos escalones reales, **bajo** (128 y 160) y **alto** (192, 224 y 255). Con 160 los ventiladores de chasis oscilan (250-2000 RPM) en lugar de estabilizarse. Los seis niveles se mantienen como alias; README, ayuda de la consola y prompts actualizados.
- Docs with all five levels measured on the T7610: two real steps, **low** (128 and 160) and **high** (192, 224 and 255). At 160 the chassis fans hunt (250-2000 RPM) instead of settling. The six levels stay as aliases; README, console help and prompts updated.

## 1.2.2 (2026-12-12)

- Corrección: el menú de la bandeja se redibujaba entero cada ~3 s (las RPM de las etiquetas cambian en cada refresco y se emitía `LayoutUpdated` por la raíz y por cada submenú), con lo que un menú o submenú abierto parpadeaba o se cerraba. Ahora los cambios de texto, tilde o estado se mandan como `ItemsPropertiesUpdated` y `LayoutUpdated` solo sale si cambia la estructura (por ejemplo, cae o vuelve el servicio).
- Fix: the tray menu was fully redrawn every ~3 s (the RPM in the labels change on each refresh and `LayoutUpdated` was emitted for the root and every submenu), so an open menu or submenu flickered or closed. Text, check-state and enabled changes are now sent as `ItemsPropertiesUpdated`, and `LayoutUpdated` is only emitted when the structure changes (for example, the service goes down or comes back).

## 1.2.1 (2026-12-12)

- Documentación de los escalones corregida con lo medido en el T7610: 128 = bajo; 192 y 255 = alto (192 dio ~5800/4600 RPM, igual que Máx); 160 y 224 sin medir. Los 6 niveles se mantienen, pero README, ayuda de la consola y prompts avisan que Medio no es una velocidad intermedia. Prompts actualizados: objetivo `pc`, dos íconos, opción `agrupar`.
- Step documentation corrected with what was measured on the T7610: 128 = low; 192 and 255 = high (192 gave ~5800/4600 RPM, same as Max); 160 and 224 not measured. The 6 levels stay, but the README, console help and prompts warn that Mid is not an intermediate speed. Prompts updated: `pc` target, two icons, `agrupar` option.

## 1.2.0 (2026-12-12)

- Lo general se separa en PC y GPU: nuevo objetivo `pc` (ventiladores Dell, CPU + chasis) que ahora es el predeterminado de la consola; `todos` sigue incluyendo la GPU. La bandeja tiene dos iconos, cada uno con su menú y su tooltip: PC (CPU + chasis, con el menú por ventilador) y GPU; el estado de la consola muestra "PC … · GPU …". Opción `agrupar=si|no` en `~/.config/fancontrol/tray.conf` (o el ítem «Agrupar PC y GPU» del menú): `si` deja un solo ícono con los dos bloques; por defecto `no`. Hay que volver a correr `./instalar.sh` (el servicio acepta `pc`).
- General controls are split into PC and GPU: new `pc` target (Dell fans, CPU + chassis), now the console default; `all` still includes the GPU. The tray has two icons, each with its own menu and tooltip: PC (CPU + chassis, with the per-fan menu) and GPU; the console status shows "PC … · GPU …". Option `agrupar=si|no` in `~/.config/fancontrol/tray.conf` (or the "Group PC and GPU" menu item): `si` gives a single icon with both blocks; default `no`. Rerun `./instalar.sh` (the service accepts `pc`).

## 1.1.1 (2026-12-12)

- Corrección: el sudoers sin clave se instala como `zz-fancontrol-wheel`; con el nombre anterior, `/etc/sudoers.d/wheel` (`%wheel ALL=(ALL:ALL) ALL`) se leía después y lo pisaba.
- Fix: the passwordless sudoers file is installed as `zz-fancontrol-wheel`; under the old name, `/etc/sudoers.d/wheel` (`%wheel ALL=(ALL:ALL) ALL`) was read later and overrode it.

## 1.1.0 (2026-12-12)

- Versión en inglés: la interfaz (consola, bandeja, servicio, instalador) habla inglés según `LANG`/`LC_ALL` o `FANCONTROL_LANG=en`; la consola acepta `all` y `chassis`. Documentos en inglés: `README.en.md`, `prompt.en.md` y capturas `menu-en.png` / `tooltip-en.png`.
- English version: the interface (console, tray, service, installer) speaks English according to `LANG`/`LC_ALL` or `FANCONTROL_LANG=en`; the console accepts `all` and `chassis`. English docs: `README.en.md`, `prompt.en.md` and the `menu-en.png` / `tooltip-en.png` screenshots.

## 1.0.0 (2026-12-11)

- Primera versión publicada: servicio root, consola `fancontrol`, bandeja con niveles en general y por ventilador (incluida la GPU), `prompt.md` para adaptarlo a otro hardware.

## 0.4.0 (2026-12-11)

- Se suma el ventilador de la GPU (amdgpu) como `gpu`: entra en `todos`, tiene submenú propio y failsafe a 75°.

## 0.3.0 (2026-12-11)

- Niveles `auto/min/minmid/mid/midmax/max` (128/160/192/224/255) en consola y bandeja, en general y por ventilador (submenú por fan). El servicio guarda el modo por ventilador.

## 0.2.0 (2026-12-11)

- `fancontrol <nivel> [objetivo]`: niveles auto/0-5/min/max y objetivos cpu/chasis/todos; el servicio guarda el modo por grupo.
- `instalar.sh` deja el comando en `/usr/bin/fancontrol`.
- Failsafe más general: con CPU ≥ 65° todo lo que no esté al máximo vuelve a Auto.

## 0.1.0 (2026-12-11)

- Primera versión: servicio root `fancontrold`, consola `fancontrol` y bandeja `fancontrol-tray` con Auto / Máx / Mín.
- Failsafe: en Mín, CPU ≥ 65° vuelve a Auto. Al detener el servicio queda en Auto.
