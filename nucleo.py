"""Lógica común: lectura de sensores (sysfs, sin root) y cliente del servicio fancontrold."""
import json
import os
import socket
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
_L = (os.environ.get("FANCONTROL_LANG") or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower()
EN = {  # español (idioma base) -> inglés; se usa si FANCONTROL_LANG, LC_ALL, LC_MESSAGES o LANG empiezan con "en"
    "Auto": "Auto", "Mín": "Min", "Mín-medio": "Min-mid", "Medio": "Mid", "Medio-máx": "Mid-max", "Máx": "Max",
    "Chasis": "Chassis", "mixto": "mixed", "Mixto": "Mixed", "sin lectura de RPM": "no RPM reading",
    "Modo {} · CPU {}°": "Mode {} · CPU {}°", " · Ambiente {}°": " · Ambient {}°", " (forzado a Auto por temperatura)": " (forced to Auto by temperature)",
    " (forzado por temperatura)": " (forced by temperature)",
    "no hay servicio fancontrold ({}); ¿corriste ./instalar.sh?": "fancontrold service not available ({}); did you run ./instalar.sh?",
    "orden desconocida": "unknown command", "no autorizado": "not authorized",
    " · REFUERZO al máximo": " · BOOST at max",
    "refuerzo terminado: CPU {:.0f}° ≤ {:.0f}°, vuelve el modo elegido": "boost over: CPU {:.0f}° ≤ {:.0f}°, chosen mode restored",
    "refuerzo: CPU {:.0f}° ≥ {:.0f}° durante {:g} min, ventiladores del PC al máximo hasta {:.0f}°": "boost: CPU {:.0f}° ≥ {:.0f}° for {:g} min, PC fans at max until {:.0f}°",
    "no pude escribir {}: {}": "could not write {}: {}", "ventilador {} vuelve a Auto: {}": "fan {} back to Auto: {}",
    "fancontrold listo, modo auto": "fancontrold ready, mode auto",
    "Sin servicio: ejecutá ./instalar.sh": "No service: run ./instalar.sh", "Iniciar con la sesión": "Start with the session", "Agrupar PC y GPU": "Group PC and GPU",
    "Salir": "Quit", "Sin servicio fancontrold": "fancontrold service not available", "Conectando…": "Connecting…",
    "Ventiladores: Auto / Mín / Mín-medio / Medio / Medio-máx / Máx": "Fans: Auto / Min / Min-mid / Mid / Mid-max / Max", "Mín cancelado: vuelve a Auto": "Min cancelled: back to Auto",
    "Fancontrol {}": "Fancontrol {}",
}


def _(s):
    return EN.get(s, s) if _L.startswith("en") else s

VERSION = (RAIZ / "VERSION").read_text().strip()
SYSFS = os.environ.get("FANCONTROL_SYSFS", "/sys/class/hwmon")
SOCKET = os.environ.get("FANCONTROL_SOCK", "/run/fancontrol/sock")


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
                fans.append((i, f"{'CPU' if etiqueta.startswith('Processor') else _('Chasis')} {i}", rpm))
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
        raise FanError(_("no hay servicio fancontrold ({}); ¿corriste ./instalar.sh?").format(e)) from e
    if "error" in r:
        raise FanError(_(r["error"]))
    return r


# nivel -> PWM. Dell trabaja por escalones: en el T7610 medido: 128 y 160 = bajo; 192, 224 y 255 = alto (dos escalones reales).
PWM_NIVEL = {"min": "128", "minmid": "160", "mid": "192", "midmax": "224", "max": "255"}
NIVELES = {"auto": "auto", **PWM_NIVEL, **{str(i): str(max(i * 51, 128)) for i in range(6)}}  # 0-5 lineal; 0 = el mínimo seguro
ETIQUETA = {"auto": "Auto", "128": "Mín", "160": "Mín-medio", "192": "Medio", "224": "Medio-máx", "255": "Máx"}
OBJETIVOS = ("todos", "pc", "cpu", "chasis", "gpu")


def nombre(m):
    return _(ETIQUETA[m]) if m in ETIQUETA else f"PWM {m}"


def rpm_txt(r):
    return f"{r} RPM" if r is not None else _("sin lectura de RPM")


def modo_general(e):
    """Modo común de los ventiladores, o 'mixto'."""
    v = set(e["modos"].values())
    return v.pop() if len(v) == 1 else "mixto"


def resumen(e, s):
    m = e["modos"]
    pc = {k: v for k, v in m.items() if k != "gpu"}
    def etq(d):
        return nombre(modo_general({"modos": d})) if len(set(d.values())) == 1 else _("mixto")
    modo = "PC " + etq(pc) + (" · GPU " + nombre(m["gpu"]) if "gpu" in m else "")
    modo += _(" (forzado a Auto por temperatura)") if e.get("motivo") else ""
    modo += _(" · REFUERZO al máximo") if e.get("refuerzo") else ""
    rpm = " · ".join(f"{n} {nombre(m.get(str(i), 'auto'))}: {rpm_txt(r)}" for i, n, r in s["fans"])
    return _("Modo {} · CPU {}°").format(modo, f"{s['cpu']:.0f}") + (_(" · Ambiente {}°").format(f"{s['ambiente']:.0f}") if s["ambiente"] else "") + f"\n{rpm}"
