"""Menú para un ícono de bandeja (com.canonical.dbusmenu), sin dependencias extra."""
from gi.repository import Gio, GLib

XML = """<node><interface name="com.canonical.dbusmenu">
  <property name="Version" type="u" access="read"/><property name="TextDirection" type="s" access="read"/>
  <property name="Status" type="s" access="read"/><property name="IconThemePath" type="as" access="read"/>
  <method name="GetLayout"><arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
    <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method>
  <method name="GetGroupProperties"><arg type="ai" direction="in"/><arg type="as" direction="in"/>
    <arg type="a(ia{sv})" direction="out"/></method>
  <method name="GetProperty"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
  <method name="Event"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/>
    <arg type="u" direction="in"/></method>
  <method name="EventGroup"><arg type="a(isvu)" direction="in"/><arg type="ai" direction="out"/></method>
  <method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
  <method name="AboutToShowGroup"><arg type="ai" direction="in"/><arg type="ai" direction="out"/><arg type="ai" direction="out"/></method>
  <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
  <signal name="ItemsPropertiesUpdated"><arg type="a(ia{sv})"/><arg type="a(ias)"/></signal>
</interface></node>"""


class Menu:
    """Cada ítem es un dict: texto, accion, activo, tilde (None, True, False), radio, sub, clave. {} = separador.

    El id sale de la clave (o del texto), no de la posición: un clic sobre un menú viejo
    nunca dispara otra acción.
    """
    IFAZ = "com.canonical.dbusmenu"

    def __init__(self, bus, ruta="/MenuBar"):
        self.RUTA = ruta  # una ruta por menú: así un mismo proceso puede tener varios iconos
        self.bus, self.rev, self.ids = bus, 1, {}
        self.nodos = {0: ({"children-display": GLib.Variant("s", "submenu")}, [], None)}
        self.firma = None
        bus.register_object(self.RUTA, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self.metodo, self.propiedad, None)

    def poner(self, items):
        nodos = {}

        def armar(items, camino):
            hijos = []
            for n, it in enumerate(items):
                clave = camino + (it.get("clave", it.get("texto", n)),)
                i = self.ids.setdefault(clave, len(self.ids) + 1)
                if not it:
                    p = {"type": GLib.Variant("s", "separator")}
                else:
                    p = {"label": GLib.Variant("s", it["texto"].replace("_", "__")), "enabled": GLib.Variant("b", it.get("activo", True))}
                    if it.get("tilde") is not None:
                        p["toggle-type"] = GLib.Variant("s", "radio" if it.get("radio") else "checkmark")
                        p["toggle-state"] = GLib.Variant("i", int(it["tilde"]))
                    if "sub" in it:
                        p["children-display"] = GLib.Variant("s", "submenu")
                accion = it.get("accion") if it.get("activo", True) else None
                nodos[i] = (p, armar(it.get("sub", []), clave), accion)
                hijos.append(i)
            return hijos
        nodos[0] = (self.nodos[0][0], armar(items, ()), None)
        firma = {i: ({k: v.unpack() for k, v in p.items()}, h) for i, (p, h, _) in nodos.items()}
        self.nodos = nodos
        if firma == self.firma:
            return
        vieja, self.firma = self.firma or {}, firma
        # Estructura (ítems nuevos o que se fueron): LayoutUpdated, uno por cada padre que cambió.
        # KDE guarda cada submenú por separado, y al recibirlo reconstruye ese submenú: con un menú abierto parpadea.
        padres = [i for i, (_h, hijos) in sorted(firma.items())
                  if (hijos or i == 0) and (i not in vieja or vieja[i][1] != hijos)]
        # Solo cambió el texto, el tilde o si está activo (las RPM cambian en cada refresco): ItemsPropertiesUpdated,
        # que actualiza esos ítems sin reconstruir nada.
        cambios, raiz = [], False
        for i, (props, _h) in firma.items():
            if i in vieja and vieja[i][0] != props:
                if vieja[i][0].keys() != props.keys():
                    raiz = True  # cambió el tipo de ítem (un ítem pierde o gana propiedades): se rearma todo
                cambios.append((i, {k: v for k, v in nodos[i][0].items() if vieja[i][0].get(k) != props[k]}))
        if padres or raiz:
            self.rev += 1
            for i in ([0] if raiz else padres):
                self.bus.emit_signal(None, self.RUTA, self.IFAZ, "LayoutUpdated", GLib.Variant("(ui)", (self.rev, i)))
        if cambios and not raiz:
            self.bus.emit_signal(None, self.RUTA, self.IFAZ, "ItemsPropertiesUpdated",
                                 GLib.Variant("(a(ia{sv})a(ias))", (cambios, [])))

    def arbol(self, i, nivel):
        p, hijos, _ = self.nodos.get(i, ({}, [], None))
        return i, p, [GLib.Variant("(ia{sv}av)", self.arbol(h, nivel - 1)) for h in hijos] if nivel else []

    def evento(self, i, tipo):
        accion = self.nodos.get(i, (None, None, None))[2]
        if tipo == "clicked" and accion:
            GLib.idle_add(lambda: accion() and False)

    def metodo(self, _c, _s, _r, _i, nombre, params, inv):
        a, r = params.unpack(), None
        if nombre == "GetLayout":
            r = GLib.Variant("(u(ia{sv}av))", (self.rev, self.arbol(a[0], a[1])))
        elif nombre == "GetGroupProperties":
            r = GLib.Variant("(a(ia{sv}))", ([(i, self.nodos[i][0]) for i in a[0] or self.nodos if i in self.nodos],))
        elif nombre == "GetProperty":
            r = GLib.Variant("(v)", (self.nodos.get(a[0], ({},))[0].get(a[1], GLib.Variant("s", "")),))
        elif nombre == "Event":
            self.evento(a[0], a[1])
        elif nombre == "EventGroup":
            for e in a[0]:
                self.evento(e[0], e[1])
            r = GLib.Variant("(ai)", ([],))
        elif nombre == "AboutToShow":
            r = GLib.Variant("(b)", (a[0] != 0,))  # los submenús se vuelven a pedir al abrirlos
        elif nombre == "AboutToShowGroup":
            r = GLib.Variant("(aiai)", ([i for i in a[0] if i], []))
        inv.return_value(r)

    def propiedad(self, _c, _s, _r, _i, nombre):
        return {"Version": GLib.Variant("u", 3), "TextDirection": GLib.Variant("s", "ltr"),
                "Status": GLib.Variant("s", "normal"), "IconThemePath": GLib.Variant("as", [])}[nombre]
