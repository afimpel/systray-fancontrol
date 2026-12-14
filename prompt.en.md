# <img src="fancontrol.svg" width="40" align="top" alt=""> Prompt: control your machine's fans

[Español](prompt.md) · **English**

To build something like this project for **your** hardware and **your** operating system.

> The original project was tested on a **Dell Precision T7610** (`dell_smm_hwmon`, 4 fans + `amdgpu` GPU) running
> **Parrot OS 7.x (Debian 13 base) with KDE**. For other machines and systems, this prompt is a starting point.

1. Open an assistant that can run commands on your PC (for example, Claude Code) in an empty folder.
2. Fill in the details below and paste everything after the line.
3. Don't type passwords in the chat. Tests that write to the hardware are run with `! sudo …` in the assistant's terminal.

---

I want to control the fans of this computer: **Auto / Min / Min-mid / Mid / Mid-max / Max**, for all fans and per fan.

**My details**

- Machine (vendor and model; on Linux: `cat /sys/class/dmi/id/{sys_vendor,product_name}`): [FILL IN]
- Operating system and desktop: [Windows 11 / macOS / Linux with KDE, GNOME…]
- Which fans I want to control: [all / CPU only / GPU too]
- What I want: [console / tray / both]
- Interface language: [English / Spanish / follow the system language]

**Reference:** https://github.com/afimpel/systray-fancontrol (Python, `dell_smm_hwmon`, tested on Parrot OS with KDE, MIT license).
Read its README and its code. Reuse what fits and adapt the rest to my machine.

## How to work

- Go in stages and show me that each one works before moving on.
- Find out what you can on your own. Ask me only what you can't verify.
- **Don't change any fan speed without telling me what you will write and for how long.** Reading sensors is fine.
- Every test that writes to the hardware goes in a script that **always restores automatic control** (`trap` on `EXIT INT TERM`), with a log, and I run it with `sudo`.
- **Never write 0 or switch a fan off.** The floor is the lowest step you **measure** as spinning.
- Always tell me what was tested on the machine and what wasn't.
- Use only my machine. Don't install anything beyond what I ask for.

## Stage 1: see what's there (no root)

What changes between machines is **the driver**, not the app. Find it out before writing a line:

| Platform | What it looks like | Where to start |
|---|---|---|
| Dell (Precision, Latitude, XPS…) | hwmon `dell_smm` | `dell_smm_hwmon` module; stepped PWM |
| Super I/O chip (`nct6775`, `it87`, `w83627`…) | hwmon with `pwm1..n` and `pwm1_enable` | Continuous PWM 0-255; see lm-sensors' `fancontrol`/`pwmconfig` |
| ThinkPad | `/proc/acpi/ibm/fan` | `thinkpad_acpi` module, `fan_control=1` |
| Other laptops | own EC | NBFC (`nbfc-linux`) or `ectool`; model by model |
| AMD GPU | hwmon `amdgpu`, `pwm1` + `pwm1_enable` (1 manual, 2 auto) | No RPM reading on some cards |
| NVIDIA GPU | doesn't use hwmon | `nvidia-settings` / NVML, needs X or its own permissions |
| USB/AIO controllers | HID | `liquidctl` |
| Windows / macOS | no sysfs | Windows: Fan Control or LibreHardwareMonitor libraries. macOS: `smcFanControl`/SMC (almost impossible on Apple Silicon) |

On Linux:

1. `for d in /sys/class/hwmon/hwmon*; do echo $d $(cat $d/name); done`: which chips exist. **The numbers change between boots: always look up by `name`.**
2. For each: `fan*_input` (RPM), `fan*_label`, `pwm*`, `pwm*_enable`, `temp*_input` and `temp*_label`.
3. Permissions: `pwm*` is usually root-only. Getting `ENODATA` or `EINVAL` without root is normal for some drivers.
4. If there is no writable `pwm*_enable` or the module doesn't exist, tell me: that machine may not be controllable this way.

## Stage 2: test control with root

Before building anything, a supervised test. Prepare the script and give me the exact `! sudo bash …` command. It must:

1. Set `pwm*_enable` to manual and drive the fans to **every value you will later offer as a level** (in the original: 255, 224, 192, 160, 128 and 64), waiting for the RPM to settle (~30 s per step) and measuring `fan*_input` and the temperature every few seconds.
2. Restore automatic mode on exit, no matter what.
3. Leave a log I can show you.

From the log, conclude:

- **How many real steps there are.** Dell has no continuous PWM: intermediate values round to the step below or above, and values under the minimum round up to it. On the measured T7610 there are only two manual steps: low (128 and 160; at 160 the chassis fans hunted without settling) and high (192, 224 and 255 gave the same). Offer as distinct levels **only those you measure as distinct**.
- **Which fans move together** and which separately.
- **Whether the BIOS/EC overrides the value** after a few seconds. If it does, it must be reapplied in a loop.
- **The safe minimum** (the lowest step with RPM > 0) and **the maximum**.
- **Which fans are CPU fans and which are chassis fans** (by `fan*_label` or by which one reacts to the CPU temperature).

## Stage 3: the application

Split it into three pieces. This weighs the most in the design:

1. **Privileged service (root).** The only one that writes to the hardware. It runs as a system service (systemd on Linux; Windows service; LaunchDaemon on macOS).
   - It **always starts in Auto**.
   - It stores the mode **per fan** and reapplies it every ~2 s.
   - **Failsafe:** if the temperature crosses a threshold, everything that is not at maximum goes back to Auto and notifies. CPU threshold according to the processor (the original uses 65°) and a separate one for the GPU (75°). Each fan watches the temperature of its own chip.
   - **Working temperature (boost):** if the CPU stays `WORK_ABOVE_CPU` degrees over the working temperature (`WORK_TEMP_CPU`) for `WORK_MINUTES_CPU` straight minutes, the PC fans (not the GPU one) go to maximum whatever the mode, until the CPU drops to `WORK_TEMP_CPU - WORK_BELOW_CPU`; then the chosen mode comes back (hysteresis; the counter resets if it falls under the threshold). Original: 39 / +7 / 10 min / -3. The service status exposes `refuerzo` (boost).
   - **Configuration through environment variables in English** (`FANCONTROL_WORK_TEMP_CPU`, `_WORK_ABOVE_CPU`, `_WORK_MINUTES_CPU`, `_WORK_BELOW_CPU`, `_LIMIT_CPU`, `_LIMIT_GPU`) in a file the unit reads (`EnvironmentFile`). The installer adds the missing ones with their default and **never overwrites** what the user edited.
   - On stop (signal or `ExecStopPost`) it leaves **everything in Auto**. If the tray dies, the fans must not be left at Min.
2. **Unprivileged console.** `fancontrol <level> [target]`.
   - Levels: `auto min minmid mid midmax max` (the steps between the measured floor and 255; if some turn out equal, don't offer them as different).
   - Targets: `pc` (default: the machine's fans, without the GPU), `gpu`, `all` (PC + GPU), `cpu`, `chassis` and each fan's number. General controls are **split into PC and GPU**: don't mix the GPU fan into the default "all".
   - With no arguments it shows mode, temperatures and RPM. Non-zero exit code on failure (for scripts) and `2` on invalid usage.
3. **Tray.** **Two icons, PC and GPU**, each with its own menu and tooltip. PC: CPU temperature, one color per level, the levels (radio), a submenu per fan with its RPM and level, temperatures, "Group PC and GPU", "Start with the session" and Quit. GPU: its temperature and the levels. An `agrupar=si|no` option in a per-user config file (default `no`): `si` gives a single icon with both blocks; to have several icons in one process, each needs its own D-Bus path (icon and menu).
   - Linux with KDE: StatusNotifierItem + `com.canonical.dbusmenu`. On Wayland, GTK 3 tray icons don't work.
   - Linux with GNOME: needs an extension; if I don't want it, propose the console only.
   - Windows: notification area. macOS: menu bar.
   - A single instance; fans without RPM (some GPUs) are shown as "no RPM reading".
4. **Language.** All user-facing text in one catalog (Spanish and English in the original), picked from the system locale (`LANG`, `LC_ALL`) with an override variable (`FANCONTROL_LANG=en`).

Console and tray talk to the service through a **local socket** (Unix socket under `/run/…`) that accepts only my user and root, and verifies who connects (`SO_PEERCRED`). The service validates every command (known target, integer PWM 1-255) and **accepts no paths or commands**.

### Installation

- An `instalar.sh` (in bash) run with `sudo` that **copies** the service to `/usr/local/lib/…`: root must not run code that my user can edit.
- It puts the command in `/usr/bin` pointing at that copy, plus the systemd unit, the icon and the menu entry.
- If I want passwordless `sudo` for the command: one line in `/etc/sudoers.d/` **validated with `visudo -cf`** before installing it, and only for that command (which is root-owned, not editable by me). **sudo uses the last matching rule and reads `sudoers.d` in alphabetical order**: check the files already there (for example one with `%wheel ALL=(ALL:ALL) ALL`) and name the new one so it sorts after them (`zz-…`), or it will keep asking for a password.
- An `desinstalar.sh` that removes everything and leaves the fans in Auto.
- A `VERSION` file at the root (just `X.Y.Z`, which the code reads from there), a `CHANGELOG.md`, a README and an MIT license.

## Mistakes we already made (don't repeat them)

- **Writing 0.** On Dell that's a stopped fan. Always the measured floor.
- **Assuming 64 and 255 give different steps.** On Dell, 64 and 128 gave the same. 192 and 224 gave the same as 255 (the high step, ~5800 RPM), while 160 stayed on the low one. Intermediate levels must be measured before promising them; if they can't be told apart, don't offer them as distinct levels.
- **Leaving manual mode if something fails.** Every manual change needs its way back to Auto: on exit, on service stop, and by temperature.
- **Making the service depend on the project's disk.** If the repo is on an external drive that isn't mounted at boot, the service won't start. That's why it's copied to `/usr/local/lib`.
- **Looking up the chip by `hwmonN`.** It changes between boots; look up by `name`.
- **Running repo code as root.** That's a privilege escalation: copy, don't link.
- **Names that shadow functions.** In the tray, a loop variable with the same name as an imported function broke the whole menu. Twice: the second time it was `_`, the translation function, shadowed by a throwaway `_`. Check it.
- **Testing a new tray with another one already open.** With a single instance, the second one forwards to the first and it looks like nothing happened: kill the old one first.
- **Overwriting the user's config on reinstall.** The installer rewrote the whole variables file and lost what the user had edited: touch only your own line and add the missing ones.
- **Testing against real hardware without a safety net.** Test first with a fake sysfs (`FANCONTROL_SYSFS` and `FANCONTROL_SOCK` variables) and only then on the machine.

## What I want at the end

- What was **tested on my machine** (which steps, which fans, the failsafe) and what wasn't.
- How to install it and uninstall it, and how to get back to Auto by hand if something goes wrong (`echo 2 | sudo tee /sys/class/hwmon/hwmonN/pwmM_enable` on Linux).
