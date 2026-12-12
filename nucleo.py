"""Lógica común: lectura de sensores (sysfs, sin root) y cliente del servicio fancontrold."""
import json
import os
import socket
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VERSION = (RAIZ / "VERSION").read_text().strip()
SYSFS = os.environ.get("FANCONTROL_SYSFS", "/sys/class/hwmon")
SOCKET = os.environ.get("FANCONTROL_SOCK", "/run/fancontrol/sock")
MODOS = {"auto": "Auto", "max": "Máx", "min": "Mín"}


class FanError(Exception):
    pass


def hwmon(nombre, sysfs=SYSFS):
    """Carpetas hwmon con ese nombre (los números cambian entre arranques)."""
    return [d for d in sorted(Path(sysfs).glob("hwmon*")) if (d / "name").exists() and (d / "name").read_text().strip() == nombre]


def _num(ruta):
    try:
        return int(Path(ruta).read_text())
    except (OSError, ValueError):
        return None


def leer(sysfs=SYSFS):
    """Ventiladores (RPM) y temperaturas (°C) de la T7610: dell_smm + coretemp."""
    fans, cpu, amb = [], [], []
    for d in hwmon("dell_smm", sysfs):
        for i in range(1, 9):
            rpm = _num(d / f"fan{i}_input")
            if rpm is not None:
                etiqueta = (d / f"fan{i}_label").read_text().strip() if (d / f"fan{i}_label").exists() else ""
                fans.append((i, f"{'CPU' if etiqueta.startswith('Processor') else 'Chasis'} {i}", rpm))
        for t in d.glob("temp*_input"):
            etiqueta = (d / t.name.replace("_input", "_label")).read_text().strip()
            v = _num(t)
            if v is not None and v > 0:
                {"CPU": cpu, "Ambient": amb}.get(etiqueta, []).append(v / 1000)
    gpu, ig = [], 0
    for d in hwmon("amdgpu", sysfs):
        ig += 1
        if (d / "pwm1").exists():
            fans.append(("gpu" if ig == 1 else f"gpu{ig}", "GPU" if ig == 1 else f"GPU {ig}", _num(d / "fan1_input")))
        gpu += [v / 1000 for t in d.glob("temp*_input") if (v := _num(t)) and v > 0]
    for d in hwmon("coretemp", sysfs):
        cpu += [v / 1000 for t in d.glob("temp*_input") if (v := _num(t)) and v > 0]
    return {"fans": fans, "gpu": max(gpu) if gpu else None, "cpu": max(cpu) if cpu else None, "ambiente": max(amb) if amb else None}


def pedir(orden, ruta=SOCKET):
    """Manda una orden (auto|max|min|estado) al servicio y devuelve su estado."""
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(5)
            s.connect(ruta)
            s.sendall(orden.encode() + b"\n")
            r = json.loads(s.makefile().readline())
    except (OSError, ValueError) as e:
        raise FanError(f"no hay servicio fancontrold ({e}); ¿corriste ./instalar.sh?") from e
    if "error" in r:
        raise FanError(r["error"])
    return r


# nivel -> PWM. Dell trabaja por escalones: los intermedios pueden caer en el escalón de arriba o de abajo (sin verificar).
PWM_NIVEL = {"min": "128", "minmid": "160", "mid": "192", "midmax": "224", "max": "255"}
NIVELES = {"auto": "auto", **PWM_NIVEL, **{str(i): str(max(i * 51, 128)) for i in range(6)}}  # 0-5 lineal; 0 = el mínimo seguro
ETIQUETA = {"auto": "Auto", "128": "Mín", "160": "Mín-medio", "192": "Medio", "224": "Medio-máx", "255": "Máx"}
OBJETIVOS = ("todos", "cpu", "chasis", "gpu")


def nombre(m):
    return ETIQUETA.get(m, f"PWM {m}")


def rpm_txt(r):
    return f"{r} RPM" if r is not None else "sin lectura de RPM"


def modo_general(e):
    """Modo común de los ventiladores, o 'mixto'."""
    v = set(e["modos"].values())
    return v.pop() if len(v) == 1 else "mixto"


def resumen(e, s):
    m = e["modos"]
    modo = nombre(modo_general(e)) if len(set(m.values())) == 1 else "mixto"
    modo += " (forzado a Auto por temperatura)" if e.get("motivo") else ""
    rpm = " · ".join(f"{n} {nombre(m.get(str(i), 'auto'))}: {rpm_txt(r)}" if modo == "mixto" else f"{n}: {rpm_txt(r)}" for i, n, r in s["fans"])
    return f"Modo {modo} · CPU {s['cpu']:.0f}°" + (f" · Ambiente {s['ambiente']:.0f}°" if s["ambiente"] else "") + f"\n{rpm}"
