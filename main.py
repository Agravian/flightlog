from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from datetime import datetime
from dateutil.relativedelta import relativedelta
import json, os

Window.softinput_mode = "below_target"
Window.clearcolor = (0.12, 0.14, 0.17, 1)

DATA_FILE = os.path.expanduser("~/flight_log.json")

MONTH_NAMES = {
    "01": "Январь", "02": "Февраль", "03": "Март", "04": "Апрель",
    "05": "Май", "06": "Июнь", "07": "Июль", "08": "Август",
    "09": "Сентябрь", "10": "Октябрь", "11": "Ноябрь", "12": "Декабрь"
}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"checks": [], "hours": {}, "class_req": {}}

def save_data(d):
    with open(DATA_FILE, "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def parse_date(s):
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except Exception:
            pass
    return None

def parse_time_minutes(s):
    if not s:
        return 0
    s = str(s).strip().replace(",", ":")
    parts = s.split(":")
    try:
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        return h * 60 + m
    except Exception:
        return 0

def minutes_to_str(m):
    return f"{m // 60}:{m % 60:02d}"

def to_int(v):
    try:
        return int(str(v).strip())
    except Exception:
        return 0

def make_time_widgets(default_h="0", default_m="00"):
    row = BoxLayout(orientation="horizontal", spacing=4, size_hint_y=None, height=38)
    h_sp = Spinner(text=str(default_h), values=[str(i) for i in range(24)], size_hint_x=0.45)
    m_sp = Spinner(text=f"{int(default_m):02d}", values=[f"{i:02d}" for i in range(60)], size_hint_x=0.45)
    row.add_widget(h_sp)
    row.add_widget(Label(text=":", size_hint_x=0.1))
    row.add_widget(m_sp)
    return row, h_sp, m_sp

class FlightLogApp(App):
    def build(self):
        self.data = load_data()
        self.data.setdefault("class_req", {})
        self.expanded_months = set()
        self.expanded_years = set()
        self.expanded_prep = set()
        self.splash_done = False

        self.splash = BoxLayout(orientation="vertical")
        with self.splash.canvas.before:
            Color(0.08, 0.10, 0.13, 1)
            self.rect = Rectangle(pos=(0, 0), size=Window.size)
            self.splash.bind(size=self._update_rect, pos=self._update_rect)

        title = Label(text="Летная книжка", font_size="32sp", bold=True, color=(0.9, 0.95, 1, 1))
        self.splash.add_widget(title)
        self.splash_title = title

        Clock.schedule_once(self._start_splash_anim, 0.6)
        return self.splash

    def _update_rect(self, *args):
        self.rect.pos = self.splash.pos
        self.rect.size = self.splash.size

    def _start_splash_anim(self, dt):
        anim = Animation(opacity=0, duration=1.2)
        anim.bind(on_complete=self._after_splash)
        anim.start(self.splash_title)

    def _after_splash(self, *args):
        if self.splash_done:
            return
        self.splash_done = True

        self.root_tabs = TabbedPanel(do_default_tab=False, background_color=(0.15, 0.18, 0.22, 1))
        self.tab1 = TabbedPanelItem(text="Проверки")
        self.tab2 = TabbedPanelItem(text="Налёт по месяцам")
        self.tab3 = TabbedPanelItem(text="Налёт по годам")
        self.tab4 = TabbedPanelItem(text="Летный класс")
        self.tab5 = TabbedPanelItem(text="Подготовка к классу")
        for t in (self.tab1, self.tab2, self.tab3, self.tab4, self.tab5):
            self.root_tabs.add_widget(t)

        self.refresh_all()
        Window.clear()
        Window.add_widget(self.root_tabs)

    # ---------- Вкладка 1: Проверки ----------
    def refresh_checks(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)
        btn_add = Button(text="+ Добавить проверку", size_hint_y=None, height=50)
        btn_add.bind(on_press=self.add_check_popup)
        layout.add_widget(btn_add)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=10, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        today = datetime.now().date()
        for i, chk in enumerate(self.data.get("checks", [])):
            start = parse_date(chk.get("start", ""))
            months = int(chk.get("months", 0))
            if start and months:
                due = (start + relativedelta(months=months)).date()
                due_str = due.strftime("%d.%m.%Y")
                days_left = (due - today).days
            else:
                due_str = chk.get("date", "—")
                days_left = -9999

            if days_left > 30:
                color = (0.2, 0.9, 0.3, 1)
            elif days_left >= 0:
                color = (0.95, 0.85, 0.2, 1)
            else:
                color = (0.95, 0.25, 0.25, 1)

            row = BoxLayout(size_hint_y=None, height=55)
            lbl = Label(text=f"{chk['name']}\nдо {due_str} (осталось {days_left} дн.)", color=color)
            del_btn = Button(text="✖", size_hint_x=None, width=50)
            del_btn.bind(on_press=lambda inst, idx=i: self.delete_check(idx))
            row.add_widget(lbl)
            row.add_widget(del_btn)
            grid.add_widget(row)

        scroll.add_widget(grid)
        layout.add_widget(scroll)
        self.tab1.clear_widgets()
        self.tab1.add_widget(layout)

    def add_check_popup(self, *args):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        name_input = TextInput(hint_text="Название проверки", multiline=False)
        start_input = TextInput(hint_text="Дата начала (ДД.ММ.ГГГГ)", multiline=False)
        months_input = TextInput(hint_text="Срок действия (месяцев)", multiline=False)
        ok_btn = Button(text="Сохранить", size_hint_y=None, height=50)
        box.add_widget(name_input)
        box.add_widget(start_input)
        box.add_widget(months_input)
        box.add_widget(ok_btn)
        popup = Popup(title="Новая проверка", content=box, size_hint=(0.9, 0.6))

        def on_ok(instance):
            name = name_input.text.strip()
            start = parse_date(start_input.text)
            try:
                months = int(months_input.text.strip())
            except Exception:
                months = 0
            if name and start and months > 0:
                self.data["checks"].append({"name": name, "start": start.strftime("%d.%m.%Y"), "months": months})
                save_data(self.data)
                popup.dismiss()
                self.refresh_checks()
        ok_btn.bind(on_press=on_ok)
        popup.open()

    def delete_check(self, idx):
        self.data["checks"].pop(idx)
        save_data(self.data)
        self.refresh_checks()

    # ---------- Вкладка 2: Налёт по месяцам ----------
    def refresh_months(self):
        year = str(datetime.now().year)
        hours_year = self.data["hours"].setdefault(year, {})

        layout = BoxLayout(orientation="vertical", padding=10, spacing=8)
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=8, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        for m in range(1, 13):
            mkey = f"{m:02d}"
            month_days = hours_year.get(mkey, {})
            m_total = sum(parse_time_minutes(r.get("time", "0:00")) for recs in month_days.values() for r in recs)
            label = f"{year} {MONTH_NAMES[mkey]} — {minutes_to_str(m_total)}"
            btn = Button(text=label, size_hint_y=None, height=44)
            btn.bind(on_press=lambda inst, mk=mkey: self._open_month(mk))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        layout.add_widget(scroll)
        self.tab2.clear_widgets()
        self.tab2.add_widget(layout)

    def _open_month(self, mkey):
        year = str(datetime.now().year)
        month_days = self.data["hours"].setdefault(year, {}).setdefault(mkey, {})

        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        header = BoxLayout(size_hint_y=None, height=42, spacing=6)
        title = Label(text=f"{year} {MONTH_NAMES[mkey]}", size_hint_x=0.7)
        back_btn = Button(text="Назад", size_hint_x=0.3)
        header.add_widget(title)
        header.add_widget(back_btn)
        box.add_widget(header)

        add_date_btn = Button(text="+ Добавить дату (например 1.01)", size_hint_y=None, height=42)
        box.add_widget(add_date_btn)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=6, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        for dkey in sorted(month_days.keys()):
            recs = month_days[dkey]
            total = sum(parse_time_minutes(r.get("time", "0:00")) for r in recs)
            btn = Button(text=f"{dkey}.{mkey} — {minutes_to_str(total)}", size_hint_y=None, height=40)
            btn.bind(on_press=lambda inst, dk=dkey, mk=mkey: self._open_day_records(mk, dk))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        box.add_widget(scroll)

        popup = Popup(title=f"Месяц {MONTH_NAMES[mkey]} {year}", content=box, size_hint=(0.95, 0.95))
        back_btn.bind(on_press=lambda inst: popup.dismiss())
        add_date_btn.bind(on_press=lambda inst: self._add_date_popup(mkey, popup))
        popup.open()

    def _add_date_popup(self, mkey, parent_popup):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        inp = TextInput(hint_text="Дата в месяце (например 1.01 или 01)", multiline=False)
        ok = Button(text="Сохранить", size_hint_y=None, height=45)
        box.add_widget(inp)
        box.add_widget(ok)
        popup = Popup(title="Новая дата", content=box, size_hint=(0.8, 0.4))

        def on_ok(*args):
            raw = inp.text.strip()
            if not raw:
                return
            parts = raw.replace(".", " ").split()
            day_num = parts[0].zfill(2)
            year = str(datetime.now().year)
            self.data["hours"].setdefault(year, {}).setdefault(mkey, {}).setdefault(day_num, [])
            save_data(self.data)
            popup.dismiss()
            parent_popup.dismiss()
            self.refresh_all()
            self._open_month(mkey)

        ok.bind(on_press=on_ok)
        popup.open()

    def _open_day_records(self, mkey, dkey):
        year = str(datetime.now().year)
        day_recs = self.data["hours"].setdefault(year, {}).setdefault(mkey, {}).setdefault(dkey, [])

        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        header = BoxLayout(size_hint_y=None, height=42, spacing=6)
        title = Label(text=f"{dkey}.{mkey}.{year}", size_hint_x=0.7)
        back_btn = Button(text="Назад", size_hint_x=0.3)
        header.add_widget(title)
        header.add_widget(back_btn)
        box.add_widget(header)

        scroll = ScrollView(size_hint=(1, 0.45))
        list_grid = GridLayout(cols=1, spacing=6, size_hint_y=None)
        list_grid.bind(minimum_height=list_grid.setter("height"))

        if not day_recs:
            list_grid.add_widget(Label(text="Записей нет", size_hint_y=None, height=30))
        else:
            for idx, rec in enumerate(day_recs):
                row = BoxLayout(size_hint_y=None, height=46, spacing=4)
                lbl = Label(text=self._record_summary(rec), size_hint_x=0.62)
                edit_b = Button(text="Редакт.", size_hint_x=0.20)
                del_b = Button(text="Удалить", size_hint_x=0.18)
                edit_b.bind(on_press=lambda inst, i=idx: self._edit_record(mkey, dkey, i))
                del_b.bind(on_press=lambda inst, i=idx: self.delete_day_record(mkey, dkey, i))
                row.add_widget(lbl)
                row.add_widget(edit_b)
                row.add_widget(del_b)
                list_grid.add_widget(row)

        scroll.add_widget(list_grid)
        box.add_widget(scroll)

        add_btn = Button(text="+ Добавить запись", size_hint_y=None, height=44)
        box.add_widget(add_btn)

        popup = Popup(title=f"Записи за {dkey}.{mkey}.{year}", content=box, size_hint=(0.95, 0.95))
        back_btn.bind(on_press=lambda inst: (popup.dismiss(), self._open_month(mkey)))
        add_btn.bind(on_press=lambda inst: (popup.dismiss(), self._add_record_form(mkey, dkey)))
        popup.open()

    def _add_record_form(self, mkey, dkey):
        year = str(datetime.now().year)
        day_recs = self.data["hours"].setdefault(year, {}).setdefault(mkey, {}).setdefault(dkey, [])

        box = BoxLayout(orientation="vertical", padding=10, spacing=6)
        box.add_widget(Label(text=f"Новая запись {dkey}.{mkey}.{year}", size_hint_y=None, height=30))

        dn_spinner = Spinner(text="Д", values=("Д", "Н"), size_hint_y=None, height=38)
        type_spinner = Spinner(text="ПМУ", values=("ПМУ", "СМУ", "МП"), size_hint_y=None, height=38)

        time_row, h_sp, m_sp = make_time_widgets()
        flights_input = TextInput(hint_text="Количество полётов", multiline=False, size_hint_y=None, height=38)

        clouds_row, c_h, c_m = make_time_widgets()
        clouds_appr_input = TextInput(hint_text="Облака заходы", multiline=False, size_hint_y=None, height=38)
        mp_appr_input = TextInput(hint_text="МП заходы", multiline=False, size_hint_y=None, height=38)
        bp_input = TextInput(hint_text="БП кол-во", multiline=False, size_hint_y=None, height=38)

        clouds_label = Label(text="Облака (Ч:ММ):", size_hint_y=None, height=28)
        clouds_appr_label = Label(text="Заходы облака:", size_hint_y=None, height=28)
        mp_label = Label(text="Заходы МП:", size_hint_y=None, height=28)
        bp_label = Label(text="БП:", size_hint_y=None, height=28)

        save_btn = Button(text="Сохранить запись", size_hint_y=None, height=46)
        cancel_btn = Button(text="Отмена", size_hint_y=None, height=40)

        for w in (dn_spinner, type_spinner, time_row, flights_input,
                  clouds_label, clouds_row, clouds_appr_label, clouds_appr_input,
                  mp_label, mp_appr_input, bp_label, bp_input, save_btn, cancel_btn):
            box.add_widget(w)

        def update_visibility(*args):
            typ = type_spinner.text
            clouds_label.opacity = 0
            clouds_row.opacity = 0
            clouds_appr_label.opacity = 0
            clouds_appr_input.opacity = 0
            mp_label.opacity = 0
            mp_appr_input.opacity = 0
            flights_input.opacity = 1
            bp_label.opacity = 1
            bp_input.opacity = 1

            if typ == "ПМУ":
                pass
            elif typ == "СМУ":
                clouds_label.opacity = 1
                clouds_row.opacity = 1
                clouds_appr_label.opacity = 1
                clouds_appr_input.opacity = 1
            elif typ == "МП":
                flights_input.opacity = 0
                mp_label.opacity = 1
                mp_appr_input.opacity = 1

        type_spinner.bind(text=update_visibility)
        update_visibility()

        popup = Popup(title="Добавить налёт", content=box, size_hint=(0.95, 0.95))

        def on_save(*args):
            typ = type_spinner.text
            rec = {
                "dn": dn_spinner.text,
                "type": typ,
                "time": f"{h_sp.text}:{m_sp.text}",
                "flights": flights_input.text.strip() if typ in ("ПМУ", "СМУ") else "",
                "clouds_time": f"{c_h.text}:{c_m.text}" if typ == "СМУ" else "",
                "clouds_appr": clouds_appr_input.text.strip() if typ == "СМУ" else "",
                "mp_time": f"{h_sp.text}:{m_sp.text}" if typ == "МП" else "",
                "mp_appr": mp_appr_input.text.strip() if typ == "МП" else "",
                "bp_count": bp_input.text.strip(),
                "meteo": ""
            }
            day_recs.append(rec)
            save_data(self.data)
            popup.dismiss()
            self.refresh_all()
            self._open_day_records(mkey, dkey)

        save_btn.bind(on_press=on_save)
        cancel_btn.bind(on_press=lambda inst: (popup.dismiss(), self._open_day_records(mkey, dkey)))
        popup.open()

    def _edit_record(self, mkey, dkey, idx):
        year = str(datetime.now().year)
        day_recs = self.data["hours"].get(year, {}).get(mkey, {}).get(dkey, [])
        if idx >= len(day_recs):
            return
        rec = day_recs[idx]

        box = BoxLayout(orientation="vertical", padding=10, spacing=6)
        box.add_widget(Label(text=f"Редактирование {dkey}.{mkey}.{year}", size_hint_y=None, height=30))

        dn_spinner = Spinner(text=rec.get("dn", "Д"), values=("Д", "Н"), size_hint_y=None, height=38)
        type_spinner = Spinner(text=rec.get("type", "ПМУ"), values=("ПМУ", "СМУ", "МП"), size_hint_y=None, height=38)

        t_parts = (rec.get("time", "0:00") or "0:00").split(":")
        t_h, t_m = (t_parts[0], t_parts[1]) if len(t_parts) > 1 else ("0", "00")
        time_row, h_sp, m_sp = make_time_widgets(t_h, t_m)
        flights_input = TextInput(text=str(rec.get("flights", "")), hint_text="Количество полётов",
                                  multiline=False, size_hint_y=None, height=38)

        c_parts = (rec.get("clouds_time", "0:00") or "0:00").split(":")
        c_h, c_m = (c_parts[0], c_parts[1]) if len(c_parts) > 1 else ("0", "00")
        clouds_row, c_h_sp, c_m_sp = make_time_widgets(c_h, c_m)
        clouds_appr_input = TextInput(text=str(rec.get("clouds_appr", "")), hint_text="Облака заходы",
                                      multiline=False, size_hint_y=None, height=38)
        mp_appr_input = TextInput(text=str(rec.get("mp_appr", "")), hint_text="МП заходы",
                                  multiline=False, size_hint_y=None, height=38)
        bp_input = TextInput(text=str(rec.get("bp_count", "")), hint_text="БП",
                             multiline=False, size_hint_y=None, height=38)

        save_btn = Button(text="Сохранить изменения", size_hint_y=None, height=46)
        cancel_btn = Button(text="Отмена", size_hint_y=None, height=40)

        for w in (dn_spinner, type_spinner, time_row, flights_input,
                  clouds_row, clouds_appr_input, mp_appr_input, bp_input, save_btn, cancel_btn):
            box.add_widget(w)

        popup = Popup(title="Редактировать запись", content=box, size_hint=(0.95, 0.95))

        def on_save(*args):
            typ = type_spinner.text
            rec.update({
                "dn": dn_spinner.text,
                "type": typ,
                "time": f"{h_sp.text}:{m_sp.text}",
                "flights": flights_input.text.strip() if typ in ("ПМУ", "СМУ") else "",
                "clouds_time": f"{c_h_sp.text}:{c_m_sp.text}" if typ == "СМУ" else "",
                "clouds_appr": clouds_appr_input.text.strip() if typ == "СМУ" else "",
                "mp_time": f"{h_sp.text}:{m_sp.text}" if typ == "МП" else "",
                "mp_appr": mp_appr_input.text.strip() if typ == "МП" else "",
                "bp_count": bp_input.text.strip()
            })
            save_data(self.data)
            popup.dismiss()
            self.refresh_all()
            self._open_day_records(mkey, dkey)

        save_btn.bind(on_press=on_save)
        cancel_btn.bind(on_press=lambda inst: (popup.dismiss(), self._open_day_records(mkey, dkey)))
        popup.open()

    def delete_day_record(self, mkey, dkey, idx):
        year = str(datetime.now().year)
        day_recs = self.data["hours"].get(year, {}).get(mkey, {}).get(dkey, [])
        if 0 <= idx < len(day_recs):
            day_recs.pop(idx)
            save_data(self.data)
            self.refresh_all()
            self._open_day_records(mkey, dkey)

    def _record_summary(self, rec):
        typ = rec.get("type", "")
        dn = rec.get("dn", "")
        t = rec.get("time", "")
        fl = rec.get("flights", "")
        if typ == "ПМУ":
            return f"[{dn}] ПМУ {t} | полётов: {fl} | БП: {rec.get('bp_count','')}"
        if typ == "СМУ":
            return f"[{dn}] СМУ {t} | полётов: {fl} | обл:{rec.get('clouds_time','')} ({rec.get('clouds_appr','')}) | БП: {rec.get('bp_count','')}"
        if typ == "МП":
            return f"[{dn}] МП {t} | заходов: {rec.get('mp_appr','')} | БП: {rec.get('bp_count','')}"
        return f"[{dn}] {typ} {t}"

    # ---------- Вкладка 3: Налёт по годам ----------
    def _year_stats(self, year):
        total = cmu = cloud = mp = bp = night = night_pmu = night_cmu = 0
        months = self.data["hours"].get(year, {})
        for mkey, days in months.items():
            for dkey, recs in days.items():
                for r in recs:
                    t = parse_time_minutes(r.get("time", "0:00"))
                    total += t
                    if r.get("type") == "СМУ":
                        cmu += t
                    cloud += parse_time_minutes(r.get("clouds_time", "0:00"))
                    mp += to_int(r.get("mp_appr", 0))
                    bp += to_int(r.get("bp_count", 0))
                    if r.get("dn") == "Н":
                        night += t
                        if r.get("type") == "ПМУ":
                            night_pmu += t
                        if r.get("type") == "СМУ":
                            night_cmu += t
        return {"total": total, "cmu": cmu, "cloud": cloud, "mp": mp, "bp": bp,
                "night": night, "night_pmu": night_pmu, "night_cmu": night_cmu}

    def _all_stats(self):
        agg = {"total": 0, "cmu": 0, "cloud": 0, "mp": 0, "bp": 0,
               "night": 0, "night_pmu": 0, "night_cmu": 0}
        for y in self.data["hours"].keys():
            s = self._year_stats(y)
            for k in agg:
                agg[k] += s[k]
        return agg

    def refresh_years(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)
        btn_add = Button(text="+ Добавить налёт вручную", size_hint_y=None, height=50)
        btn_add.bind(on_press=self.add_year_popup)
        layout.add_widget(btn_add)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=8, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        total_all_min = 0
        for year in sorted(self.data["hours"].keys(), reverse=True):
            s = self._year_stats(year)
            total_all_min += s["total"]
            is_expanded = year in self.expanded_years
            yr_btn = Button(text=f"{year} — {minutes_to_str(s['total'])} {'▼' if is_expanded else '▶'}",
                            size_hint_y=None, height=45)
            yr_btn.bind(on_press=lambda inst, y=year: self.toggle_year(y))
            grid.add_widget(yr_btn)

            if is_expanded:
                months = self.data["hours"].get(year, {})
                for mkey in sorted(months.keys()):
                    days = months[mkey]
                    m_total = sum(parse_time_minutes(r.get("time", "0:00")) for recs in days.values() for r in recs)
                    m_cmu = sum(parse_time_minutes(r.get("time", "0:00")) for recs in days.values() for r in recs if r.get("type") == "СМУ")
                    m_cloud = sum(parse_time_minutes(r.get("clouds_time", "0:00")) for recs in days.values() for r in recs)
                    m_mp = sum(to_int(r.get("mp_appr", 0)) for recs in days.values() for r in recs)
                    m_bp = sum(to_int(r.get("bp_count", 0)) for recs in days.values() for r in recs)
                    grid.add_widget(Label(
                        text=f"   {MONTH_NAMES[mkey]}: {minutes_to_str(m_total)} | СМУ: {minutes_to_str(m_cmu)} | Обл: {minutes_to_str(m_cloud)} | Зах: {m_mp} | БП: {m_bp}",
                        size_hint_y=None, height=35))

        grid.add_widget(Label(text=f"ИТОГО за всё время: {minutes_to_str(total_all_min)}", size_hint_y=None, height=50))
        scroll.add_widget(grid)
        layout.add_widget(scroll)
        self.tab3.clear_widgets()
        self.tab3.add_widget(layout)

    def toggle_year(self, year):
        if year in self.expanded_years:
            self.expanded_years.remove(year)
        else:
            self.expanded_years.add(year)
        self.refresh_years()

    def add_year_popup(self, *args):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        year_input = TextInput(hint_text="Год (например 2025)", multiline=False)
        hours_input = TextInput(hint_text="Время (Ч:ММ)", multiline=False)
        ok_btn = Button(text="Сохранить", size_hint_y=None, height=50)
        box.add_widget(year_input)
        box.add_widget(hours_input)
        box.add_widget(ok_btn)
        popup = Popup(title="Добавить налёт", content=box, size_hint=(0.9, 0.5))

        def on_ok(instance):
            year = year_input.text.strip()
            time_str = hours_input.text.strip()
            if year and time_str:
                self.data["hours"].setdefault(year, {}).setdefault("00", {}).setdefault("00", []).append({
                    "dn": "Д", "type": "ПМУ", "time": time_str,
                    "flights": "", "clouds_time": "", "clouds_appr": "",
                    "mp_time": "", "mp_appr": "", "bp_count": "", "meteo": ""
                })
                save_data(self.data)
                popup.dismiss()
                self.refresh_all()
        ok_btn.bind(on_press=on_ok)
        popup.open()

    # ---------- Вкладка 4: Летный класс ----------
    def refresh_class(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=15, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        # Считаем раздельно ДСМУ (день СМУ) и НСМУ (ночь СМУ)
        d_smu_time = d_smu_cloud = n_smu_time = n_smu_cloud = 0
        total_time = night_time = night_pmu = bp_total = 0
        mp_day = mp_night = bp_day_pmu = bp_day_smu = bp_night_pmu = bp_night_smu = 0

        for year, months in self.data["hours"].items():
            for mkey, days in months.items():
                for dkey, recs in days.items():
                    for r in recs:
                        t = parse_time_minutes(r.get("time", "0:00"))
                        cloud_t = parse_time_minutes(r.get("clouds_time", "0:00"))
                        typ = r.get("type", "")
                        dn = r.get("dn", "Д")
                        bp = to_int(r.get("bp_count", 0))
                        mp = to_int(r.get("mp_appr", 0))
                        bp_total += bp

                        total_time += t
                        if dn == "Н":
                            night_time += t

                        if typ == "СМУ":
                            if dn == "Д":
                                d_smu_time += t
                                d_smu_cloud += cloud_t
                                bp_day_smu += bp
                            else:
                                n_smu_time += t
                                n_smu_cloud += cloud_t
                                bp_night_smu += bp
                        elif typ == "ПМУ":
                            if dn == "Н":
                                night_pmu += t
                                bp_night_pmu += bp
                            else:
                                bp_day_pmu += bp

                        if typ == "МП" or mp > 0:
                            if dn == "Н":
                                mp_night += mp if mp > 0 else 1
                            else:
                                mp_day += mp if mp > 0 else 1

        stats = {
            "total": total_time,
            "d_smu": d_smu_time,
            "d_smu_cloud": d_smu_cloud,
            "n_smu": n_smu_time,
            "n_smu_cloud": n_smu_cloud,
            "night": night_time,
            "night_pmu": night_pmu,
            "mp_day": mp_day,
            "mp_night": mp_night,
            "bp_total": bp_total,
            "bp_day_pmu": bp_day_pmu,
            "bp_day_smu": bp_day_smu,
            "bp_night_pmu": bp_night_pmu,
            "bp_night_smu": bp_night_smu
        }

        classes = [("3", "3-й класс"), ("2", "2-й класс"), ("1", "1-й класс"), ("S", "Лётчик-снайпер")]

        for ckey, cname in classes:
            req = self.data.setdefault("class_req", {}).setdefault(ckey, {})
            grid.add_widget(Label(text=f"=== {cname} ===", size_hint_y=None, height=35))

            def add_row(parent_grid, label, req_key, auto_val, is_time=True):
                req_text = str(req.get(req_key, "")).strip()
                if is_time:
                    req_num = parse_time_minutes(req_text) if req_text else 0
                    auto_str = minutes_to_str(auto_val)
                else:
                    req_num = to_int(req_text) if req_text else 0
                    auto_str = str(auto_val)

                if req_text and req_num > 0:
                    if auto_val >= req_num:
                        row_color = (0.2, 0.8, 0.3, 1)
                        bg_tint = (0.2, 0.6, 0.2, 0.25)
                    else:
                        row_color = (0.95, 0.85, 0.2, 1)
                        bg_tint = (0.8, 0.7, 0.1, 0.25)
                else:
                    row_color = (0.85, 0.9, 0.95, 1)
                    bg_tint = None

                row = BoxLayout(size_hint_y=None, height=42)
                if bg_tint:
                    with row.canvas.before:
                        Color(*bg_tint)
                        rect = Rectangle(pos=row.pos, size=row.size)
                        row.bind(pos=lambda inst, val, r=rect: setattr(r, "pos", val),
                                 size=lambda inst, val, r=rect: setattr(r, "size", val))

                lbl = Label(text=label, size_hint_x=0.42, color=row_color)
                req_input = TextInput(text=req_text, hint_text="Треб.", multiline=False,
                                      size_hint_x=0.25,
                                      background_color=(0.2, 0.22, 0.26, 1),
                                      foreground_color=(0.9, 0.95, 1, 1))
                req_input.bind(text=lambda inst, val, ck=ckey, mk=req_key: self.save_class_req(ck, mk, val))
                auto_lbl = Label(text=f"Авто: {auto_str}", size_hint_x=0.33, color=row_color)
                row.add_widget(lbl)
                row.add_widget(req_input)
                row.add_widget(auto_lbl)
                parent_grid.add_widget(row)

            # Основные строки
            add_row(grid, "Общий налёт (Ч:ММ)", "total", stats["total"], True)

            add_row(grid, "ДСМУ — всего (Ч:ММ)", "d_smu", stats["d_smu"], True)
            add_row(grid, "   из них облака (Ч:ММ)", "d_smu_cloud", stats["d_smu_cloud"], True)

            add_row(grid, "НСМУ — всего (Ч:ММ)", "n_smu", stats["n_smu"], True)
            add_row(grid, "   из них облака (Ч:ММ)", "n_smu_cloud", stats["n_smu_cloud"], True)

            add_row(grid, "Ночь — общий (Ч:ММ)", "night", stats["night"], True)
            add_row(grid, "Ночь ПМУ (Ч:ММ)", "night_pmu", stats["night_pmu"], True)

            add_row(grid, "МП — День (заходы)", "mp_day", stats["mp_day"], False)
            add_row(grid, "МП — Ночь (заходы)", "mp_night", stats["mp_night"], False)

            add_row(grid, "БП — всего", "bp_total", stats["bp_total"], False)
            add_row(grid, "   БП День ПМУ", "bp_day_pmu", stats["bp_day_pmu"], False)
            add_row(grid, "   БП День СМУ", "bp_day_smu", stats["bp_day_smu"], False)
            add_row(grid, "   БП Ночь ПМУ", "bp_night_pmu", stats["bp_night_pmu"], False)
            add_row(grid, "   БП Ночь СМУ", "bp_night_smu", stats["bp_night_smu"], False)

        scroll.add_widget(grid)
        layout.add_widget(scroll)
        self.tab4.clear_widgets()
        self.tab4.add_widget(layout)

    def save_class_req(self, ckey, mkey, val):
        self.data.setdefault("class_req", {}).setdefault(ckey, {})[mkey] = val
        save_data(self.data)

    # ---------- Вкладка 5: Подготовка к классу ----------
    def refresh_prep(self):
        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)
        scroll = ScrollView()
        content = GridLayout(cols=1, spacing=8, size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        year = str(datetime.now().year)
        hours = self.data["hours"].get(year, {})

        pmu_day_time = pmu_day_flights = pmu_night_time = pmu_night_flights = 0
        pmu_day_bp = pmu_night_bp = 0
        pmu_day_records = []
        pmu_night_records = []

        cmu_day = {"time": 0, "cloud": 0, "appr": 0}
        cmu_night = {"time": 0, "cloud": 0, "appr": 0}
        mp_day_records = []
        mp_night_records = []
        bp_day_records = []
        bp_night_records = []

        for mkey, days in hours.items():
            for dkey, recs in days.items():
                date_str = f"{dkey}.{mkey}.{year}"
                for r in recs:
                    t = parse_time_minutes(r.get("time", "0:00"))
                    typ = r.get("type", "")
                    dn = r.get("dn", "Д")
                    cloud_t = parse_time_minutes(r.get("clouds_time", "0:00"))
                    mp_appr = to_int(r.get("mp_appr", 0))
                    bp = to_int(r.get("bp_count", 0))
                    flights = to_int(r.get("flights", 0))

                    if typ == "ПМУ":
                        if dn == "Д":
                            pmu_day_time += t
                            pmu_day_flights += flights if flights > 0 else 1
                            pmu_day_bp += bp
                            if bp > 0:
                                pmu_day_records.append((date_str, bp))
                                bp_day_records.append((date_str, bp))
                        else:
                            pmu_night_time += t
                            pmu_night_flights += flights if flights > 0 else 1
                            pmu_night_bp += bp
                            if bp > 0:
                                pmu_night_records.append((date_str, bp))
                                bp_night_records.append((date_str, bp))
                    elif typ == "СМУ":
                        if dn == "Д":
                            cmu_day["time"] += t
                            cmu_day["cloud"] += cloud_t
                            cmu_day["appr"] += mp_appr
                            if bp > 0:
                                bp_day_records.append((date_str, bp))
                        else:
                            cmu_night["time"] += t
                            cmu_night["cloud"] += cloud_t
                            cmu_night["appr"] += mp_appr
                            if bp > 0:
                                bp_night_records.append((date_str, bp))
                        if mp_appr > 0:
                            if dn == "Д":
                                mp_day_records.append((date_str, mp_appr))
                            else:
                                mp_night_records.append((date_str, mp_appr))
                    elif typ == "МП" or mp_appr > 0:
                        if dn == "Д":
                            mp_day_records.append((date_str, mp_appr if mp_appr > 0 else 1))
                        else:
                            mp_night_records.append((date_str, mp_appr if mp_appr > 0 else 1))

        # ПМУ День
        pmu_d_exp = "PMU_DAY" in self.expanded_prep
        btn = Button(text=f"ПМУ День — {minutes_to_str(pmu_day_time)} {'▼' if pmu_d_exp else '▶'}",
                     size_hint_y=None, height=45)
        btn.bind(on_press=lambda inst: self.toggle_prep("PMU_DAY"))
        content.add_widget(btn)
        if pmu_d_exp:
            content.add_widget(Label(text=f"   Время: {minutes_to_str(pmu_day_time)} | Полётов: {pmu_day_flights} | БП: {pmu_day_bp}", size_hint_y=None, height=30))
            for d, b in pmu_day_records[-20:]:
                content.add_widget(Label(text=f"      {d}: БП {b}", size_hint_y=None, height=28))

        # ПМУ Ночь
        pmu_n_exp = "PMU_NIGHT" in self.expanded_prep
        btn = Button(text=f"ПМУ Ночь — {minutes_to_str(pmu_night_time)} {'▼' if pmu_n_exp else '▶'}",
                     size_hint_y=None, height=45)
        btn.bind(on_press=lambda inst: self.toggle_prep("PMU_NIGHT"))
        content.add_widget(btn)
        if pmu_n_exp:
            content.add_widget(Label(text=f"   Время: {minutes_to_str(pmu_night_time)} | Полётов: {pmu_night_flights} | БП: {pmu_night_bp}", size_hint_y=None, height=30))
            for d, b in pmu_night_records[-20:]:
                content.add_widget(Label(text=f"      {d}: БП {b}", size_hint_y=None, height=28))

        # СМУ
        cmu_exp = "CMU" in self.expanded_prep
        btn = Button(text=f"СМУ — {minutes_to_str(cmu_day['time'] + cmu_night['time'])} {'▼' if cmu_exp else '▶'}",
                     size_hint_y=None, height=45)
        btn.bind(on_press=lambda inst: self.toggle_prep("CMU"))
        content.add_widget(btn)
        if cmu_exp:
            content.add_widget(Label(text=f"   День — СМУ: {minutes_to_str(cmu_day['time'])} | Облака: {minutes_to_str(cmu_day['cloud'])} | Заходы: {cmu_day['appr']}", size_hint_y=None, height=30))
            content.add_widget(Label(text=f"   Ночь — СМУ: {minutes_to_str(cmu_night['time'])} | Облака: {minutes_to_str(cmu_night['cloud'])} | Заходы: {cmu_night['appr']}", size_hint_y=None, height=30))

        # БП
        bp_exp = "BP" in self.expanded_prep
        total_bp = sum(b for _, b in bp_day_records) + sum(b for _, b in bp_night_records)
        btn = Button(text=f"БП — всего {total_bp} {'▼' if bp_exp else '▶'}",
                     size_hint_y=None, height=45)
        btn.bind(on_press=lambda inst: self.toggle_prep("BP"))
        content.add_widget(btn)
        if bp_exp:
            content.add_widget(Label(text=f"   День — БП: {sum(b for _, b in bp_day_records)}", size_hint_y=None, height=30))
            for d, b in bp_day_records[-20:]:
                content.add_widget(Label(text=f"      {d}: БП {b}", size_hint_y=None, height=28))
            content.add_widget(Label(text=f"   Ночь — БП: {sum(b for _, b in bp_night_records)}", size_hint_y=None, height=30))
            for d, b in bp_night_records[-20:]:
                content.add_widget(Label(text=f"      {d}: БП {b}", size_hint_y=None, height=28))

        # МП
        mp_exp = "MP" in self.expanded_prep
        total_mp = sum(c for _, c in mp_day_records) + sum(c for _, c in mp_night_records)
        btn = Button(text=f"МП — заходов {total_mp} {'▼' if mp_exp else '▶'}",
                     size_hint_y=None, height=45)
        btn.bind(on_press=lambda inst: self.toggle_prep("MP"))
        content.add_widget(btn)
        if mp_exp:
            content.add_widget(Label(text=f"   День — МП: {sum(c for _, c in mp_day_records)}", size_hint_y=None, height=30))
            for d, c in mp_day_records[-20:]:
                content.add_widget(Label(text=f"      {d}: заходов {c}", size_hint_y=None, height=28))
            content.add_widget(Label(text=f"   Ночь — МП: {sum(c for _, c in mp_night_records)}", size_hint_y=None, height=30))
            for d, c in mp_night_records[-20:]:
                content.add_widget(Label(text=f"      {d}: заходов {c}", size_hint_y=None, height=28))

        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.tab5.clear_widgets()
        self.tab5.add_widget(layout)

    def toggle_prep(self, key):
        if key in self.expanded_prep:
            self.expanded_prep.remove(key)
        else:
            self.expanded_prep.add(key)
        self.refresh_prep()

    def refresh_all(self):
        self.refresh_checks()
        self.refresh_months()
        self.refresh_years()
        self.refresh_class()
        self.refresh_prep()

if __name__ == "__main__":
    FlightLogApp().run()
