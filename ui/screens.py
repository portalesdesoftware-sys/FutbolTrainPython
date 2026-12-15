# -*- coding: utf-8 -*-
"""
Pantallas de FutbolTrain (Kivy): Inicio, Posiciones, Entrenamiento,
Detalle del ejercicio, Progreso y Perfil.
Toda la interfaz en español, con tildes.
"""
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from datetime import date

from core.progression import (ACHIEVEMENTS, level_for_xp, mission_progress,
                              rank_for_level, weekly_missions, weekly_stats)
from core.stats import (build_history, daily_series, goal_progress,
                        month_summary, records_summary, week_summary)
from core.trainings import (CATEGORY_COLORS, CATEGORY_LABELS, POSITIONS,
                            POSITION_BY_KEY, TRAININGS_BY_POSITION)
from ui.widgets import (ACCENT, BG, CARD, DANGER, DANGER_SOFT, MUTED,
                        PRIMARY, PRIMARY_SOFT, SUCCESS, TEXT, WARNING,
                        Avatar, BarChart, ChipLabel, CircleButton, FancyProgressBar,
                        RoundedButton, RoundedCard, app, bottom_nav, header,
                        make_tappable, mk_label, rgba, screen_root,
                        scroll_content, section_title)

POS_PREFIX = {"portero": "p-", "defensa": "d-",
              "centrocampista": "m-", "delantero": "dl-"}

_WEEKDAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes",
                "sábado", "domingo"]
_MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
              "julio", "agosto", "septiembre", "octubre", "noviembre",
              "diciembre"]


def _fmt_km_hist(mts):
    mts = float(mts or 0)
    if mts >= 1000:
        return "%.2f km" % (mts / 1000.0)
    return "%.0f m" % mts


def _fmt_tiempo_hist(segundos):
    total = int(round(float(segundos or 0)))
    h, resto = divmod(total, 3600)
    m, s = divmod(resto, 60)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


def _fmt_fecha_hist(fecha_iso):
    try:
        d = date.fromisoformat(str(fecha_iso))
    except Exception:
        return str(fecha_iso or "-")
    return "%s %d %s %d" % (_WEEKDAYS_ES[d.weekday()], d.day,
                            _MONTHS_ES[d.month - 1], d.year)


def position_card(pos, on_tap):
    """Tarjeta de posición reutilizable (Inicio y pantalla Posiciones)."""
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


# ---------------------------------------------------------------- Inicio
class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        scroll, content = scroll_content()

        # Hero principal
        hero = RoundedCard(bg=PRIMARY, radius=22, orientation="vertical",
                           padding=(dp(20), dp(18)), spacing=dp(8),
                           size_hint_y=None)
        chip = ChipLabel(text="ENTRENAMIENTO POR POSICIÓN", bg=ACCENT,
                         fg="#ffffff", font_size=sp(11), bold=True,
                         color=rgba("#ffffff"))
        hero.add_widget(chip)
        hero.add_widget(mk_label("FutbolTrain", size=30, bold=True, color="#ffffff"))
        hero.add_widget(mk_label(
            "Planes por posición con el método Train Effective: "
            "calentamiento, técnica, táctica, físico y enfriamiento.",
            size=14, color="#ffffff", alpha=0.82))
        stats_row = BoxLayout(orientation="horizontal", spacing=dp(12),
                              size_hint_y=None, height=dp(54))
        self.lbl_hero_total = mk_label("0", size=20, bold=True,
                                       color="#ffffff", halign="center")
        self.lbl_hero_streak = mk_label("0", size=20, bold=True,
                                        color="#ffffff", halign="center")
        self.lbl_hero_level = mk_label("1", size=20, bold=True,
                                       color="#ffffff", halign="center")
        for val, cap in ((self.lbl_hero_total, "completados"),
                         (self.lbl_hero_streak, "racha (días)"),
                         (self.lbl_hero_level, "nivel")):
            cell = BoxLayout(orientation="vertical", spacing=0)
            cell.add_widget(val)
            cell.add_widget(mk_label(cap.upper(), size=10, bold=True,
                                     color="#ffffff", alpha=0.7, halign="center"))
            stats_row.add_widget(cell)
        hero.add_widget(stats_row)
        self.hero_bar = FancyProgressBar(color_hex=ACCENT, height=dp(8))
        hero.add_widget(self.hero_bar)
        hero.bind(minimum_height=hero.setter("height"))
        content.add_widget(hero)

        gps_card = RoundedCard(orientation="vertical", spacing=dp(8),
                               padding=(dp(16), dp(14)), size_hint_y=None)
        gps_card.add_widget(mk_label("Tracker GPS", size=17, bold=True))
        gps_card.add_widget(mk_label(
            "Registra distancia, ritmo y ruta también con la pantalla "
            "apagada (servicio en segundo plano).", size=13, color=MUTED))
        btn_gps = RoundedButton(bg=SUCCESS, radius=14, text="Abrir tracker GPS",
                                font_size=sp(15), size_hint_y=None,
                                height=dp(50))
        btn_gps.bind(on_press=lambda *a: setattr(
            self.manager, "current", "tracker"))
        gps_card.add_widget(btn_gps)
        gps_card.bind(minimum_height=gps_card.setter("height"))
        content.add_widget(gps_card)

        timer_card = RoundedCard(orientation="vertical", spacing=dp(8),
                                 padding=(dp(16), dp(14)), size_hint_y=None)
        timer_card.add_widget(mk_label("Temporizador", size=17, bold=True))
        timer_card.add_widget(mk_label(
            "Series y descansos con sonido y vibración al cambiar de fase.",
            size=13, color=MUTED))
        btn_timer_home = RoundedButton(
            bg=PRIMARY, radius=14, text="Abrir temporizador",
            font_size=sp(15), size_hint_y=None, height=dp(50))
        btn_timer_home.bind(on_press=lambda *a: setattr(
            self.manager, "current", "timer"))
        timer_card.add_widget(btn_timer_home)
        timer_card.bind(minimum_height=timer_card.setter("height"))
        content.add_widget(timer_card)

        content.add_widget(section_title("Elige tu posición"))
        self.pos_list = BoxLayout(orientation="vertical", spacing=dp(12),
                                  size_hint_y=None)
        self.pos_list.bind(minimum_height=self.pos_list.setter("height"))
        content.add_widget(self.pos_list)

        method = RoundedCard(orientation="vertical",
                             padding=(dp(16), dp(14)), size_hint_y=None)
        method.add_widget(mk_label("EL MÉTODO", size=11, bold=True, color=PRIMARY))
        method.add_widget(mk_label(
            "Cada sesión sigue el ciclo: Calentamiento → Técnica → Táctica "
            "→ Físico → Enfriamiento.", size=13, color=MUTED))
        method.bind(minimum_height=method.setter("height"))
        content.add_widget(method)

        root.add_widget(scroll)
        root.add_widget(bottom_nav(self, "home"))
        self.add_widget(root)

    def on_enter(self, *a):
        store = app().store
        store.sync_progression()  # expira la racha y desbloquea logros
        self.lbl_hero_total.text = str(store.data.get("totalCompleted", 0))
        self.lbl_hero_streak.text = str(store.data.get("streak", 0))
        _lvl, _cur, _nxt = level_for_xp(store.data.get("xp", 0))
        self.lbl_hero_level.text = str(_lvl)
        self.hero_bar.set_value(_cur, _nxt)
        self.pos_list.clear_widgets()
        for pos in POSITIONS:
            self.pos_list.add_widget(position_card(
                pos, on_tap=lambda p=pos["key"]: self._open(p)))

    def _open(self, key):
        training = self.manager.get_screen("training")
        training.show(key)
        self.manager.current = "training"


# ---------------------------------------------------------------- Posiciones
class PositionsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Posiciones",
                               "Cada posición tiene su propio plan"))
        self.scroll, self.content = scroll_content()
        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "positions"))
        self.add_widget(root)

    def on_enter(self, *a):
        self.content.clear_widgets()
        self.content.add_widget(section_title("Selecciona tu posición"))
        for pos in POSITIONS:
            self.content.add_widget(position_card(
                pos, on_tap=lambda p=pos["key"]: self._open(p)))
        self.content.add_widget(mk_label(
            "Toca una tarjeta para ver sus bloques de entrenamiento.",
            size=13, color=MUTED, halign="center"))

    def _open(self, key):
        training = self.manager.get_screen("training")
        training.show(key)
        self.manager.current = "training"


# ---------------------------------------------------------------- Entrenamiento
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
        prog_wrap = BoxLayout(orientation="vertical",
                              padding=(dp(18), 0, dp(18), dp(6)),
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
            "¡Completaste todo el entrenamiento de %s!" % pos["name"]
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
            text=CATEGORY_LABELS.get(exercise["category"],
                                     exercise["category"]).upper(),
            bg=color + "1f", fg=color, font_size=sp(11), bold=True,
            color=rgba(color)))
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
        # Tap real (sin scroll) abre el detalle; el check queda excluido.
        make_tappable(card,
                      lambda ex=exercise: self._open_detail(ex),
                      exclude=check)
        return card

    def _open_detail(self, exercise):
        detail = self.manager.get_screen("detail")
        detail.show(exercise, self.position_key)
        self.manager.current = "detail"


# ---------------------------------------------------------------- Detalle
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
        desc_card.add_widget(mk_label("DESCRIPCIÓN", size=11, bold=True, color=MUTED))
        desc_card.add_widget(self.lbl_desc)
        desc_card.bind(minimum_height=desc_card.setter("height"))

        self.val_series = mk_label("-", size=17, bold=True, halign="center")
        self.val_reps = mk_label("-", size=17, bold=True, halign="center")
        self.val_rest = mk_label("-", size=17, bold=True, halign="center")
        tiles = BoxLayout(orientation="horizontal", spacing=dp(10),
                          size_hint_y=None, height=dp(92))
        for val, cap in ((self.val_series, "SERIES"),
                         (self.val_reps, "REPETICIONES"),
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
        self.lbl_award = mk_label("", size=13, bold=True, color=SUCCESS,
                                  halign="center")
        self.content.add_widget(self.lbl_award)
        btn_timer = RoundedButton(
            bg=PRIMARY_SOFT, radius=14, text_color=PRIMARY,
            text="Temporizador de series", font_size=sp(15),
            size_hint_y=None, height=dp(50))
        btn_timer.bind(on_press=lambda *a: self._open_timer())
        self.content.add_widget(btn_timer)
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
        self.lbl_category.text = CATEGORY_LABELS.get(
            ex["category"], ex["category"]).upper()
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

    def _open_timer(self):
        timer_screen = self.manager.get_screen("timer")
        timer_screen.return_to = "detail"
        timer_screen.configure(exercise=self.exercise)
        self.manager.current = "timer"

    def _toggle(self, *a):
        if self.exercise:
            store = app().store
            store.toggle(self.exercise["id"], self.position_key)
            self._fill()
            award = getattr(store, "last_award", {}) or {}
            total_xp = int(award.get("exercise_xp", 0) or 0) \
                + int(award.get("bonus_xp", 0) or 0)
            if total_xp > 0:
                msg = "+%d XP" % total_xp
                if award.get("bonus_xp"):
                    msg += " (incluye bonus por variedad)"
                logros = award.get("achievements") or []
                if logros:
                    msg += " · ¡Logro: %s!" % logros[0]
                self.lbl_award.text = msg
            elif self.exercise and not store.is_completed(self.exercise["id"]):
                self.lbl_award.text = "Ejercicio marcado como pendiente."


# ---------------------------------------------------------------- Progreso
class ProgressScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Tu progreso",
                               "Estadísticas de tus entrenamientos"))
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
        for val, cap in ((self.lbl_streak, "RACHA (DÍAS)"),
                         (self.lbl_last, "ÚLTIMO ENTRENAMIENTO")):
            tile = RoundedCard(orientation="vertical", padding=(dp(10), dp(12)))
            tile.add_widget(mk_label(cap, size=10, bold=True, color=MUTED, halign="center"))
            tile.add_widget(val)
            grid.add_widget(tile)
        self.content.add_widget(grid)

        # --- Fase 4: resumen, meta semanal, gráfica, récords e historial ---
        self.content.add_widget(section_title("Resumen"))
        summary_row = BoxLayout(orientation="horizontal", spacing=dp(10),
                                size_hint_y=None, height=dp(96))
        self.lbl_week_val = mk_label("-", size=21, bold=True, halign="center")
        self.lbl_week_sub = mk_label("", size=11, color=MUTED, halign="center")
        self.lbl_month_val = mk_label("-", size=21, bold=True, halign="center")
        self.lbl_month_sub = mk_label("", size=11, color=MUTED, halign="center")
        for val, sub, cap in (
                (self.lbl_week_val, self.lbl_week_sub, "ESTA SEMANA"),
                (self.lbl_month_val, self.lbl_month_sub, "ESTE MES")):
            tile = RoundedCard(orientation="vertical", spacing=dp(2),
                               padding=(dp(10), dp(10)), size_hint_y=None)
            tile.add_widget(mk_label(cap, size=10, bold=True, color=MUTED,
                                     halign="center"))
            tile.add_widget(val)
            tile.add_widget(sub)
            summary_row.add_widget(tile)
        self.content.add_widget(summary_row)

        meta_card = RoundedCard(orientation="vertical", spacing=dp(6),
                                padding=(dp(16), dp(12)), size_hint_y=None)
        meta_top = BoxLayout(orientation="horizontal", size_hint_y=None,
                             height=dp(24))
        meta_top.add_widget(mk_label("Meta semanal", size=15, bold=True))
        self.lbl_meta_pct = mk_label("", size=14, bold=True, color=ACCENT,
                                     halign="right")
        meta_top.add_widget(self.lbl_meta_pct)
        meta_card.add_widget(meta_top)
        self.meta_bar = FancyProgressBar(color_hex=ACCENT, height=dp(9))
        meta_card.add_widget(self.meta_bar)
        self.lbl_meta_text = mk_label("", size=13, color=MUTED)
        meta_card.add_widget(self.lbl_meta_text)
        meta_card.bind(minimum_height=meta_card.setter("height"))
        self.content.add_widget(meta_card)

        self.content.add_widget(section_title("Últimos 7 días"))
        chart_card = RoundedCard(orientation="vertical",
                                 padding=(dp(12), dp(10)),
                                 size_hint_y=None, height=dp(216))
        self.chart = BarChart(size_hint=(1, 1))
        chart_card.add_widget(self.chart)
        self.content.add_widget(chart_card)

        self.content.add_widget(section_title("Récords"))
        self.records_list = BoxLayout(orientation="vertical", spacing=dp(10),
                                      size_hint_y=None)
        self.records_list.bind(minimum_height=self.records_list.setter("height"))
        self.content.add_widget(self.records_list)

        self.content.add_widget(section_title("Historial"))
        self.history_list = BoxLayout(orientation="vertical", spacing=dp(10),
                                      size_hint_y=None)
        self.history_list.bind(minimum_height=self.history_list.setter("height"))
        self.content.add_widget(self.history_list)

        self.content.add_widget(section_title("Progreso por posición"))
        self.pos_progress = BoxLayout(orientation="vertical", spacing=dp(12),
                                      size_hint_y=None)
        self.pos_progress.bind(minimum_height=self.pos_progress.setter("height"))
        self.content.add_widget(self.pos_progress)

        # --- Sistema de progresión: nivel, misiones y logros reales ---
        self.content.add_widget(section_title("Tu progresión"))
        prog_card = RoundedCard(orientation="vertical", spacing=dp(8),
                                padding=(dp(16), dp(14)), size_hint_y=None)
        prog_row = BoxLayout(orientation="horizontal", spacing=dp(12),
                             size_hint_y=None, height=dp(64))
        self.level_badge = Avatar(size=(dp(64), dp(64)))
        prog_row.add_widget(self.level_badge)
        prog_texts = BoxLayout(orientation="vertical", spacing=dp(2),
                               size_hint_y=None)
        self.lbl_rank = mk_label("Principiante", size=18, bold=True)
        self.lbl_level_sub = mk_label("Nivel 1", size=13, color=MUTED)
        prog_texts.add_widget(self.lbl_rank)
        prog_texts.add_widget(self.lbl_level_sub)
        prog_texts.bind(minimum_height=prog_texts.setter("height"))
        prog_row.add_widget(prog_texts)
        prog_card.add_widget(prog_row)
        self.prog_bar = FancyProgressBar(color_hex=ACCENT, height=dp(9))
        prog_card.add_widget(self.prog_bar)
        self.lbl_xp_text = mk_label("", size=13, color=MUTED)
        prog_card.add_widget(self.lbl_xp_text)
        prog_card.bind(minimum_height=prog_card.setter("height"))
        self.content.add_widget(prog_card)

        self.content.add_widget(section_title("Misiones de esta semana"))
        self.mission_list = BoxLayout(orientation="vertical", spacing=dp(12),
                                      size_hint_y=None)
        self.mission_list.bind(minimum_height=self.mission_list.setter("height"))
        self.content.add_widget(self.mission_list)

        self.content.add_widget(section_title("Logros"))
        self.achievement_list = BoxLayout(orientation="vertical", spacing=dp(10),
                                          size_hint_y=None)
        self.achievement_list.bind(
            minimum_height=self.achievement_list.setter("height"))
        self.content.add_widget(self.achievement_list)

        reset = RoundedButton(bg=DANGER_SOFT, radius=16, text_color=DANGER,
                              text="Restablecer progreso", font_size=sp(15),
                              size_hint_y=None, height=dp(52))
        reset.bind(on_press=lambda *a: self._confirm_reset())
        self.content.add_widget(reset)

        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "progress"))
        self.add_widget(root)

    def _confirm_reset(self):
        """Pide confirmación antes de borrar el progreso (Fase 1)."""
        content = BoxLayout(orientation="vertical", spacing=dp(14),
                            padding=(dp(18), dp(16)))
        content.add_widget(mk_label(
            "Se borrarán los ejercicios completados, la racha y las "
            "estadísticas por posición. El nombre del perfil se conserva. "
            "Esta acción no se puede deshacer.",
            size=14, color=MUTED))

        buttons = BoxLayout(orientation="horizontal", spacing=dp(10),
                            size_hint_y=None, height=dp(52))
        btn_cancel = RoundedButton(bg="#eef2f7", radius=14, text_color=MUTED,
                                   text="Cancelar", font_size=sp(15),
                                   size_hint=(1, None), height=dp(52))
        btn_ok = RoundedButton(bg=DANGER, radius=14,
                               text="Sí, restablecer", font_size=sp(15),
                               size_hint=(1, None), height=dp(52))
        buttons.add_widget(btn_cancel)
        buttons.add_widget(btn_ok)
        content.add_widget(buttons)

        popup = Popup(title="Restablecer progreso", content=content,
                      size_hint=(None, None),
                      size=(min(Window.width - dp(48), dp(400)), dp(252)),
                      auto_dismiss=False)

        def _do_reset(*a):
            app().store.reset()
            popup.dismiss()
            self.on_enter()

        btn_cancel.bind(on_press=lambda *a: popup.dismiss())
        btn_ok.bind(on_press=_do_reset)
        popup.open()

    def _claim_mission(self, instance_id):
        ok, _xp, _titulos = app().store.claim_mission(instance_id)
        if ok:
            self.on_enter()

    def _refresh_history(self):
        """Resumen semana/mes, meta, gráfica de 7 días, récords e historial."""
        store = app().store
        hoy = date.today()
        history = build_history(store.data)

        semana = week_summary(history, hoy)
        mes = month_summary(history, hoy)
        self.lbl_week_val.text = _fmt_km_hist(semana["current"]["distance_m"])
        self.lbl_week_sub.text = "%d sesiones · antes %s" % (
            semana["current"]["sessions"],
            _fmt_km_hist(semana["previous"]["distance_m"]))
        self.lbl_month_val.text = _fmt_km_hist(mes["current"]["distance_m"])
        self.lbl_month_sub.text = "%d sesiones · antes %s" % (
            mes["current"]["sessions"],
            _fmt_km_hist(mes["previous"]["distance_m"]))

        meta = goal_progress(store.data, history, hoy)
        self.meta_bar.set_value(meta["current_m"], meta["goal_m"])
        self.lbl_meta_pct.text = "%d%%" % int(round(min(meta["fraction"], 1.0) * 100))
        self.lbl_meta_text.text = "%s de %s esta semana%s" % (
            _fmt_km_hist(meta["current_m"]), _fmt_km_hist(meta["goal_m"]),
            " · ¡Meta cumplida!" if meta["complete"] else "")

        series = daily_series(history, hoy, 7)
        today_idx = -1
        for i, d in enumerate(series):
            try:
                d["label"] = "LMXJVSD"[date.fromisoformat(d["date"]).weekday()]
            except Exception:
                d["label"] = ""
            if d["date"] == hoy.isoformat():
                today_idx = i
        self.chart.set_series(series, today_idx)

        records = records_summary(history)
        self.records_list.clear_widgets()
        if not history:
            self.records_list.add_widget(mk_label(
                "Todavía no hay sesiones registradas. Salí a entrenar "
                "con el tracker GPS.", size=13, color=MUTED, halign="center"))
        else:
            filas = [
                ("Mejor distancia (una sesión)",
                 _fmt_km_hist(records["best_distance"]["value"]),
                 _fmt_fecha_hist(records["best_distance"]["date"])),
                ("Mejor día",
                 _fmt_km_hist(records["best_day"]["value_m"]),
                 _fmt_fecha_hist(records["best_day"]["date"])),
                ("Sesión más larga",
                 _fmt_tiempo_hist(records["longest"]["value"]),
                 _fmt_fecha_hist(records["longest"]["date"])),
                ("Velocidad máxima",
                 "%.1f km/h" % (records["max_speed"]["value"] * 3.6),
                 _fmt_fecha_hist(records["max_speed"]["date"])),
            ]
            for titulo, valor, sub in filas:
                card = RoundedCard(orientation="horizontal", spacing=dp(12),
                                   padding=(dp(12), dp(10)), size_hint_y=None)
                tile = RoundedCard(bg=PRIMARY_SOFT, radius=22, shadow=False,
                                   orientation="vertical",
                                   padding=(dp(2), dp(9)),
                                   size_hint=(None, None), size=(dp(44), dp(44)))
                tile.add_widget(mk_label("★", size=18, bold=True, color=PRIMARY,
                                         halign="center"))
                card.add_widget(tile)
                texts = BoxLayout(orientation="vertical", spacing=dp(2),
                                  size_hint_y=None)
                texts.add_widget(mk_label(titulo, size=12, bold=True, color=MUTED))
                texts.add_widget(mk_label(valor, size=17, bold=True, color=TEXT))
                texts.add_widget(mk_label(sub, size=12, color=MUTED))
                texts.bind(minimum_height=texts.setter("height"))
                card.add_widget(texts)
                card.bind(minimum_height=card.setter("height"))
                self.records_list.add_widget(card)

        self.history_list.clear_widgets()
        if not history:
            self.history_list.add_widget(mk_label(
                "Tus sesiones aparecerán acá cuando registres con GPS.",
                size=13, color=MUTED, halign="center"))
        else:
            for s in reversed(history[-20:]):
                card = RoundedCard(orientation="vertical", spacing=dp(4),
                                   padding=(dp(14), dp(12)), size_hint_y=None)
                top = BoxLayout(orientation="horizontal", size_hint_y=None,
                                height=dp(24))
                top.add_widget(mk_label(_fmt_fecha_hist(s["date"]),
                                        size=15, bold=True))
                top.add_widget(mk_label(_fmt_km_hist(s["distance_m"]),
                                        size=16, bold=True, color=PRIMARY,
                                        halign="right"))
                card.add_widget(top)
                origen = "simulado" if s.get("source") == "simulado_pc" else "GPS"
                card.add_widget(mk_label(
                    "%s · máx %.1f km/h · %d puntos de ruta · %s" % (
                        _fmt_tiempo_hist(s["elapsed_s"]),
                        s["max_speed_mps"] * 3.6, len(s.get("route") or []),
                        origen),
                    size=12, color=MUTED))
                card.bind(minimum_height=card.setter("height"))
                self.history_list.add_widget(card)

    def _refresh_progression(self):
        store = app().store
        xp = int(store.data.get("xp", 0) or 0)
        lvl, cur, nxt = level_for_xp(xp)
        self.level_badge.set_letter(str(lvl))
        self.lbl_rank.text = rank_for_level(lvl)
        self.lbl_level_sub.text = "Nivel %d" % lvl
        self.prog_bar.set_value(cur, nxt)
        self.lbl_xp_text.text = "%d XP en total · Te faltan %d XP para el nivel %d" % (
            xp, nxt - cur, lvl + 1)

        # Misiones semanales rotativas (cambian cada semana).
        hoy = date.today()
        stats = weekly_stats(store.data, hoy)
        claims = store.data.get("mission_claims", {}) or {}
        self.mission_list.clear_widgets()
        for mission in weekly_missions(hoy):
            current, target, complete = mission_progress(mission, stats)
            card = RoundedCard(orientation="vertical", spacing=dp(6),
                               padding=(dp(14), dp(12)), size_hint_y=None)
            card.add_widget(mk_label(mission["title"], size=15, bold=True))
            card.add_widget(mk_label(mission["desc"], size=13, color=MUTED))
            bar = FancyProgressBar(
                color_hex=SUCCESS if complete else PRIMARY, height=dp(8))
            bar.set_value(current, target)
            card.add_widget(bar)
            bottom = BoxLayout(orientation="horizontal", spacing=dp(10),
                               size_hint_y=None, height=dp(40))
            if mission["metric"] == "gps_distance_this_week":
                prog_txt = "%.2f / %.0f km" % (current / 1000.0, target / 1000.0)
            else:
                prog_txt = "%d / %d" % (int(current), int(target))
            bottom.add_widget(mk_label(prog_txt, size=13, bold=True,
                                       color=PRIMARY))
            if mission["instance_id"] in claims:
                bottom.add_widget(ChipLabel(
                    text="Reclamado ✓", bg=SUCCESS + "1f", fg=SUCCESS,
                    font_size=sp(12), bold=True, color=rgba(SUCCESS)))
            elif complete:
                btn_claim = RoundedButton(
                    bg=SUCCESS, radius=12, text="Reclamar +%d XP" % mission["reward_xp"],
                    font_size=sp(13), size_hint=(None, None),
                    size=(dp(150), dp(38)))
                btn_claim.bind(on_press=lambda *a, mid=mission["instance_id"]:
                               self._claim_mission(mid))
                bottom.add_widget(btn_claim)
            else:
                bottom.add_widget(ChipLabel(
                    text="En curso", bg="#eef2f7", fg=MUTED,
                    font_size=sp(12), bold=True, color=rgba(MUTED)))
            card.add_widget(bottom)
            card.bind(minimum_height=card.setter("height"))
            self.mission_list.add_widget(card)

        # Logros reales (desbloqueados por condiciones sobre tus datos).
        ach = store.data.get("achievements", {}) or {}
        self.achievement_list.clear_widgets()
        for aid, title, desc, symbol, _cond in ACHIEVEMENTS:
            unlocked_date = ach.get(aid)
            card = RoundedCard(orientation="horizontal", spacing=dp(12),
                               padding=(dp(12), dp(10)), size_hint_y=None)
            tile = RoundedCard(bg=PRIMARY if unlocked_date else "#e5e7eb",
                               radius=22, shadow=False,
                               orientation="vertical", padding=(dp(2), dp(9)),
                               size_hint=(None, None), size=(dp(44), dp(44)))
            tile.add_widget(mk_label(
                symbol, size=18, bold=True,
                color="#ffffff" if unlocked_date else MUTED, halign="center"))
            card.add_widget(tile)
            texts = BoxLayout(orientation="vertical", spacing=dp(2),
                              size_hint_y=None)
            texts.add_widget(mk_label(
                title, size=15, bold=True,
                color=TEXT if unlocked_date else MUTED))
            texts.add_widget(mk_label(desc, size=12, color=MUTED))
            estado = ("Desbloqueado el %s" % unlocked_date
                      if unlocked_date else "Bloqueado")
            texts.add_widget(mk_label(
                estado, size=12, bold=True,
                color=SUCCESS if unlocked_date else MUTED))
            texts.bind(minimum_height=texts.setter("height"))
            card.add_widget(texts)
            card.bind(minimum_height=card.setter("height"))
            self.achievement_list.add_widget(card)

    def on_enter(self, *a):
        store = app().store
        store.sync_progression()  # expira la racha y desbloquea logros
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
        self._refresh_progression()
        self._refresh_history()


# ---------------------------------------------------------------- Perfil
class ProfileScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(header("Perfil", "Tu información y configuración"))
        self.scroll, self.content = scroll_content()

        top = BoxLayout(orientation="vertical", spacing=dp(10),
                        padding=(0, dp(8), 0, 0), size_hint_y=None)
        top.bind(minimum_height=top.setter("height"))
        self.avatar = Avatar()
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
                                    background_color=rgba(CARD),
                                    cursor_color=rgba(PRIMARY),
                                    multiline=False,
                                    size_hint_y=None, height=dp(54),
                                    padding=(dp(12), dp(14)))
        card.add_widget(self.input_name)
        card.add_widget(mk_label("PESO (KG)", size=11, bold=True, color=MUTED))
        self.input_weight = TextInput(
            text="70", font_size=sp(16), foreground_color=rgba(TEXT),
            background_color=rgba(CARD),
            cursor_color=rgba(PRIMARY), multiline=False, input_type="number",
            size_hint_y=None, height=dp(54), padding=(dp(12), dp(14)))
        card.add_widget(self.input_weight)
        card.add_widget(mk_label("META SEMANAL (KM)", size=11, bold=True, color=MUTED))
        self.input_goal = TextInput(
            text="10", font_size=sp(16), foreground_color=rgba(TEXT),
            background_color=rgba(CARD),
            cursor_color=rgba(PRIMARY), multiline=False, input_type="number",
            size_hint_y=None, height=dp(54), padding=(dp(12), dp(14)))
        card.add_widget(self.input_goal)
        card.add_widget(mk_label(
            "Se usa para estimar las calorías del tracker GPS.",
            size=12, color=MUTED))
        theme_row = BoxLayout(orientation="horizontal", spacing=dp(10),
                              size_hint_y=None, height=dp(56))
        theme_texts = BoxLayout(orientation="vertical", spacing=dp(2),
                                size_hint_y=None)
        theme_texts.add_widget(mk_label("Modo oscuro", size=15, bold=True))
        theme_texts.add_widget(mk_label("Se aplica al instante", size=12,
                                        color=MUTED))
        theme_texts.bind(minimum_height=theme_texts.setter("height"))
        theme_row.add_widget(theme_texts)
        self.switch_dark = Switch(size_hint=(None, None), size=(dp(64), dp(36)))
        try:
            _dark_on = bool(app().store.data.get("dark_mode"))
        except Exception:
            _dark_on = False
        self.switch_dark.active = _dark_on
        self.switch_dark.bind(on_active=self._on_theme_switch)
        theme_row.add_widget(self.switch_dark)
        card.add_widget(theme_row)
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
                ("★", ACCENT, "Racha activa", "Mantén la constancia día a día."),
                ("●", PRIMARY, "Primera posición",
                 "Completa todos los ejercicios de una posición.")):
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
        self.lbl_ach_summary = mk_label("", size=13, color=MUTED,
                                       halign="center")
        self.content.add_widget(self.lbl_ach_summary)

        root.add_widget(self.scroll)
        root.add_widget(bottom_nav(self, "profile"))
        self.add_widget(root)

    def _on_theme_switch(self, instance, value):
        store = app().store
        store.set_dark_mode(bool(value))
        rebuild = getattr(app(), "apply_theme_rebuild", None)
        if rebuild is not None:
            rebuild(bool(value))

    def _save(self, *a):
        store = app().store
        peso_ok = store.set_weight(self.input_weight.text)
        meta_ok = store.set_weekly_goal_km(self.input_goal.text)
        if not peso_ok:
            self.lbl_saved.color = rgba(DANGER)
            self.lbl_saved.text = "Revisa el peso: debe estar entre 20 y 300 kg."
            return
        if not meta_ok:
            self.lbl_saved.color = rgba(DANGER)
            self.lbl_saved.text = "Revisa la meta semanal: entre 1 y 200 km."
            return
        name = self.input_name.text.strip() or "Jugador"
        store.set_name(name)
        self.avatar.set_letter(name)
        self.lbl_saved.color = rgba(SUCCESS)
        self.lbl_saved.text = "Perfil guardado. ¡Hola %s, sigue entrenando!" % name

    def on_enter(self, *a):
        name = app().store.data.get("player_name", "Jugador")
        self.input_name.text = name
        self.avatar.set_letter(name)
        try:
            w = float(app().store.data.get("weight_kg", 70.0) or 70.0)
        except (TypeError, ValueError):
            w = 70.0
        self.input_weight.text = ("%g" % w)
        try:
            g = float(app().store.data.get("weekly_goal_m", 10000.0) or 10000.0) / 1000.0
        except (TypeError, ValueError):
            g = 10.0
        self.input_goal.text = ("%g" % g)
        ach = app().store.data.get("achievements", {}) or {}
        if ach:
            ultima_key = max(ach, key=lambda k: ach[k])
            ultimo_titulo = next(
                (t for aid, t, _d, _s, _c in ACHIEVEMENTS if aid == ultima_key),
                ultima_key)
            self.lbl_ach_summary.text = (
                "Logros desbloqueados: %d de %d · Último: %s (%s)" % (
                    len(ach), len(ACHIEVEMENTS), ultimo_titulo,
                    ach[ultima_key]))
        else:
            self.lbl_ach_summary.text = (
                "Logros desbloqueados: 0 de %d · ¡A entrenar!" % len(ACHIEVEMENTS))
