# <img src="fancontrol.svg" width="40" align="top" alt=""> Fancontrol: Auto / Mín / Mín-medio / Medio / Medio-máx / Máx

**Español** · [English](README.en.md)

Control de los ventiladores de una **Dell Precision T7610** (`dell_smm_hwmon`, 4 ventiladores, más el de la GPU `amdgpu`) desde la bandeja de KDE y la consola. La interfaz sale en inglés si el sistema está en inglés (`LANG=en_*`) o con `FANCONTROL_LANG=en`.

- `fancontrold`: servicio systemd (root). Aplica el modo y vigila la temperatura.
- `fancontrol <nivel> [objetivo]` (en `/usr/bin`): consola. Sin argumentos muestra modo, temperaturas y RPM.
  Nivel: `auto`, `min`, `minmid`, `mid`, `midmax`, `max` (o `0`-`5`). Objetivo: `pc` (por defecto: CPU + chasis), `gpu`, `todos` (PC + GPU), `cpu`, `chasis` o `1`-`4` (un ventilador); en inglés también `all` y `chassis`. Ej: `sudo fancontrol max cpu`, `fancontrol auto`.
  Los niveles 0-5 son PWM lineal (nivel × 51) con piso en 128; el 0 aplica el mínimo seguro (nunca para el ventilador). **Ojo:** en el T7610 hay solo dos escalones manuales, medidos en los 5 niveles: **bajo** (128 y 160) y **alto** (192, 224 y 255). Los niveles del medio no son velocidades intermedias.
  `sudo` no hace falta: el servicio acepta a tu usuario y a root.
- `fancontrol-tray`: dos íconos en la bandeja, cada uno con su menú: **PC** (temperatura de CPU, color por nivel, los 6 niveles y un submenú por ventilador con su RPM) y **GPU** (su temperatura y los 6 niveles). Con `agrupar=si` en `~/.config/fancontrol/tray.conf` (o el ítem «Agrupar PC y GPU» del menú, que reinicia la bandeja) queda un solo ícono con los bloques PC y GPU en el mismo menú. Por defecto: separados.
- **Temperatura de trabajo** (en `/etc/fancontrol.env`, el instalador la conserva): si la CPU pasa `FANCONTROL_WORK_TEMP_CPU` + `FANCONTROL_WORK_ABOVE_CPU` (39 + 7 = 46 °C) durante `FANCONTROL_WORK_MINUTES_CPU` (10) seguidos, los ventiladores del PC van a 255 —sea cual sea el modo— hasta que la CPU baje a `FANCONTROL_WORK_TEMP_CPU` − `FANCONTROL_WORK_BELOW_CPU` (39 − 3 = 36 °C); ahí vuelve el modo elegido. Después de editar: `sudo systemctl restart fancontrold`.

## Capturas

Los dos íconos de la bandeja, cada uno con su menú. Es el árbol real del menú (`com.canonical.dbusmenu`) del programa en marcha,
dibujado con Qt y el estilo Breeze (no es una captura del escritorio). Todo estaba en Auto en el momento de la captura.

Ícono **PC**, con el submenú de un ventilador:

![Menú de la PC](capturas/menu.png)

Ícono **GPU**:

![Menú de la GPU](capturas/menu-gpu.png)

Tooltips (el texto real que publica el programa), con el modo, la temperatura y las RPM:

![Tooltip PC](capturas/tooltip.png) ![Tooltip GPU](capturas/tooltip-gpu.png)

En inglés: [menú PC](capturas/menu-en.png), [menú GPU](capturas/menu-gpu-en.png), [tooltip PC](capturas/tooltip-en.png) y [tooltip GPU](capturas/tooltip-gpu-en.png).

Ícono de la bandeja, con la temperatura de CPU y un color por nivel:

| <img src="capturas/icono-auto.png" width="48" alt="Auto"> | <img src="capturas/icono-min.png" width="48" alt="Mín"> | <img src="capturas/icono-minmid.png" width="48" alt="Mín-medio"> | <img src="capturas/icono-mid.png" width="48" alt="Medio"> | <img src="capturas/icono-midmax.png" width="48" alt="Medio-máx"> | <img src="capturas/icono-max.png" width="48" alt="Máx"> | <img src="capturas/icono-mixto.png" width="48" alt="Mixto"> |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Auto | Mín | Mín-medio | Medio | Medio-máx | Máx | Mixto |

## Modos (medidos en el equipo)

| Modo | Qué hace | RPM aprox. (CPU / chasis) |
|---|---|---|
| Auto | Control de la BIOS (`pwm_enable=2`) | 3600 / 2550 en reposo |
| Máx | Manual, `pwm=255` | 5750·5650 / 4250 |
| Mín | Manual, `pwm=128` (escalón bajo; nunca 0 = parado) | 1000 / 650 |
| Mín-medio | Manual, `pwm=160` | ~830 / **inestable** (250-2000): escalón bajo, peor que Mín en el chasis |
| Medio, Medio-máx | Manual, `pwm=192` y `224` | 5800·5700 / 4600·4550 (**el mismo escalón alto que Máx**) |

Dell no tiene PWM continuo: son escalones, y valores menores a 128 se redondean a 128. El corte entre bajo y alto está entre 160 y 192 (con 192 el equipo sube en ~6 s y se mantiene), así que en la práctica hay **Auto, bajo (Mín, Mín-medio) y alto (Medio, Medio-máx, Máx)**. Los niveles intermedios se dejan como alias, por compatibilidad y por si otro modelo los distingue.

## Seguridad

- Arranca siempre en **Auto**. Al detenerse el servicio (o caerse la bandeja, que no importa) los ventiladores quedan en Auto.
- Con la CPU en 65° o más (`FANCONTROL_LIMIT_CPU`), todo lo que no esté en Máx vuelve a Auto y avisa (la GPU, con 75°: `FANCONTROL_LIMIT_GPU`); queda en Auto hasta que elijas otro nivel.
- Si la CPU se mantiene 10 min por encima de 46 °C, el PC se refuerza al 100 % hasta bajar a 36 °C (ver Configuración).
- El servicio se copia a `/usr/local/lib/fancontrol`: root no ejecuta código editable por tu usuario. Solo tu usuario (y root) puede hablarle por el socket.

## Configuración

Variables en `/etc/fancontrol.env` (el instalador agrega las que faltan con su valor por defecto y no pisa las que editaste). Después de editarlas: `sudo systemctl restart fancontrold.service`.

| Variable | Defecto | Qué hace |
|---|---|---|
| `FANCONTROL_WORK_TEMP_CPU` | 39 | Temperatura de trabajo de la CPU (°C) |
| `FANCONTROL_WORK_ABOVE_CPU` | 7 | Grados por encima de la de trabajo que disparan el refuerzo (39 + 7 = 46 °C) |
| `FANCONTROL_WORK_MINUTES_CPU` | 10 | Minutos seguidos por encima para que se active (acepta decimales) |
| `FANCONTROL_WORK_BELOW_CPU` | 3 | El refuerzo (PC al 100 %) sigue hasta bajar a esta cantidad de grados bajo la de trabajo (39 − 3 = 36 °C) |
| `FANCONTROL_LIMIT_CPU` | 65 | CPU a este valor o más: lo que no esté en Máx vuelve a Auto |
| `FANCONTROL_LIMIT_GPU` | 75 | Ídem para la GPU |

Los nombres viejos `FANCONTROL_LIMITE_MIN` y `FANCONTROL_LIMITE_GPU` siguen valiendo. El refuerzo solo toca los ventiladores del PC (CPU y chasis), no el de la GPU.

## Instalación

```bash
sudo ./instalar.sh        # servicio + ícono
./fancontrol-tray &       # bandeja ("Iniciar con la sesión" en su menú)
./fancontrol max
```

Necesita Python 3 con PyGObject y pycairo del sistema. Desinstalar: `sudo ./desinstalar.sh`.

## Pendiente / no probado

- Ventilador de la GPU (amdgpu, RX 550): incluido como `gpu`, en `todos` y fuera de `pc`; no reporta RPM y sus escalones no están medidos. Failsafe propio: GPU ≥ 75° vuelve a Auto.
- Otros modelos Dell: la lógica es la de `dell_smm`, pero los escalones no están verificados.

## ¿Otro equipo u otro sistema operativo?

En [prompt.md](prompt.md) hay un prompt para armar lo mismo con tu hardware, usando un asistente de IA.
