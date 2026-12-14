# <img src="fancontrol.svg" width="40" align="top" alt=""> Prompt: controlá los ventiladores de tu equipo

**Español** · [English](prompt.en.md)

Para armar algo como este proyecto con **tu** hardware y **tu** sistema operativo.

> El proyecto original fue probado en una **Dell Precision T7610** (`dell_smm_hwmon`, 4 ventiladores + GPU `amdgpu`) con
> **Parrot OS 7.x (base Debian 13) y KDE**. Para otros equipos y sistemas, este prompt es un punto de partida.

1. Abrí un asistente que pueda ejecutar comandos en tu PC (por ejemplo, Claude Code) en una carpeta vacía.
2. Completá los datos de abajo y pegá todo lo que sigue a la línea.
3. No escribas claves en el chat. Las pruebas que escriben en el hardware se corren con `! sudo …` en la terminal del asistente.

---

Quiero controlar los ventiladores de esta computadora: **Auto / Mín / Mín-medio / Medio / Medio-máx / Máx**, en general y por ventilador.

**Mis datos**

- Equipo (fabricante y modelo; en Linux: `cat /sys/class/dmi/id/{sys_vendor,product_name}`): [COMPLETAR]
- Sistema operativo y escritorio: [Windows 11 / macOS / Linux con KDE, GNOME…]
- Qué ventiladores quiero manejar: [todos / solo CPU / también GPU]
- Qué quiero: [consola / bandeja / todo]
- Idioma de la interfaz: [español / inglés / el del sistema]

**Referencia:** https://github.com/afimpel/systray-fancontrol (Python, `dell_smm_hwmon`, probado en Parrot OS con KDE, licencia MIT).
Leé su README y su código. Reusá lo que sirva y adaptá el resto a mi equipo.

## Cómo trabajar

- Andá por etapas y mostrame que cada una funciona antes de seguir.
- Averiguá lo que puedas solo. Preguntame únicamente lo que no puedas verificar.
- **No cambies la velocidad de ningún ventilador sin avisarme qué vas a escribir y cuánto dura.** Leer sensores está bien.
- Toda prueba que escriba en el hardware va en un script que **siempre restaura el control automático** (`trap` en `EXIT INT TERM`), con log, y la corro yo con `sudo`.
- **Nunca escribas 0 ni apagues un ventilador.** El piso es el escalón más bajo que **midas** como girando.
- Decime siempre qué quedó probado en el equipo y qué no.
- Usá solo mi equipo. No instales nada fuera de lo que te pida.

## Etapa 1: ver qué hay (sin root)

Lo que cambia entre equipos es **el driver**, no la app. Averigualo antes de escribir una línea:

| Plataforma | Cómo se ve | Por dónde empezar |
|---|---|---|
| Dell (Precision, Latitude, XPS…) | hwmon `dell_smm` | Módulo `dell_smm_hwmon`; PWM por escalones |
| Chip Super I/O (`nct6775`, `it87`, `w83627`…) | hwmon con `pwm1..n` y `pwm1_enable` | PWM continuo 0-255; ver `fancontrol`/`pwmconfig` de lm-sensors |
| ThinkPad | `/proc/acpi/ibm/fan` | Módulo `thinkpad_acpi`, `fan_control=1` |
| Otras notebooks | EC propio | NBFC (`nbfc-linux`) o `ectool`; modelo por modelo |
| GPU AMD | hwmon `amdgpu`, `pwm1` + `pwm1_enable` (1 manual, 2 auto) | Sin lectura de RPM en algunas placas |
| GPU NVIDIA | no usa hwmon | `nvidia-settings` / NVML, requiere X o permisos propios |
| Controladores USB/AIO | HID | `liquidctl` |
| Windows / macOS | no hay sysfs | Windows: Fan Control o librerías de LibreHardwareMonitor. macOS: `smcFanControl`/SMC (en Apple Silicon casi no se puede) |

En Linux:

1. `for d in /sys/class/hwmon/hwmon*; do echo $d $(cat $d/name); done`: qué chips hay. **Los números cambian entre arranques: buscá siempre por `name`.**
2. De cada uno: `fan*_input` (RPM), `fan*_label`, `pwm*`, `pwm*_enable`, `temp*_input` y `temp*_label`.
3. Permisos: `pwm*` suele ser solo de root. Que sin root dé `ENODATA` o `EINVAL` es normal en algunos drivers.
4. Si no hay `pwm*_enable` escribible o el módulo no existe, avisame: puede que ese equipo no se pueda controlar así.

## Etapa 2: probar el control con root

Antes de armar nada, una prueba supervisada. Preparame el script y pasame el comando exacto `! sudo bash …`. Debe:

1. Poner `pwm*_enable` en manual y llevar los ventiladores a **cada valor que después vayas a ofrecer como nivel** (en el original: 255, 224, 192, 160, 128 y 64), esperando a que las RPM se estabilicen (~30 s por escalón) y midiendo `fan*_input` y la temperatura cada pocos segundos.
2. Restaurar el modo automático al salir, pase lo que pase.
3. Dejar un log que yo pueda mostrarte.

Con el log, concluí:

- **Cuántos escalones reales hay.** En Dell no hay PWM continuo: valores intermedios se redondean al escalón de abajo o de arriba, y los menores al mínimo se redondean a ese mínimo. En el T7610 medido hay solo dos manuales: bajo (128 y 160; con 160 los de chasis oscilaron sin estabilizarse) y alto (192, 224 y 255 dieron lo mismo). Ofrecé como niveles distintos **solo los que midas distintos**.
- **Qué ventiladores se mueven juntos** y cuáles por separado.
- **Si la BIOS/EC pisa el valor** a los pocos segundos. Si lo pisa, hay que reaplicarlo en un bucle.
- **El mínimo seguro** (el escalón más bajo con RPM > 0) y **el máximo**.
- **Qué ventiladores son de CPU y cuáles de chasis** (por `fan*_label` o por cuál reacciona a la temperatura de la CPU).

## Etapa 3: la aplicación

Separá en tres piezas. Esto es lo que más pesa en el diseño:

1. **Servicio con privilegios (root).** Es el único que escribe en el hardware. Corre como servicio del sistema (systemd en Linux; servicio de Windows; LaunchDaemon en macOS).
   - Arranca **siempre en Auto**.
   - Guarda el modo **por ventilador** y lo reaplica cada ~2 s.
   - **Failsafe:** si la temperatura pasa un umbral, todo lo que no esté al máximo vuelve a Auto y avisa. Umbral de CPU según el procesador (el original usa 65°) y uno aparte para la GPU (75°). Cada ventilador mira la temperatura de su propio chip.
   - **Temperatura de trabajo (refuerzo):** si la CPU se queda `WORK_ABOVE_CPU` grados por encima de la de trabajo (`WORK_TEMP_CPU`) durante `WORK_MINUTES_CPU` minutos seguidos, los ventiladores del PC (no el de la GPU) van al máximo, sea cual sea el modo, hasta que la CPU baje a `WORK_TEMP_CPU - WORK_BELOW_CPU`; ahí vuelve el modo elegido (histéresis, el contador se reinicia si baja del umbral). Original: 39 / +7 / 10 min / -3. El estado del servicio expone `refuerzo`.
   - **Configuración con variables de entorno en inglés** (`FANCONTROL_WORK_TEMP_CPU`, `_WORK_ABOVE_CPU`, `_WORK_MINUTES_CPU`, `_WORK_BELOW_CPU`, `_LIMIT_CPU`, `_LIMIT_GPU`) en un archivo que lee la unidad (`EnvironmentFile`). El instalador agrega las que faltan con su valor por defecto y **no pisa** las que el usuario editó.
   - Al detenerse (señal o `ExecStopPost`) deja **todo en Auto**. Si la bandeja se cae, los ventiladores no pueden quedar en Mín.
2. **Consola sin privilegios.** `fancontrol <nivel> [objetivo]`.
   - Niveles: `auto min minmid mid midmax max` (los escalones entre el piso medido y 255).
   - Objetivos: `pc` (por defecto: los ventiladores del equipo, sin la GPU), `gpu`, `todos` (PC + GPU), `cpu`, `chasis` y el número de cada ventilador. Lo general va **separado en PC y GPU**: no mezcles el ventilador de la GPU en el "todos" por defecto.
   - Sin argumentos muestra modo, temperaturas y RPM. Código de salida distinto de cero si falla (para scripts) y `2` si el uso es inválido.
3. **Bandeja.** **Dos íconos, PC y GPU**, cada uno con su menú y su tooltip. PC: temperatura de CPU, un color por nivel, los niveles (radio), un submenú por ventilador con su RPM y su nivel, temperaturas, "Agrupar PC y GPU", "Iniciar con la sesión" y Salir. GPU: su temperatura y los niveles. Opción `agrupar=si|no` en un archivo de configuración del usuario (por defecto `no`): `si` deja un solo ícono con los dos bloques; para tener varios íconos en un proceso, cada uno necesita su propia ruta D-Bus (ícono y menú).
   - Linux con KDE: StatusNotifierItem + `com.canonical.dbusmenu`. En Wayland los íconos de bandeja de GTK 3 no sirven.
   - Linux con GNOME: necesita una extensión; si no la quiero, proponeme solo la consola.
   - Windows: área de notificación. macOS: barra de menú.
   - Una sola instancia; los ventiladores sin RPM (algunas GPU) se muestran como "sin lectura de RPM".
4. **Idioma.** Todos los textos en un solo catálogo (español e inglés en el original), elegido por el idioma del sistema (`LANG`, `LC_ALL`) y con una variable para forzarlo (`FANCONTROL_LANG=en`).

Consola y bandeja hablan con el servicio por un **socket local** (Unix socket en `/run/…`) que acepta solo mi usuario y root, y verifica quién se conecta (`SO_PEERCRED`). El servicio valida cada orden (objetivo conocido, PWM entero 1-255) y **no acepta rutas ni comandos**.

### Instalación

- Un `instalar.sh` (en bash) que se corre con `sudo` y **copia** el servicio a `/usr/local/lib/…`: root no debe ejecutar código que mi usuario pueda editar.
- Deja el comando en `/usr/bin` apuntando a esa copia, la unidad de systemd, el ícono y el acceso del menú.
- Si quiero `sudo` sin clave para el comando: una línea en `/etc/sudoers.d/` **validada con `visudo -cf`** antes de instalarla, y solo para ese comando (que es de root, no editable por mí). **sudo usa la última regla que coincide y lee `sudoers.d` en orden alfabético**: revisá los archivos que ya hay (por ejemplo uno con `%wheel ALL=(ALL:ALL) ALL`) y poné el nuevo con un nombre que quede después (`zz-…`), o seguirá pidiendo clave.
- Un `desinstalar.sh` que lo quite todo y deje los ventiladores en Auto.
- Un archivo `VERSION` en la raíz (solo `X.Y.Z`, que el código lee de ahí), un `CHANGELOG.md`, README y licencia MIT.

## Errores que ya cometimos (no los repitas)

- **Escribir 0.** En Dell es ventilador parado. Piso medido, siempre.
- **Asumir que 64 y 255 dan escalones distintos.** En Dell, 64 y 128 dieron lo mismo. Y 192 y 224 dieron lo mismo que 255 (el escalón alto, a ~5800 RPM), mientras que 160 siguió en el bajo. Los niveles intermedios hay que medirlos antes de prometerlos; si no se distinguen, no los ofrezcas como niveles distintos.
- **Dejar el modo manual si algo falla.** Todo cambio manual tiene que tener su vuelta a Auto: al salir, al detener el servicio y por temperatura.
- **Que el servicio dependa del disco del proyecto.** Si el repo está en un disco externo que no monta al arrancar, el servicio no arranca. Por eso se copia a `/usr/local/lib`.
- **Buscar el chip por `hwmonN`.** Cambia entre arranques; buscá por `name`.
- **Código del repo ejecutado como root.** Es una escalada de privilegios: copiá, no enlaces.
- **Nombres que pisan funciones.** En la bandeja, una variable de bucle con el mismo nombre que una función importada rompió el menú entero. Dos veces: la segunda fue `_`, la función de traducción, pisada por un `_` descartable. Revisalo.
- **Probar una bandeja nueva con otra ya abierta.** Con instancia única, la segunda se reenvía a la primera y parece que no pasó nada: matá la vieja antes.
- **Pisar la configuración del usuario al reinstalar.** El instalador reescribía todo el archivo de variables y perdía lo que el usuario había editado: tocá solo tu línea y agregá las que faltan.
- **Probar contra el hardware real sin una red de seguridad.** Probá primero con un sysfs falso (variables `FANCONTROL_SYSFS` y `FANCONTROL_SOCK`) y recién después en el equipo.

## Qué quiero al final

- Lo que quedó **probado en mi equipo** (qué escalones, qué ventiladores, el failsafe) y lo que no.
- Cómo instalarlo y cómo desinstalarlo, y cómo volver a Auto a mano si algo sale mal (`echo 2 | sudo tee /sys/class/hwmon/hwmonN/pwmM_enable` en Linux).
