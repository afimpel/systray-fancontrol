# <img src="fancontrol.svg" width="40" align="top" alt=""> Fancontrol: Auto / Min / Min-mid / Mid / Mid-max / Max

[Español](README.md) · **English**

Fan control for a **Dell Precision T7610** (`dell_smm_hwmon`, 4 fans, plus the `amdgpu` GPU fan) from the KDE system tray and the console.
The interface speaks English when the system language is English (`LANG=en_*`) or with `FANCONTROL_LANG=en`.

- `fancontrold`: systemd service (root). Applies the mode and watches the temperature.
- `fancontrol <level> [target]` (in `/usr/bin`): console. With no arguments it shows mode, temperatures and RPM.
  Level: `auto`, `min`, `minmid`, `mid`, `midmax`, `max` (or `0`-`5`). Target: `pc` (default: CPU + chassis), `gpu`, `all` (PC + GPU), `cpu`, `chassis` or `1`-`4` (a single fan).
  E.g. `sudo fancontrol max cpu`, `fancontrol auto`. The Spanish targets `todos` and `chasis` also work.
  Levels 0-5 are linear PWM (level × 51) floored at 128; 0 applies the safe minimum (it never stops a fan).
  **Note:** on the T7610 there are only two manual steps, measured across all 5 levels: **low** (128 and 160) and **high** (192, 224 and 255). The middle levels are not intermediate speeds.
  `sudo` is not needed: the service accepts your user and root.
- `fancontrol-tray`: two tray icons, each with its own menu: **PC** (CPU temperature, one color per level, the 6 levels and a submenu per fan with its RPM) and **GPU** (its temperature and the 6 levels). With `agrupar=si` in `~/.config/fancontrol/tray.conf` (or the "Group PC and GPU" menu item, which restarts the tray) you get a single icon with PC and GPU blocks in the same menu. Default: separate.
- **Working temperature** (in `/etc/fancontrol.env`, kept by the installer): if the CPU stays above `FANCONTROL_WORK_TEMP_CPU` + `FANCONTROL_WORK_ABOVE_CPU` (39 + 7 = 46 °C) for `FANCONTROL_WORK_MINUTES_CPU` (10) straight minutes, the PC fans go to 255 —whatever the mode— until the CPU drops to `FANCONTROL_WORK_TEMP_CPU` − `FANCONTROL_WORK_BELOW_CPU` (39 − 3 = 36 °C); then the chosen mode comes back. After editing: `sudo systemctl restart fancontrold`.

## Screenshots

The two tray icons, each with its own menu. This is the real menu tree (`com.canonical.dbusmenu`) of the running program,
drawn with Qt and the Breeze style (not a desktop screenshot). Everything was at Auto when captured.

**PC** icon, with one fan's submenu open:

![PC menu](capturas/menu-en.png)

**GPU** icon:

![GPU menu](capturas/menu-gpu-en.png)

Tooltips (the actual text the program publishes), with the mode, the temperature and the RPM:

![PC tooltip](capturas/tooltip-en.png) ![GPU tooltip](capturas/tooltip-gpu-en.png)

Tray icon, with the CPU temperature and one color per level:

| <img src="capturas/icono-auto.png" width="48" alt="Auto"> | <img src="capturas/icono-min.png" width="48" alt="Min"> | <img src="capturas/icono-minmid.png" width="48" alt="Min-mid"> | <img src="capturas/icono-mid.png" width="48" alt="Mid"> | <img src="capturas/icono-midmax.png" width="48" alt="Mid-max"> | <img src="capturas/icono-max.png" width="48" alt="Max"> | <img src="capturas/icono-mixto.png" width="48" alt="Mixed"> |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Auto | Min | Min-mid | Mid | Mid-max | Max | Mixed |

## Modes (measured on the machine)

| Mode | What it does | Approx. RPM (CPU / chassis) |
|---|---|---|
| Auto | BIOS control (`pwm_enable=2`) | 3600 / 2550 at idle |
| Max | Manual, `pwm=255` | 5750·5650 / 4250 |
| Min | Manual, `pwm=128` (low step; never 0 = stopped) | 1000 / 650 |
| Min-mid | Manual, `pwm=160` | ~830 / **unstable** (250-2000): low step, worse than Min on the chassis fans |
| Mid, Mid-max | Manual, `pwm=192` and `224` | 5800·5700 / 4600·4550 (**the same high step as Max**) |

Dell has no continuous PWM: it works in steps, and values below 128 are rounded up to 128. The cut between low and high lies between 160 and 192 (at 192 the machine rises within ~6 s and stays), so in practice there are **Auto, low (Min, Min-mid) and high (Mid, Mid-max, Max)**. The intermediate levels are kept as aliases, for compatibility and in case another model tells them apart.

## Safety

- It always starts in **Auto**. When the service stops (or the tray dies, which doesn't matter) the fans go back to Auto.
- With the CPU at 65° or more (`FANCONTROL_LIMIT_CPU`), everything that is not at Max goes back to Auto and you get a notification (the GPU fan, at 75°: `FANCONTROL_LIMIT_GPU`); it stays in Auto until you pick another level.
- If the CPU stays above 46 °C for 10 min, the PC is boosted to 100 % until it drops to 36 °C (see Configuration).
- The service is copied to `/usr/local/lib/fancontrol`: root never runs code your user can edit. Only your user (and root) can talk to it through the socket.

## Configuration

Variables in `/etc/fancontrol.env` (the installer adds the missing ones with their default and never overwrites what you edited). After editing: `sudo systemctl restart fancontrold.service`.

| Variable | Default | What it does |
|---|---|---|
| `FANCONTROL_WORK_TEMP_CPU` | 39 | CPU working temperature (°C) |
| `FANCONTROL_WORK_ABOVE_CPU` | 7 | Degrees above the working temperature that trigger the boost (39 + 7 = 46 °C) |
| `FANCONTROL_WORK_MINUTES_CPU` | 10 | Straight minutes above it before it kicks in (decimals allowed) |
| `FANCONTROL_WORK_BELOW_CPU` | 3 | The boost (PC at 100 %) lasts until the CPU is this many degrees under the working temperature (39 − 3 = 36 °C) |
| `FANCONTROL_LIMIT_CPU` | 65 | CPU at this value or more: anything not at Max goes back to Auto |
| `FANCONTROL_LIMIT_GPU` | 75 | Same for the GPU |

The old names `FANCONTROL_LIMITE_MIN` and `FANCONTROL_LIMITE_GPU` still work. The boost only touches the PC fans (CPU and chassis), not the GPU one.

## Installation

```bash
sudo ./instalar.sh        # service + icon + /usr/bin/fancontrol
./fancontrol-tray &       # tray ("Start with the session" in its menu)
./fancontrol max
```

Needs Python 3 with the system PyGObject and pycairo. Uninstall: `sudo ./desinstalar.sh`.
The installer also adds `/etc/sudoers.d/zz-fancontrol-wheel` (passwordless `sudo fancontrol` for the `wheel` group), validated with `visudo`.

## Pending / not tested

- GPU fan (amdgpu, RX 550): included as `gpu` and in `all`; it reports no RPM and its steps are not measured. Own failsafe: GPU ≥ 75° goes back to Auto.
- Other Dell models: the logic is that of `dell_smm`, but the steps are unverified.

## Another machine or another operating system?

[prompt.en.md](prompt.en.md) has a prompt to build the same thing for your hardware with an AI assistant.
