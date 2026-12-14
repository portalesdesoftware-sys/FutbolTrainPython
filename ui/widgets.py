# -*- coding: utf-8 -*-
"""
Widgets y helpers visuales de FutbolTrain (Kivy 2.3.0).
Responsive: medidas en dp/sp, layouts flexibles y textos que se
reajustan al ancho disponible.
"""
import time

from kivy.app import App
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

# ---------------------------------------------------------------- paleta
PRIMARY = "#1e3a8a"
PRIMARY_DARK = "#16295e"
PRIMARY_SOFT = "#e8eefb"
ACCENT = "#f59e0b"
SUCCESS = "#0e9f6e"
SUCCESS_SOFT = "#e3f6ee"
WARNING = "#d97706"
WARNING_SOFT = "#fef3e2"
DANGER = "#dc2626"
DANGER_SOFT = "#feecec"
CARD = "#ffffff"
BG = "#f5f7fa"
TEXT = "#17233b"
MUTED = "#64748b"
BORDER = "#e2e8f0"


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

    def __init__(self, bg=PRIMARY, radius=16, pressed_scale=0.84,
                 text_color="#ffffff", **kw):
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

    def __init__(self, bg=PRIMARY, text_color="#ffffff", **kw):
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

    def __init__(self, bg=CARD, radius=18, shadow=True, **kw):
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

    def __init__(self, color_hex=PRIMARY, track_hex="#e2e8f0", **kw):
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
        self.lbl.text = (text.strip()[:1].upper() or "J")


# ---------------------------------------------------------------- helpers
def mk_label(text, size=15, color=TEXT, bold=False, halign="left", alpha=1.0):
    """Label con wrap automático: se ajusta al ancho disponible (responsive)."""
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
