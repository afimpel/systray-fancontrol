# <img src="fancontrol.svg" width="40" align="top" alt=""> Fancontrol: Auto / Min / Mid / Max

[Español](README.md) · **English**

Fan control for a **Dell Precision T7610** (`dell_smm_hwmon`, 4 fans, plus the `amdgpu` GPU fan) from the KDE system tray and the console.
The interface speaks English when the system language is English (`LANG=en_*`) or with `FANCONTROL_LANG=en`.

- `fancontrold`: systemd service (root). Applies the mode and watches the temperature.
- `fancontrol <level> [target]` (in `/usr/bin`): console. With no arguments it shows mode, temperatures and RPM.
  Level: `auto`, `min`, `minmid`, `mid`, `midmax`, `max` (or `0`-`5`). Target: `pc` (default: CPU + chassis), `gpu`, `all` (PC + GPU), `cpu`, `chassis` or `1`-`4` (a single fan).
  E.g. `sudo fancontrol max cpu`, `fancontrol auto`. The Spanish targets `todos` and `chasis` also work.
  Levels 0-5 are linear PWM (level × 51) floored at 128; 0 applies the safe minimum (it never stops a fan).
  **Note:** on the T7610 only two steps were measured (low at 128, high at 192 and 255); Mid is not an intermediate speed, and 160 and 224 are not measured.
  `sudo` is not needed: the service accepts your user and root.
- `fancontrol-tray`: two tray icons, each with its own menu: **PC** (CPU temperature, one color per level, the 6 levels and a submenu per fan with its RPM) and **GPU** (its temperature and the 6 levels). With `agrupar=si` in `~/.config/fancontrol/tray.conf` (or the "Group PC and GPU" menu item, which restarts the tray) you get a single icon with PC and GPU blocks in the same menu. Default: separate.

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
| Min | Manual, `pwm=128` (the lowest step; never 0 = stopped) | 1000 / 650 |
| Mid | Manual, `pwm=192` | 5800·5690 / 4600·4535 (**the same high step as Max**) |
| Min-mid, Mid-max | Manual, `pwm=160` and `224` | not measured |

Dell has no continuous PWM: it works in steps, and values below 128 are rounded up to 128. At 192 the machine already jumps to the high step (it rose within 6 s and stayed), so in practice there are **Auto, Min (low) and Mid/Max (high)**; the intermediate levels are kept in case another model tells them apart.

## Safety

- It always starts in **Auto**. When the service stops (or the tray dies, which doesn't matter) the fans go back to Auto.
- With the CPU at 65° or more, everything that is not at Max goes back to Auto and you get a notification (the GPU fan, at 75°); it stays in Auto until you pick another level.
- The service is copied to `/usr/local/lib/fancontrol`: root never runs code your user can edit. Only your user (and root) can talk to it through the socket.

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
