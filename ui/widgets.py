# -*- coding: utf-8 -*-
"""
Widgets y helpers visuales de FutbolTrain (Kivy 2.3.0).
Responsive: medidas en dp/sp, layouts flexibles y textos que se
reajustan al ancho disponible.
"""
import math
import sys
import time

from kivy.app import App
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

# ---------------------------------------------------------------- paleta
_LIGHT = {
    "PRIMARY": "#1e3a8a", "PRIMARY_DARK": "#16295e", "PRIMARY_SOFT": "#e8eefb",
    "ACCENT": "#f59e0b", "SUCCESS": "#0e9f6e", "SUCCESS_SOFT": "#e3f6ee",
    "WARNING": "#d97706", "WARNING_SOFT": "#fef3e2",
    "DANGER": "#dc2626", "DANGER_SOFT": "#feecec",
    "CARD": "#ffffff", "BG": "#f5f7fa", "TEXT": "#17233b",
    "MUTED": "#64748b", "BORDER": "#e2e8f0",
}
_DARK = {
    "PRIMARY": "#3b82f6", "PRIMARY_DARK": "#2563eb", "PRIMARY_SOFT": "#1e3a5f",
    "ACCENT": "#f59e0b", "SUCCESS": "#10b981", "SUCCESS_SOFT": "#123a2d",
    "WARNING": "#f59e0b", "WARNING_SOFT": "#3a2a12",
    "DANGER": "#f87171", "DANGER_SOFT": "#3f1d1d",
    "CARD": "#1e293b", "BG": "#0f172a", "TEXT": "#f1f5f9",
    "MUTED": "#94a3b8", "BORDER": "#334155",
}

PRIMARY = _LIGHT["PRIMARY"]
PRIMARY_DARK = _LIGHT["PRIMARY_DARK"]
PRIMARY_SOFT = _LIGHT["PRIMARY_SOFT"]
ACCENT = _LIGHT["ACCENT"]
SUCCESS = _LIGHT["SUCCESS"]
SUCCESS_SOFT = _LIGHT["SUCCESS_SOFT"]
WARNING = _LIGHT["WARNING"]
WARNING_SOFT = _LIGHT["WARNING_SOFT"]
DANGER = _LIGHT["DANGER"]
DANGER_SOFT = _LIGHT["DANGER_SOFT"]
CARD = _LIGHT["CARD"]
BG = _LIGHT["BG"]
TEXT = _LIGHT["TEXT"]
MUTED = _LIGHT["MUTED"]
BORDER = _LIGHT["BORDER"]


def apply_theme(dark=False):
    """
    Aplica la paleta clara u oscura a este módulo y a las pantallas ya
    importadas (que trajeron los nombres con `from ui.widgets import ...`).
    Quien llama debe reconstruir la jerarquía de widgets para que los
    canvas ya dibujados tomen los colores nuevos (ver App en main.py).
    """
    palette = _DARK if dark else _LIGHT
    globals().update(palette)
    for mod_name in ("ui.screens", "ui.tracker_screen", "ui.timer_screen"):
        mod = sys.modules.get(mod_name)
        if mod is not None:
            for key, value in palette.items():
                setattr(mod, key, value)
    return palette


def rgba(hexcolor, alpha=1.0):
    """'#rrggbb' o '#rrggbbaa' -> tupla RGBA de Kivy."""
    h = hexcolor.lstrip("#")
    a = alpha
    if len(h) == 8:  # RRGGBBAA
        a = alpha * (int(h[6:8], 16) / 255.0)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0, a)


def paint(widget, hexcolor):
    """Pinta el fondo sólido detrás del widget (sigue pos/size)."""
    with widget.canvas.before:
        col = Color(*rgba(hexcolor))
        rect = Rectangle()

    def _upd(inst, *a):
        rect.pos = inst.pos
        rect.size = inst.size

    widget.bind(pos=_upd, size=_upd)
    _upd(widget)
    return widget


# ---------------------------------------------------------------- widgets
class RoundedButton(Button):
    """Botón con fondo redondeado dibujado en canvas (sin textura)."""

    def __init__(self, bg=None, radius=16, pressed_scale=0.84,
                 text_color="#ffffff", **kw):
        if bg is None:
            bg = PRIMARY
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("border", (0, 0, 0, 0))
        kw.setdefault("color", rgba(text_color))
        kw.setdefault("bold", True)
        super().__init__(**kw)
        self._bg = bg
        self._pressed_scale = pressed_scale
        with self.canvas.before:
            self._col = Color(*rgba(bg))
            self._rr = RoundedRectangle(radius=[dp(radius)] * 4)
        self._upd()
        self.bind(pos=self._upd, size=self._upd, state=self._upd)

    def _upd(self, *a):
        self._rr.pos = self.pos
        self._rr.size = self.size
        col = rgba(self._bg)
        if self.state == "down":
            col = tuple(v * self._pressed_scale for v in col[:3]) + (col[3],)
        self._col.rgba = col

    def set_bg(self, bg):
        self._bg = bg
        self._upd()


class CircleButton(Button):
    """Botón circular (para el check de ejercicios)."""

    def __init__(self, bg=None, text_color="#ffffff", **kw):
        if bg is None:
            bg = PRIMARY
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("border", (0, 0, 0, 0))
        kw.setdefault("color", rgba(text_color))
        kw.setdefault("bold", True)
        super().__init__(**kw)
        self._bg = bg
        with self.canvas.before:
            self._col = Color(*rgba(bg))
            self._el = Ellipse()
        self._upd()
        self.bind(pos=self._upd, size=self._upd, state=self._upd)

    def _upd(self, *a):
        self._el.pos = self.pos
        self._el.size = self.size
        col = rgba(self._bg)
        if self.state == "down":
            col = tuple(v * 0.85 for v in col[:3]) + (col[3],)
        self._col.rgba = col

    def set_bg(self, bg):
        self._bg = bg
        self._upd()


class RoundedCard(BoxLayout):
    """Tarjeta con esquinas redondeadas y sombra suave."""

    def __init__(self, bg=None, radius=18, shadow=True, **kw):
        if bg is None:
            bg = CARD
        super().__init__(**kw)
        self._shadow = shadow
        with self.canvas.before:
            if shadow:
                self._scol = Color(0.10, 0.14, 0.22, 0.07)
                self._srr = RoundedRectangle(radius=[dp(radius)] * 4)
            self._col = Color(*rgba(bg))
            self._rr = RoundedRectangle(radius=[dp(radius)] * 4)
        self._upd()
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *a):
        self._rr.pos = self.pos
        self._rr.size = self.size
        if self._shadow:
            self._srr.pos = (self.pos[0], self.pos[1] - dp(3))
            self._srr.size = self.size


class ChipLabel(Label):
    """Etiqueta pill de una línea (categoría / estado)."""

    def __init__(self, bg, fg, **kw):
        super().__init__(size_hint=(None, None), **kw)
        with self.canvas.before:
            self._col = Color(*rgba(bg))
            self._rr = RoundedRectangle(radius=[dp(20)] * 4)
        self.bind(texture_size=self._on_tex, pos=self._upd, size=self._upd)
        self._on_tex(self, self.texture_size)

    def _on_tex(self, inst, ts):
        self.width = ts[0] + dp(20)
        self.height = ts[1] + dp(10)

    def _upd(self, *a):
        self._rr.pos = self.pos
        self._rr.size = self.size


class FancyProgressBar(Widget):
    """Barra de progreso pill dibujada en canvas (responsive al ancho)."""

    def __init__(self, color_hex=None, track_hex=None, **kw):
        if color_hex is None:
            color_hex = PRIMARY
        if track_hex is None:
            track_hex = BORDER
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(10))
        super().__init__(**kw)
        self._value = 0
        self._max = 1
        with self.canvas.before:
            self._ct = Color(*rgba(track_hex))
            self._rt = RoundedRectangle(radius=[dp(5)] * 4)
            self._cf = Color(*rgba(color_hex))
            self._rf = RoundedRectangle(radius=[dp(5)] * 4)
        self._upd()
        self.bind(pos=self._upd, size=self._upd)

    def set_value(self, value, maximum):
        self._value = value
        self._max = max(int(maximum), 1)
        self._upd()

    def _upd(self, *a):
        r = max(self.height / 2.0, 0.0)
        try:
            self._rt.radius = [r] * 4
            self._rf.radius = [r] * 4
        except Exception:
            pass
        self._rt.pos = self.pos
        self._rt.size = self.size
        frac = min(max(self._value / float(self._max), 0.0), 1.0)
        fw = self.width * frac
        if self._value > 0:
            fw = max(fw, self.height)
        self._rf.pos = self.pos
        self._rf.size = (fw, self.height)


class Avatar(FloatLayout):
    """Círculo con la inicial del jugador."""

    def __init__(self, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(88), dp(88)))
        super().__init__(**kw)
        with self.canvas.before:
            self._col = Color(*rgba(PRIMARY_SOFT))
            self._el = Ellipse()
        self.lbl = Label(text="J", font_size=sp(34), bold=True,
                         color=rgba(PRIMARY), halign="center", valign="middle")
        self.add_widget(self.lbl)
        self.bind(pos=self._upd, size=self._upd)
        self._upd()

    def _upd(self, *a):
        self._el.pos = self.pos
        self._el.size = self.size
        self.lbl.pos = self.pos
        self.lbl.size = self.size
        self.lbl.text_size = self.size

    def set_letter(self, text):
        # Acepta 1-2 caracteres (inicial del nombre o número de nivel).
        t = str(text).strip()
        self.lbl.text = (t[:2].upper() if t else "J")


# ---------------------------------------------------------------- helpers
def mk_label(text, size=15, color=None, bold=False, halign="left", alpha=1.0):
    """Label con wrap automático: se ajusta al ancho disponible (responsive)."""
    if color is None:
        color = TEXT
    lbl = Label(text=text, font_size=sp(size), color=rgba(color, alpha),
                bold=bold, halign=halign, valign="middle",
                size_hint_y=None, height=sp(size) + dp(8))
    lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(6)))
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    return lbl


def section_title(text):
    return mk_label(text.upper(), size=13, bold=True, color=MUTED)


def scroll_content(padding=18):
    """Devuelve (ScrollView, BoxLayout interno vertical)."""
    inner = BoxLayout(orientation="vertical", spacing=dp(14),
                      padding=(dp(padding), dp(padding)),
                      size_hint_y=None)
    inner.bind(minimum_height=inner.setter("height"))
    scroll = ScrollView(size_hint=(1, 1))
    scroll.add_widget(inner)
    return scroll, inner


def make_tappable(widget, callback, exclude=None):
    """
    Activa `callback` solo ante un TAP real, nunca durante un scroll.

    Corrección Fase 1: antes se usaba on_touch_down, que dispara al apoyar
    el dedo, así que al empezar a desplazar la lista igual se abría el
    ejercicio. Ahora se registra la bajada y se confirma en la subida
    solo si:
      - el dedo se soltó dentro del widget,
      - se movió menos de dp(14) (umbral de scroll),
      - la pulsación duró menos de 0,6 segundos.
    Si el toque cae sobre `exclude` (ej. el botón de check), no actúa:
    ese botón ya consume su propio toque.
    """
    state = {}

    def _down(inst, touch):
        state["pos"] = (touch.x, touch.y)
        state["time"] = time.monotonic()
        return False  # no consumir: el ScrollView puede querer scrollear

    def _up(inst, touch):
        if exclude is not None and exclude.collide_point(touch.x, touch.y):
            return False
        start = state.pop("pos", None)
        started = state.pop("time", None)
        if start is None or started is None:
            return False
        dx = touch.x - start[0]
        dy = touch.y - start[1]
        if (dx * dx + dy * dy) ** 0.5 > dp(14):
            return False  # fue un scroll, no un tap
        if time.monotonic() - started > 0.6:
            return False  # pulsación larga: no es un tap
        if not inst.collide_point(touch.x, touch.y):
            return False  # se soltó fuera de la tarjeta
        callback()
        return True

    widget.bind(on_touch_down=_down, on_touch_up=_up)
    return widget


def header(title, subtitle="", on_back=None):
    """Header estándar: botón volver redondeado + título/subtítulo."""
    box = BoxLayout(orientation="horizontal", spacing=dp(12),
                    padding=(dp(16), dp(10)), size_hint_y=None, height=dp(76))
    if on_back:
        back = RoundedButton(bg=PRIMARY_SOFT, radius=14, text_color=PRIMARY,
                             text="<", font_size=sp(22),
                             size_hint=(None, None), size=(dp(44), dp(44)))
        back.bind(on_press=lambda *a: on_back())
        box.add_widget(back)
    texts = BoxLayout(orientation="vertical", size_hint_y=1)
    texts.add_widget(mk_label(title, size=20, bold=True))
    if subtitle:
        texts.add_widget(mk_label(subtitle, size=13, color=MUTED))
    box.add_widget(texts)
    return box


def bottom_nav(screen, active):
    """Barra inferior de navegación (Inicio/Posiciones/Progreso/Perfil)."""
    bar = BoxLayout(orientation="horizontal", spacing=dp(8),
                    padding=(dp(12), dp(10)), size_hint_y=None, height=dp(66))
    paint(bar, CARD)

    def go(name):
        def _cb(*a):
            if screen.manager:
                screen.manager.current = name
        return _cb

    for key, label in (("home", "Inicio"), ("positions", "Posiciones"),
                       ("progress", "Progreso"), ("profile", "Perfil")):
        is_active = (key == active)
        btn = RoundedButton(
            bg=PRIMARY if is_active else "#eef2f7", radius=14,
            text_color="#ffffff" if is_active else MUTED,
            text=label, font_size=sp(13), size_hint=(1, None), height=dp(44))
        btn.bind(on_press=go(key))
        bar.add_widget(btn)
    return bar


def screen_root():
    root = BoxLayout(orientation="vertical")
    paint(root, BG)
    return root


def app():
    return App.get_running_app()


class RouteCanvas(Widget):
    """
    Dibuja la ruta GPS en un canvas de Kivy (sin mapas online).
    Normaliza lat/lon al rectángulo disponible, traza la polilínea y
    marca inicio (verde) y punto actual (ámbar).
    """

    def __init__(self, **kw):
        super().__init__(**kw)
        self._route = []
        self._lbl = Label(
            text="La ruta aparecerá aquí mientras grabas.",
            font_size=sp(13), color=rgba(MUTED),
            halign="center", valign="middle")
        self.add_widget(self._lbl)
        with self.canvas:
            self._grid_col = Color(0.10, 0.14, 0.22, 0.09)
            self._grid = [Line(width=dp(1)) for _ in range(10)]
            self._line_col = Color(*rgba(PRIMARY))
            self._line = Line(width=dp(2.5))
            self._start_col = Color(*rgba(SUCCESS))
            self._start = Ellipse(size=(0, 0))
            self._end_col = Color(*rgba(ACCENT))
            self._end = Ellipse(size=(0, 0))
        self.bind(pos=self._upd, size=self._upd)
        self._upd()

    def set_route(self, points):
        self._route = list(points)
        self._lbl.opacity = 0 if len(self._route) >= 1 else 1
        self._upd()

    def clear(self):
        self.set_route([])

    def _upd(self, *a):
        self._lbl.pos = self.pos
        self._lbl.size = self.size
        self._lbl.text_size = self.size
        # Grilla de fondo (efecto mapa, sin conexión a internet).
        _pad = dp(16)
        _iw = max(self.width - 2 * _pad, dp(10))
        _ih = max(self.height - 2 * _pad, dp(10))
        for _idx, _gl in enumerate(self._grid):
            _f = (_idx % 5 + 1) / 6.0
            if _idx < 5:
                _x = self.pos[0] + _pad + _iw * _f
                _gl.points = [_x, self.pos[1] + _pad,
                              _x, self.pos[1] + self.height - _pad]
            else:
                _y = self.pos[1] + _pad + _ih * _f
                _gl.points = [self.pos[0] + _pad, _y,
                              self.pos[0] + self.width - _pad, _y]
        if not self._route:
            self._line.points = []
            self._start.size = (0, 0)
            self._end.size = (0, 0)
            return
        pad = dp(16)
        inner_w = max(self.width - 2 * pad, dp(10))
        inner_h = max(self.height - 2 * pad, dp(10))
        lats = [p[0] for p in self._route]
        lons = [p[1] for p in self._route]
        min_lat, max_lat = min(lats), max(lats)
        min_lon, max_lon = min(lons), max(lons)
        range_lat = max_lat - min_lat
        range_lon = max_lon - min_lon

        def _map(lat, lon):
            fx = ((lon - min_lon) / range_lon) if range_lon > 0 else 0.5
            fy = ((lat - min_lat) / range_lat) if range_lat > 0 else 0.5
            return (self.pos[0] + pad + fx * inner_w,
                    self.pos[1] + pad + fy * inner_h)

        pts = [_map(lat, lon) for lat, lon in self._route]
        self._line.points = [coord for pt in pts for coord in pt]
        dot = dp(12)
        sx, sy = pts[0]
        self._start.pos = (sx - dot / 2, sy - dot / 2)
        self._start.size = (dot, dot)
        ex, ey = pts[-1]
        self._end.pos = (ex - dot / 2, ey - dot / 2)
        self._end.size = (dot, dot)


class BarChart(FloatLayout):
    """
    Gráfico de barras de los últimos 7 días (Fase 4), dibujado en canvas.
    set_series([{date, distance_m, label}, ...], today_index): la barra
    del día actual va en ámbar y las demás en azul. Responsive: las
    barras ocupan el ancho disponible (slot = width / 7).
    """

    def __init__(self, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(190))
        super().__init__(**kw)
        self._days = []
        self._today_index = -1
        with self.canvas:
            self._track_col = Color(*rgba("#e2e8f0"))
            self._tracks = [RoundedRectangle(radius=[dp(8)] * 4)
                            for _ in range(7)]
            self._bar_cols = []
            self._bars = []
            for _ in range(7):
                self._bar_cols.append(Color(*rgba(PRIMARY)))
                self._bars.append(RoundedRectangle(radius=[dp(8)] * 4))
        self._val_labels = []
        self._day_labels = []
        for _ in range(7):
            val = Label(text="", font_size=sp(11), bold=True,
                        color=rgba(PRIMARY), halign="center", valign="middle")
            self.add_widget(val)
            self._val_labels.append(val)
            day = Label(text="", font_size=sp(11), bold=True,
                        color=rgba(MUTED), halign="center", valign="middle")
            self.add_widget(day)
            self._day_labels.append(day)
        self.bind(pos=self._upd, size=self._upd)
        self._upd()

    def set_series(self, days, today_index=-1):
        self._days = list(days)[:7]
        self._today_index = today_index
        self._upd()

    def _upd(self, *a):
        if self.width <= 0 or self.height <= 0:
            return
        slot_w = self.width / 7.0
        bottom = self.pos[1] + dp(30)
        top = self.pos[1] + self.height - dp(30)
        plot_h = max(top - bottom, dp(20))
        bar_w = min(slot_w * 0.62, dp(44))
        distances = [float(d.get("distance_m", 0) or 0) for d in self._days]
        max_d = max(distances) if distances else 0.0
        for i in range(7):
            day = self._days[i] if i < len(self._days) else {}
            dist = float(day.get("distance_m", 0) or 0)
            cx = self.pos[0] + slot_w * i + slot_w / 2.0
            self._tracks[i].pos = (cx - bar_w / 2, bottom)
            self._tracks[i].size = (bar_w, plot_h)
            frac = (dist / max_d) if max_d > 0 else 0.0
            bh = max(plot_h * frac, dp(5)) if dist > 0 else dp(5)
            self._bars[i].pos = (cx - bar_w / 2, bottom)
            self._bars[i].size = (bar_w, bh)
            self._bar_cols[i].rgba = rgba(ACCENT if i == self._today_index
                                          else PRIMARY)
            val_lbl = self._val_labels[i]
            if dist >= 1000:
                val_lbl.text = "%.1f km" % (dist / 1000.0)
            elif dist > 0:
                val_lbl.text = "%.0f m" % dist
            else:
                val_lbl.text = ""
            val_lbl.pos = (self.pos[0] + slot_w * i, bottom + bh + dp(2))
            val_lbl.size = (slot_w, dp(18))
            val_lbl.text_size = val_lbl.size
            day_lbl = self._day_labels[i]
            day_lbl.text = day.get("label", "")
            day_lbl.pos = (self.pos[0] + slot_w * i, self.pos[1] + dp(4))
            day_lbl.size = (slot_w, dp(20))
            day_lbl.text_size = day_lbl.size


class TimerRing(FloatLayout):
    """
    Anillo del temporizador (Fase 5): pista + arco de progreso en canvas
    y etiquetas centrales de tiempo y fase. Tamaño fijo en dp, escala
    con la densidad; el arco se dibuja según el ancho/alto reales.
    """

    def __init__(self, ring_color=None, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(230), dp(230)))
        super().__init__(**kw)
        self._frac = 0.0
        self._color_hex = ring_color or ACCENT
        # Sin kivy.graphics.Arc (no existe en Kivy 2.3.0): el anillo se
        # dibuja con Line calculando los puntos del círculo, igual que
        # la polilínea de la ruta GPS del tracker.
        with self.canvas:
            self._track_col = Color(*rgba(BORDER))
            self._track = Line(width=dp(10))
            self._prog_col = Color(*rgba(self._color_hex))
            self._prog = Line(width=dp(10))
        self._lbl_time = Label(text="00:00", font_size=sp(42), bold=True,
                               color=rgba(TEXT), halign="center",
                               valign="middle")
        self._lbl_phase = Label(text="LISTO", font_size=sp(13), bold=True,
                                color=rgba(MUTED), halign="center",
                                valign="middle")
        self.add_widget(self._lbl_time)
        self.add_widget(self._lbl_phase)
        self.bind(pos=self._upd, size=self._upd)
        self._upd()

    def set_value(self, frac, time_text, phase_text, color_hex=None):
        if color_hex:
            self._color_hex = color_hex
        self._frac = min(max(float(frac or 0), 0.0), 1.0)
        self._lbl_time.text = time_text
        self._lbl_phase.text = phase_text
        self._prog_col.rgba = rgba(self._color_hex)
        self._upd()

    def _circle_points(self, cx, cy, r, frac):
        steps = 72
        pts = []
        for i in range(steps + 1):
            ang = math.radians(90 - 360 * frac * i / steps)
            pts.append(cx + r * math.cos(ang))
            pts.append(cy + r * math.sin(ang))
        return pts

    def _upd(self, *a):
        cx = self.pos[0] + self.width / 2.0
        cy = self.pos[1] + self.height / 2.0
        r = max(min(self.width, self.height) / 2.0 - dp(6), dp(10))
        self._track.points = self._circle_points(cx, cy, r, 1.0)
        if self._frac > 0:
            self._prog.points = self._circle_points(cx, cy, r, self._frac)
        else:
            self._prog.points = []
        lw = self.width * 0.62
        self._lbl_time.pos = (cx - lw / 2, cy - dp(6))
        self._lbl_time.size = (lw, dp(52))
        self._lbl_time.text_size = self._lbl_time.size
        self._lbl_phase.pos = (cx - lw / 2, cy - dp(36))
        self._lbl_phase.size = (lw, dp(24))
        self._lbl_phase.text_size = self._lbl_phase.size
