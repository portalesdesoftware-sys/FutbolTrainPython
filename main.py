# -*- coding: utf-8 -*-
"""
FutbolTrain - App de entrenamientos de futbol (Python + Kivy)
Diseño responsive: dp/sp en medidas y fuentes, layouts flexibles con
ScrollView, tarjetas RoundedCard, botones circulares/pill, barras de
progreso propias y navegacion inferior estilo app movil.

Ejecutar en PC (preview):  pip install kivy==2.3.0 && python main.py
Compilar APK Android:      buildozer android debug
"""
import os

from kivy.app import App
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from trainings import (BLOCK_ICONS, CATEGORY_COLORS, POSITIONS,
                       POSITION_BY_KEY, TRAININGS_BY_POSITION)
from storage import ProgressStore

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
ON_PRIMARY_MUTED = "#c3cff2"

POS_PREFIX = {"portero": "p-", "defensa": "d-",
              "centrocampista": "m-", "delantero": "dl-"}


def rgba(hexcolor, alpha=1.0):
    h = hexcolor.lstrip("#")
    a = alpha
    if len(h) == 8:  # RRGGBBAA
        a = alpha * (int(h[6:8], 16) / 255.0)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0, a)


def paint(widget, hexcolor):
    """Pinta el fondo solido detras del widget (sigue pos/size)."""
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
    """Boton con fondo redondeado dibujado en canvas (sin textura)."""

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
    """Boton circular (para el check de ejercicios)."""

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
    """Etiqueta pill de una linea (categoria / estado)."""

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
    """Circulo con la inicial del jugador."""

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
    """Label con wrap automatico: se ajusta al ancho disponible (responsive)."""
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
    def _handler(inst, touch):
        if exclude is not None and exclude.collide_point(touch.x, touch.y):
            return False
        if inst.collide_point(touch.x, touch.y):
            callback()
            return True
        return False

    widget.bind(on_touch_down=_handler)
    return widget


def header(title, subtitle="", on_back=None):
    """Header estandar: boton volver redondeado + titulo/subtitulo."""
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
    """Barra inferior de navegacion (Inicio/Posiciones/Progreso/Perfil)."""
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


def position_card(screen, pos, on_tap):
    """Tarjeta de posicion reutilizable (Inicio y pantalla Posiciones)."""
    store = app().store
    prefix = POS_PREFIX[pos["key"]]
    total = sum(len(b["exercises"]) for b in TRAININGS_BY_POSITION[pos["key"]])
    done = sum(1 for k in store.data.get("completed", {}) if k.startswith(prefix))

    tile = RoundedCard(bg=pos["color"], radius=14, shadow=False,
                       orientation="vertical", padding=(dp(2), dp(13)),
                       size_hint=(None, None), size=(dp(56), dp(56)))
    tile.add_widget(mk_label(pos["short"], size=15, bold=True,
                             color="#ffffff", halign="center"))

    texts = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
    texts.add_widget(mk_label(pos["name"], size=17, bold=True))
    texts.add_widget(mk_label(pos["description"], size=13, color=MUTED))
    texts.add_widget(mk_label("%d/%d ejercicios completados" % (done, total),
                              size=12, bold=True, color=pos["color"]))
    bar = FancyProgressBar(color_hex=pos["color"], height=dp(7))
    bar.set_value(done, total)
    texts.add_widget(bar)

    chevron = mk_label("›", size=30, color=MUTED, halign="center")
    chevron.size_hint = (None, None)
    chevron.width = dp(26)

    card = RoundedCard(orientation="horizontal", spacing=dp(12),
                       padding=(dp(14), dp(12)), size_hint_y=None)
    card.add_widget(tile)
    texts.bind(minimum_height=texts.setter("height"))
    card.add_widget(texts)
    card.add_widget(chevron)
    card.bind(minimum_height=card.setter("height"))
    make_tappable(card, on_tap)
    return card


# ---------------------------------------------------------------- pantallas
class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        scroll, content = scroll_content()
        self.content = content

        # Hero principal
        hero = RoundedCard(bg=PRIMARY, radius=22, orientation="vertical",
                           padding=(dp(20), dp(18)), spacing=dp(8),
                           size_hint_y=None)
        chip = ChipLabel(text="ENTRENAMIENTO POR POSICION", bg=ACCENT,
                         fg="#ffffff", font_size=sp(11), bold=True,
                         color=rgba("#ffffff"))
        hero.add_widget(chip)
        hero.add_widget(mk_label("FutbolTrain", size=30, bold=True, color="#ffffff"))
        hero.add_widget(mk_label(
            "Planes por posicion con el metodo Train Effective: "
            "calentamiento, tecnica, tactica, fisico y enfriamiento.",
            size=14, color="#ffffff", alpha=0.82))
        stats_row = BoxLayout(orientation="horizontal", spacing=dp(12),
                              size_hint_y=None, height=dp(54))
        self.lbl_hero_total = mk_label("0", size=20, bold=True,
                                       color="#ffffff", halign="center")
        self.lbl_hero_streak = mk_label("0", size=20, bold=True,
                                        color="#ffffff", halign="center")
        for val, cap in ((self.lbl_hero_total, "completados"),
                         (self.lbl_hero_streak, "racha (dias)")):
            cell = BoxLayout(orientation="vertical", spacing=0)
            cell.add_widget(val)
            cell.add_widget(mk_label(cap.upper(), size=10, bold=True,
                                     color="#ffffff", alpha=0.7, halign="center"))
            stats_row.add_widget(cell)
        hero.add_widget(stats_row)
        hero.bind(minimum_height=hero.setter("height"))
        content.add_widget(hero)

        content.add_widget(section_title("Elige tu posicion"))
        self.pos_list = BoxLayout(orientation="vertical", spacing=dp(12),
                                  size_hint_y=None)
        self.pos_list.bind(minimum_height=self.pos_list.setter("height"))
        content.add_widget(self.pos_list)

        method = RoundedCard(orientation="vertical",
                             padding=(dp(16), dp(14)), size_hint_y=None)
        method.add_widget(mk_label("EL METODO", size=11, bold=True, color=PRIMARY))
        method.add_widget(mk_label(
            "Cada sesion sigue el ciclo: Calentamiento → Tecnica → Tactica "
            "→ Fisico → Enfriamiento.", size=13, color=MUTED))
        method.bind(minimum_height=method.setter("height"))
        content.add_widget(method)

        root.add_widget(scroll)
        root.add_widget(bottom_nav(self, "home"))
        self.add_widget(root)

    def on_enter(self, *a):
        store = app().store
        self.lbl_hero_total.text = str(store.data.get("totalCompleted", 0))
        self.lbl_hero_streak.text = str(store.data.get("streak", 0))
        self.pos_list.clear_widgets()
        for pos in POSITIONS:
            self.pos_list.add_widget(position_card(
                self, pos,
                on_tap=lambda p=pos["key"]: self._open(p)))

    def _open(self, key):
        training = self.manager.get_screen("training")
        training.show(key)
        self.manager.current = "training"


class PositionsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Posiciones",
                               "Cada posicion tiene su propio plan"))
        self.scroll, self.content = scroll_content()
        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "positions"))
        self.add_widget(root)

    def on_enter(self, *a):
        self.content.clear_widgets()
        self.content.add_widget(section_title("Selecciona tu posicion"))
        for pos in POSITIONS:
            self.content.add_widget(position_card(
                self, pos,
                on_tap=lambda p=pos["key"]: self._open(p)))
        self.content.add_widget(mk_label(
            "Toca una tarjeta para ver sus bloques de entrenamiento.",
            size=13, color=MUTED, halign="center"))

    def _open(self, key):
        training = self.manager.get_screen("training")
        training.show(key)
        self.manager.current = "training"


class TrainingScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.position_key = "portero"

        self.root = screen_root()
        self.header_box = BoxLayout(orientation="vertical",
                                    size_hint_y=None, height=dp(76))
        self.root.add_widget(self.header_box)

        # Tarjeta de progreso fija bajo el header
        prog_card = RoundedCard(orientation="vertical", spacing=dp(6),
                                padding=(dp(16), dp(12)),
                                size_hint_y=None, height=dp(74))
        top_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22))
        self.lbl_prog_title = mk_label("Progreso del entrenamiento",
                                       size=13, bold=True, color=MUTED)
        self.lbl_prog_count = mk_label("", size=13, bold=True,
                                       color=PRIMARY, halign="right")
        top_row.add_widget(self.lbl_prog_title)
        top_row.add_widget(self.lbl_prog_count)
        prog_card.add_widget(top_row)
        self.bar = FancyProgressBar(color_hex=PRIMARY)
        prog_card.add_widget(self.bar)
        prog_wrap = BoxLayout(orientation="vertical", padding=(dp(18), 0, dp(18), dp(6)),
                              size_hint_y=None, height=dp(82))
        prog_wrap.add_widget(prog_card)
        self.root.add_widget(prog_wrap)

        self.scroll, self.content = scroll_content()
        self.root.add_widget(self.scroll)

        self.lbl_done = mk_label("", size=15, bold=True, color=SUCCESS,
                                 halign="center")
        self.root.add_widget(self.lbl_done)
        self.add_widget(self.root)

    def show(self, position_key):
        self.position_key = position_key
        self._rebuild()

    def on_enter(self, *a):
        self._rebuild()

    def _rebuild(self):
        if not self.manager:
            return
        store = app().store
        pos = POSITION_BY_KEY.get(self.position_key, POSITIONS[0])
        blocks = TRAININGS_BY_POSITION.get(self.position_key, [])

        self.header_box.clear_widgets()
        self.header_box.add_widget(header(
            pos["name"], pos["description"],
            on_back=lambda: setattr(self.manager, "current", "positions")))

        total = sum(len(b["exercises"]) for b in blocks)
        done = sum(1 for b in blocks for e in b["exercises"]
                   if store.is_completed(e["id"]))
        self.bar.set_value(done, total)
        self.lbl_prog_count.text = "%d/%d" % (done, total)
        self.lbl_done.text = (
            "Completaste todo el entrenamiento de %s!" % pos["name"]
            if total and done == total else "")

        self.content.clear_widgets()
        for block in blocks:
            self.content.add_widget(self._block_header(block))
            for exercise in block["exercises"]:
                self.content.add_widget(self._exercise_row(exercise))

    def _block_header(self, block):
        color = CATEGORY_COLORS.get(block["exercises"][0]["category"], PRIMARY) \
            if block["exercises"] else PRIMARY
        row = BoxLayout(orientation="horizontal", spacing=dp(10),
                        size_hint_y=None, height=dp(30))
        strip = RoundedCard(bg=color, radius=4, shadow=False,
                            size_hint=(None, None), size=(dp(10), dp(22)))
        row.add_widget(strip)
        row.add_widget(mk_label(block["block"].upper(),
                               size=14, bold=True, color=TEXT))
        row.add_widget(mk_label("%d ejercicios" % len(block["exercises"]),
                               size=12, color=MUTED, halign="right"))
        return row

    def _exercise_row(self, exercise):
        store = app().store
        done = store.is_completed(exercise["id"])
        color = CATEGORY_COLORS.get(exercise["category"], PRIMARY)

        check = CircleButton(bg=SUCCESS if done else PRIMARY_SOFT,
                             text_color="#ffffff" if done else PRIMARY,
                             text="✓" if done else "○", font_size=sp(18),
                             size_hint=(None, None), size=(dp(42), dp(42)))

        def toggle(*a, ex=exercise):
            store.toggle(ex["id"], self.position_key)
            self._rebuild()

        check.bind(on_press=toggle)

        texts = BoxLayout(orientation="vertical", spacing=dp(3), size_hint_y=None)
        chip_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(26))
        chip_row.add_widget(ChipLabel(
            text=exercise["category"].upper(), bg=color + "1f",
            fg=color, font_size=sp(11), bold=True, color=rgba(color)))
        texts.add_widget(chip_row)
        texts.add_widget(mk_label(exercise["name"], size=16, bold=True))
        texts.add_widget(mk_label(exercise["description"], size=13, color=MUTED))
        texts.add_widget(mk_label(
            "%s series × %s  ·  Descanso %s" % (exercise["series"],
                                                exercise["reps"],
                                                exercise["rest"]),
            size=12, bold=True, color=PRIMARY))
        texts.bind(minimum_height=texts.setter("height"))

        row = BoxLayout(orientation="horizontal", spacing=dp(12),
                        size_hint_y=None)
        row.add_widget(check)
        row.add_widget(texts)
        row.bind(minimum_height=row.setter("height"))

        card = RoundedCard(orientation="vertical",
                           padding=(dp(14), dp(12)), size_hint_y=None)
        card.add_widget(row)
        card.bind(minimum_height=card.setter("height"))
        make_tappable(card,
                      lambda ex=exercise: self._open_detail(ex),
                      exclude=check)
        return card

    def _open_detail(self, exercise):
        detail = self.manager.get_screen("detail")
        detail.show(exercise, self.position_key)
        self.manager.current = "detail"


class DetailScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.exercise = None
        self.position_key = "portero"

        root = screen_root()
        root.add_widget(header("Detalle del ejercicio", "",
                               on_back=lambda: setattr(self.manager, "current", "training")))
        self.scroll, self.content = scroll_content()

        self.lbl_category = ChipLabel(text="", bg=PRIMARY_SOFT, fg=PRIMARY,
                                      font_size=sp(12), bold=True,
                                      color=rgba(PRIMARY))
        self.lbl_name = mk_label("", size=24, bold=True)
        self.lbl_desc = mk_label("", size=15, color=MUTED)

        desc_card = RoundedCard(orientation="vertical",
                                padding=(dp(16), dp(14)), size_hint_y=None)
        desc_card.add_widget(mk_label("DESCRIPCION", size=11, bold=True, color=MUTED))
        desc_card.add_widget(self.lbl_desc)
        desc_card.bind(minimum_height=desc_card.setter("height"))

        self.val_series = mk_label("-", size=17, bold=True, halign="center")
        self.val_reps = mk_label("-", size=17, bold=True, halign="center")
        self.val_rest = mk_label("-", size=17, bold=True, halign="center")
        tiles = BoxLayout(orientation="horizontal", spacing=dp(10),
                          size_hint_y=None, height=dp(92))
        for val, cap in ((self.val_series, "SERIES"), (self.val_reps, "REPETICIONES"),
                         (self.val_rest, "DESCANSO")):
            tile = RoundedCard(orientation="vertical", padding=(dp(8), dp(10)),
                               size_hint_y=None)
            tile.add_widget(mk_label(cap, size=10, bold=True, color=MUTED, halign="center"))
            tile.add_widget(val)
            tiles.add_widget(tile)

        self.btn_toggle = RoundedButton(bg=PRIMARY, radius=16,
                                        text="Marcar como completado",
                                        font_size=sp(16),
                                        size_hint_y=None, height=dp(56))
        self.btn_toggle.bind(on_press=lambda *a: self._toggle())

        self.content.add_widget(self.lbl_category)
        self.content.add_widget(self.lbl_name)
        self.content.add_widget(desc_card)
        self.content.add_widget(tiles)
        self.content.add_widget(self.btn_toggle)
        root.add_widget(self.scroll)
        self.add_widget(root)

    def show(self, exercise, position_key):
        self.exercise = exercise
        self.position_key = position_key
        self._fill()

    def on_enter(self, *a):
        self._fill()

    def _fill(self):
        if not self.exercise:
            return
        store = app().store
        ex = self.exercise
        color = CATEGORY_COLORS.get(ex["category"], PRIMARY)
        self.lbl_category.text = ex["category"].upper()
        self.lbl_category.color = rgba(color)
        self.lbl_category._col.rgba = rgba(color + "1f")
        self.lbl_category._on_tex(self.lbl_category, self.lbl_category.texture_size)
        self.lbl_name.text = ex["name"]
        self.lbl_desc.text = ex["description"]
        self.val_series.text = str(ex["series"])
        self.val_reps.text = str(ex["reps"])
        self.val_rest.text = str(ex["rest"])
        done = store.is_completed(ex["id"])
        self.btn_toggle.text = ("Marcar como pendiente" if done
                                else "Marcar como completado")
        self.btn_toggle.set_bg(WARNING if done else PRIMARY)

    def _toggle(self, *a):
        if self.exercise:
            app().store.toggle(self.exercise["id"], self.position_key)
            self._fill()


class ProgressScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Tu progreso",
                               "Estadisticas de tus entrenamientos"))
        self.scroll, self.content = scroll_content()

        hero = RoundedCard(bg=PRIMARY, radius=22, orientation="vertical",
                           padding=(dp(20), dp(16)), spacing=dp(2),
                           size_hint_y=None)
        self.lbl_total = mk_label("0", size=40, bold=True,
                                  color="#ffffff", halign="center")
        hero.add_widget(self.lbl_total)
        hero.add_widget(mk_label("EJERCICIOS COMPLETADOS", size=11, bold=True,
                                 color="#ffffff", alpha=0.75, halign="center"))
        hero.bind(minimum_height=hero.setter("height"))
        self.content.add_widget(hero)

        grid = BoxLayout(orientation="horizontal", spacing=dp(10),
                         size_hint_y=None, height=dp(92))
        self.lbl_streak = mk_label("-", size=22, bold=True, halign="center")
        self.lbl_last = mk_label("-", size=16, bold=True, halign="center")
        for val, cap in ((self.lbl_streak, "RACHA (DIAS)"),
                         (self.lbl_last, "ULTIMO ENTRENAMIENTO")):
            tile = RoundedCard(orientation="vertical", padding=(dp(10), dp(12)))
            tile.add_widget(mk_label(cap, size=10, bold=True, color=MUTED, halign="center"))
            tile.add_widget(val)
            grid.add_widget(tile)
        self.content.add_widget(grid)

        self.content.add_widget(section_title("Progreso por posicion"))
        self.pos_progress = BoxLayout(orientation="vertical", spacing=dp(12),
                                      size_hint_y=None)
        self.pos_progress.bind(minimum_height=self.pos_progress.setter("height"))
        self.content.add_widget(self.pos_progress)

        reset = RoundedButton(bg=DANGER_SOFT, radius=16, text_color=DANGER,
                              text="Resetear progreso", font_size=sp(15),
                              size_hint_y=None, height=dp(52))
        reset.bind(on_press=lambda *a: self._reset())
        self.content.add_widget(reset)

        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "progress"))
        self.add_widget(root)

    def _reset(self, *a):
        app().store.reset()
        self.on_enter()

    def on_enter(self, *a):
        store = app().store
        d = store.data
        self.lbl_total.text = str(d.get("totalCompleted", 0))
        self.lbl_streak.text = str(d.get("streak", 0))
        self.lbl_last.text = d.get("lastDate") or "-"

        self.pos_progress.clear_widgets()
        for pos in POSITIONS:
            prefix = POS_PREFIX[pos["key"]]
            total = sum(len(b["exercises"])
                        for b in TRAININGS_BY_POSITION[pos["key"]])
            done = sum(1 for k in d.get("completed", {}) if k.startswith(prefix))
            card = RoundedCard(orientation="vertical", spacing=dp(6),
                               padding=(dp(14), dp(12)), size_hint_y=None)
            top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22))
            top.add_widget(mk_label(pos["name"], size=15, bold=True))
            top.add_widget(mk_label("%d/%d" % (done, total), size=13, bold=True,
                                    color=pos["color"], halign="right"))
            card.add_widget(top)
            bar = FancyProgressBar(color_hex=pos["color"], height=dp(8))
            bar.set_value(done, total)
            card.add_widget(bar)
            card.bind(minimum_height=card.setter("height"))
            self.pos_progress.add_widget(card)


class ProfileScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Perfil", "Tu informacion y configuracion"))
        self.scroll, self.content = scroll_content()

        top = BoxLayout(orientation="vertical", spacing=dp(10),
                        padding=(0, dp(8), 0, 0), size_hint_y=None)
        top.bind(minimum_height=top.setter("height"))
        self.avatar = Avatar()
        # centrar el avatar en su fila
        avatar_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                               height=dp(92))
        avatar_row.add_widget(Widget())
        avatar_row.add_widget(self.avatar)
        avatar_row.add_widget(Widget())
        top.add_widget(avatar_row)
        top.add_widget(mk_label("Jugador", size=20, bold=True, halign="center"))
        self.content.add_widget(top)

        card = RoundedCard(orientation="vertical", spacing=dp(10),
                           padding=(dp(16), dp(14)), size_hint_y=None)
        card.add_widget(mk_label("NOMBRE", size=11, bold=True, color=MUTED))
        self.input_name = TextInput(text="Jugador", font_size=sp(16),
                                    foreground_color=rgba(TEXT),
                                    cursor_color=rgba(PRIMARY),
                                    multiline=False,
                                    size_hint_y=None, height=dp(54),
                                    padding=(dp(12), dp(14)))
        card.add_widget(self.input_name)
        card.bind(minimum_height=card.setter("height"))
        self.content.add_widget(card)

        self.lbl_saved = mk_label("", size=14, bold=True, color=SUCCESS,
                                  halign="center")
        save = RoundedButton(bg=PRIMARY, radius=16, text="Guardar nombre",
                             font_size=sp(16), size_hint_y=None, height=dp(54))
        save.bind(on_press=lambda *a: self._save())
        self.content.add_widget(save)
        self.content.add_widget(self.lbl_saved)

        self.content.add_widget(section_title("Logros"))
        ach_row = BoxLayout(orientation="horizontal", spacing=dp(10),
                            size_hint_y=None)
        for symbol, color, title, desc in (
                ("★", ACCENT, "Racha activa", "Mantén la constancia dia a dia."),
                ("●", PRIMARY, "Primera posicion",
                 "Completa todos los ejercicios de una posicion.")):
            ach = RoundedCard(orientation="vertical", spacing=dp(4),
                              padding=(dp(14), dp(12)), size_hint_y=None)
            ach.add_widget(mk_label(symbol, size=24, bold=True, color=color,
                                    halign="center"))
            ach.add_widget(mk_label(title, size=15, bold=True, halign="center"))
            ach.add_widget(mk_label(desc, size=12, color=MUTED, halign="center"))
            ach.bind(minimum_height=ach.setter("height"))
            ach_row.add_widget(ach)
        ach_row.bind(minimum_height=ach_row.setter("height"))
        self.content.add_widget(ach_row)

        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "profile"))
        self.add_widget(root)

    def _save(self, *a):
        name = self.input_name.text.strip() or "Jugador"
        app().store.set_name(name)
        self.avatar.set_letter(name)
        self.lbl_saved.text = "Perfil guardado. Hola %s, sigue entrenando!" % name

    def on_enter(self, *a):
        name = app().store.data.get("player_name", "Jugador")
        self.input_name.text = name
        self.avatar.set_letter(name)


# ---------------------------------------------------------------- app
class FutbolTrainApp(App):
    def build(self):
        self.title = "FutbolTrain"
        folder = getattr(self, "user_data_dir", None) or \
            os.path.dirname(os.path.abspath(__file__))
        self.store = ProgressStore(os.path.join(folder, "progress.json"))

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(PositionsScreen(name="positions"))
        sm.add_widget(TrainingScreen(name="training"))
        sm.add_widget(DetailScreen(name="detail"))
        sm.add_widget(ProgressScreen(name="progress"))
        sm.add_widget(ProfileScreen(name="profile"))
        return sm


if __name__ == "__main__":
    FutbolTrainApp().run()
