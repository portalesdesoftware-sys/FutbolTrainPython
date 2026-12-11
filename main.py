# -*- coding: utf-8 -*-
"""
FutbolTrain - App de entrenamientos de futbol (Python + Kivy)
Compatible con Android via Buildozer:  buildozer android debug

Ejecutar en PC (preview):
    pip install kivy==2.3.0
    python main.py
"""
import os

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from trainings import (BLOCK_ICONS, CATEGORY_COLORS, POSITIONS,
                       POSITION_BY_KEY, TRAININGS_BY_POSITION)
from storage import ProgressStore

# ---------------------------------------------------------------- colores
PRIMARY = "#1e3a8a"
PRIMARY_DARK = "#1e40af"
SUCCESS = "#10b981"
WARNING = "#f59e0b"
DANGER = "#ef4444"
GRAY = "#6b7280"
CARD = "#ffffff"
BG = "#f8fafc"
TEXT = "#1f2937"
MUTED = "#6b7280"
BORDER = "#d1d5db"


def rgba(hexcolor, alpha=1.0):
    h = hexcolor.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0, alpha)


# ---------------------------------------------------------------- helpers
def mk_label(text, font_size=15, color=TEXT, bold=False, halign="left"):
    """Label con wrap automatico y alto segun el texto."""
    lbl = Label(text=text, font_size=font_size, color=rgba(color),
                halign=halign, valign="middle", bold=bold,
                size_hint_y=None, height=font_size + 10)
    lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + 8))
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    return lbl


def mk_button(text, bg=PRIMARY, on_press=None, font_size=16, height=52,
              text_color="#ffffff"):
    btn = Button(text=text, font_size=font_size, bold=True,
                 color=rgba(text_color), background_normal="",
                 background_color=rgba(bg), size_hint_y=None, height=height)
    if on_press:
        btn.bind(on_press=on_press)
    return btn


def mk_card(height=92):
    card = BoxLayout(orientation="horizontal", spacing=10, padding=12,
                     size_hint_y=None, height=height)
    # fondo blanco via canvas lo maneja el Button interno; aqui solo layout
    return card


def header(title, subtitle="", on_back=None):
    box = BoxLayout(orientation="horizontal", size_hint_y=None, height=64,
                    spacing=8, padding=(12, 8))
    if on_back:
        back = Button(text="<", font_size=26, bold=True,
                      color=rgba(PRIMARY), background_normal="",
                      background_color=rgba("#e5e7eb"),
                      size_hint_x=None, width=48)
        back.bind(on_press=lambda *a: on_back())
        box.add_widget(back)
    texts = BoxLayout(orientation="vertical")
    texts.add_widget(mk_label(title, font_size=19, bold=True))
    if subtitle:
        texts.add_widget(mk_label(subtitle, font_size=13, color=MUTED))
    box.add_widget(texts)
    return box


def scroll_content():
    """Devuelve (ScrollView, BoxLayout interno vertical)."""
    inner = BoxLayout(orientation="vertical", spacing=12, padding=16,
                      size_hint_y=None)
    inner.bind(minimum_height=inner.setter("height"))
    scroll = ScrollView(size_hint=(1, 1))
    scroll.add_widget(inner)
    return scroll, inner


def app():
    return App.get_running_app()


# ---------------------------------------------------------------- pantallas
class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")
        root.add_widget(header("Bienvenido", "Entrenamientos para futbolistas"))

        scroll, content = scroll_content()

        content.add_widget(mk_label("FutbolTrain", font_size=22, bold=True, halign="center"))
        content.add_widget(mk_label(
            "Entrenamientos por posicion con el metodo Train Effective: "
            "calentamiento, tecnica, tactica, fisico y enfriamiento.",
            font_size=14, color=MUTED, halign="center"))

        content.add_widget(mk_label("Tu progreso", font_size=17, bold=True))

        row = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=84)
        self.lbl_total = mk_label("0", font_size=24, bold=True, halign="center")
        self.lbl_streak = mk_label("0", font_size=24, bold=True, halign="center")
        for value_lbl, caption in ((self.lbl_total, "Ejercicios\ncompletados"),
                                   (self.lbl_streak, "Racha (dias)")):
            cell = BoxLayout(orientation="vertical", spacing=2, padding=8)
            cell.add_widget(value_lbl)
            cell.add_widget(mk_label(caption, font_size=12, color=MUTED, halign="center"))
            row.add_widget(cell)
        content.add_widget(row)

        content.add_widget(mk_label("Elige tu posicion", font_size=17, bold=True))
        content.add_widget(mk_button(
            "Ver todas las posiciones",
            on_press=lambda *a: setattr(self.manager, "current", "positions")))

        quick = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=52)
        quick.add_widget(mk_button("Mi progreso", bg=GRAY,
                                   on_press=lambda *a: setattr(self.manager, "current", "progress")))
        quick.add_widget(mk_button("Perfil", bg=PRIMARY_DARK,
                                   on_press=lambda *a: setattr(self.manager, "current", "profile")))
        content.add_widget(quick)

        root.add_widget(scroll)
        self.add_widget(root)

    def on_enter(self, *a):
        store = app().store
        self.lbl_total.text = str(store.data.get("totalCompleted", 0))
        self.lbl_streak.text = str(store.data.get("streak", 0))


class PositionsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")
        root.add_widget(header("Selecciona tu posicion",
                               "Cada posicion tiene su propio plan",
                               on_back=lambda: setattr(self.manager, "current", "home")))
        self.scroll, self.content = scroll_content()
        root.add_widget(self.scroll)
        self.add_widget(root)

    def on_enter(self, *a):
        self.content.clear_widgets()
        for pos in POSITIONS:
            self.content.add_widget(self._card(pos))
        self.content.add_widget(mk_label(
            "Toca una posicion para ver sus bloques: Calentamiento -> "
            "Tecnica -> Tactica -> Fisico -> Enfriamiento.",
            font_size=13, color=MUTED, halign="center"))

    def _card(self, pos):
        store = app().store
        prefix = {"portero": "p-", "defensa": "d-",
                  "centrocampista": "m-", "delantero": "dl-"}[pos["key"]]
        done = sum(1 for k in store.data.get("completed", {}) if k.startswith(prefix))
        total = sum(len(b["exercises"]) for b in TRAININGS_BY_POSITION[pos["key"]])

        top = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height=34)
        top.add_widget(mk_label(pos["name"], font_size=18, bold=True))
        top.add_widget(mk_label("[%s]" % pos["short"], font_size=13, bold=True, color=pos["color"]))

        texts = BoxLayout(orientation="vertical", spacing=2)
        texts.add_widget(top)
        texts.add_widget(mk_label(pos["description"], font_size=13, color=MUTED))
        texts.add_widget(mk_label("Progreso: %d/%d ejercicios" % (done, total),
                                  font_size=13, bold=True, color=pos["color"]))

        btn = Button(text=">", font_size=28, bold=True, color=rgba(pos["color"]),
                     background_normal="", background_color=rgba("#eef2f7"),
                     size_hint_x=None, width=54)
        btn.bind(on_press=lambda *a, k=pos["key"]: self._open(k))

        card = BoxLayout(orientation="horizontal", spacing=10, padding=10,
                         size_hint_y=None, height=104)
        card.add_widget(texts)
        card.add_widget(btn)
        # toda la tarjeta tambien es tocable via el boton ">" y el titulo
        return card

    def _open(self, key):
        training = self.manager.get_screen("training")
        training.show(key)
        self.manager.current = "training"


class TrainingScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.position_key = "portero"

        self.root = BoxLayout(orientation="vertical")
        self.header_box = BoxLayout(orientation="vertical", size_hint_y=None, height=64)
        self.root.add_widget(self.header_box)

        self.lbl_progress = mk_label("", font_size=13, color=MUTED, halign="center")
        self.bar = ProgressBar(max=100, value=0, size_hint_y=None, height=16)
        bar_box = BoxLayout(orientation="vertical", spacing=4, padding=(16, 4),
                            size_hint_y=None, height=52)
        bar_box.add_widget(self.bar)
        bar_box.add_widget(self.lbl_progress)
        self.root.add_widget(bar_box)

        self.scroll, self.content = scroll_content()
        self.root.add_widget(self.scroll)

        self.lbl_done = mk_label("", font_size=15, bold=True, color=SUCCESS, halign="center")
        self.root.add_widget(self.lbl_done)
        self.root.add_widget(mk_button(
            "Volver a posiciones", bg=GRAY,
            on_press=lambda *a: setattr(self.manager, "current", "positions")))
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

        title_box = header(pos["name"], pos["description"],
                           on_back=lambda: setattr(self.manager, "current", "positions"))
        self.header_box.clear_widgets()
        self.header_box.add_widget(title_box)

        total = sum(len(b["exercises"]) for b in blocks)
        done = sum(1 for b in blocks for e in b["exercises"] if store.is_completed(e["id"]))
        self.bar.max = max(total, 1)
        self.bar.value = done
        self.lbl_progress.text = "%d de %d ejercicios completados" % (done, total)
        self.lbl_done.text = ("Completaste todo el entrenamiento de %s!" % pos["name"]
                              if total and done == total else "")

        self.content.clear_widgets()
        for block in blocks:
            icon = BLOCK_ICONS.get(block["block"], "*")
            self.content.add_widget(mk_label(
                "%s  %s" % (icon, block["block"].upper()),
                font_size=16, bold=True, color=PRIMARY))
            for exercise in block["exercises"]:
                self.content.add_widget(self._exercise_row(exercise))

    def _exercise_row(self, exercise):
        store = app().store
        done = store.is_completed(exercise["id"])
        color = CATEGORY_COLORS.get(exercise["category"], PRIMARY)

        check = Button(text="✓" if done else "○", font_size=22, bold=True,
                       color=rgba("#ffffff" if done else PRIMARY),
                       background_normal="",
                       background_color=rgba(SUCCESS if done else "#e5e7eb"),
                       size_hint_x=None, width=52)

        def toggle(*a, ex=exercise):
            store.toggle(ex["id"], self.position_key)
            self._rebuild()

        check.bind(on_press=toggle)

        main_text = "%s\n%s\n%d series x %s  |  Descanso: %s  |  %s" % (
            exercise["name"], exercise["description"], exercise["series"],
            exercise["reps"], exercise["rest"], exercise["category"])
        main = Button(text=main_text, font_size=13, color=rgba(TEXT),
                      halign="left", valign="middle", background_normal="",
                      background_color=rgba("#ffffff"))
        main.bind(size=lambda inst, size: setattr(inst, "text_size", (size[0] - 12, size[1] - 8)))
        main.bind(on_press=lambda *a, ex=exercise: self._open_detail(ex))

        row = BoxLayout(orientation="horizontal", spacing=8, padding=6,
                        size_hint_y=None, height=98)
        row.add_widget(check)
        row.add_widget(main)
        return row

    def _open_detail(self, exercise):
        detail = self.manager.get_screen("detail")
        detail.show(exercise, self.position_key)
        self.manager.current = "detail"


class DetailScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.exercise = None
        self.position_key = "portero"

        root = BoxLayout(orientation="vertical")
        root.add_widget(header("Detalle del ejercicio", "",
                               on_back=lambda: setattr(self.manager, "current", "training")))
        self.scroll, self.content = scroll_content()

        self.lbl_category = mk_label("", font_size=14, bold=True)
        self.lbl_name = mk_label("", font_size=20, bold=True)
        self.lbl_desc = mk_label("", font_size=15)
        self.lbl_meta = mk_label("", font_size=15, bold=True, color=PRIMARY)
        self.btn_toggle = mk_button("Marcar como completado")

        for w in (self.lbl_category, self.lbl_name, self.lbl_desc,
                  self.lbl_meta, self.btn_toggle):
            self.content.add_widget(w)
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
        self.lbl_name.text = ex["name"]
        self.lbl_desc.text = "Descripcion:\n" + ex["description"]
        self.lbl_meta.text = ("Series: %s\nRepeticiones: %s\nDescanso: %s"
                              % (ex["series"], ex["reps"], ex["rest"]))
        done = store.is_completed(ex["id"])
        self.btn_toggle.text = ("Marcar como pendiente" if done
                                else "Marcar como completado")
        self.btn_toggle.background_color = rgba(WARNING if done else PRIMARY)
        self.btn_toggle.unbind(on_press=self._toggle)
        self.btn_toggle.bind(on_press=self._toggle)

    def _toggle(self, *a):
        app().store.toggle(self.exercise["id"], self.position_key)
        self._fill()


class ProgressScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")
        root.add_widget(header("Tu progreso", "Estadisticas de tus entrenamientos",
                               on_back=lambda: setattr(self.manager, "current", "home")))
        self.scroll, self.content = scroll_content()
        self.lbl_total = mk_label("-", font_size=20, bold=True)
        self.lbl_streak = mk_label("-", font_size=20, bold=True)
        self.lbl_top = mk_label("-", font_size=20, bold=True)
        self.lbl_last = mk_label("-", font_size=20, bold=True)
        for lbl, caption in ((self.lbl_total, "Ejercicios completados"),
                             (self.lbl_streak, "Racha actual (dias)"),
                             (self.lbl_top, "Posicion mas entrenada"),
                             (self.lbl_last, "Ultimo entrenamiento")):
            self.content.add_widget(lbl)
            self.content.add_widget(mk_label(caption, font_size=13, color=MUTED))
        self.content.add_widget(mk_button("Resetear progreso", bg=DANGER,
                                          on_press=lambda *a: self._reset()))
        root.add_widget(self.scroll)
        self.add_widget(root)

    def _reset(self, *a):
        app().store.reset()
        self.on_enter()

    def on_enter(self, *a):
        store = app().store
        d = store.data
        self.lbl_total.text = str(d.get("totalCompleted", 0))
        self.lbl_streak.text = str(d.get("streak", 0))
        by_pos = d.get("byPosition", {}) or {}
        if by_pos:
            top_key = max(by_pos, key=lambda k: by_pos[k])
            self.lbl_top.text = POSITION_BY_KEY.get(top_key, {}).get("name", top_key)
        else:
            self.lbl_top.text = "-"
        self.lbl_last.text = d.get("lastDate") or "-"


class ProfileScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")
        root.add_widget(header("Perfil", "Tu informacion y configuracion",
                               on_back=lambda: setattr(self.manager, "current", "home")))
        self.scroll, self.content = scroll_content()
        self.content.add_widget(mk_label("Jugador", font_size=22, bold=True, halign="center"))
        self.content.add_widget(mk_label("Nombre", font_size=15, bold=True))
        self.input_name = TextInput(text="Jugador", font_size=17, multiline=False,
                                    size_hint_y=None, height=52)
        self.content.add_widget(self.input_name)
        self.lbl_saved = mk_label("", font_size=14, color=SUCCESS, halign="center")
        self.content.add_widget(mk_button("Guardar nombre", on_press=self._save))
        self.content.add_widget(self.lbl_saved)
        self.content.add_widget(mk_label("Logros", font_size=17, bold=True))
        self.content.add_widget(mk_label("* Racha activa: manten la constancia dia a dia.", font_size=14))
        self.content.add_widget(mk_label("* Primera posicion: completa todos los ejercicios de una posicion.", font_size=14))
        root.add_widget(self.scroll)
        self.add_widget(root)

    def _save(self, *a):
        name = self.input_name.text.strip() or "Jugador"
        app().store.set_name(name)
        self.lbl_saved.text = "Perfil guardado. Hola %s, sigue entrenando!" % name

    def on_enter(self, *a):
        self.input_name.text = app().store.data.get("player_name", "Jugador")


# ---------------------------------------------------------------- app
class FutbolTrainApp(App):
    def build(self):
        self.title = "FutbolTrain"
        # En Android user_data_dir es persistente; en PC queda junto al proyecto
        folder = getattr(self, "user_data_dir", None) or os.path.dirname(os.path.abspath(__file__))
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
