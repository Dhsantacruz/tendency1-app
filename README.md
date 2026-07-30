"""
main.py — Tendency (Android build via Kivy/buildozer)

A market-tendency reader: plain-language technical + news-tone summary for
a stock or crypto ticker. Not a prediction tool, not financial advice.
"""

import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.graphics import Color, Line, Ellipse

import market

Builder.load_file("tendency.kv")

UP_COLOR = (0.24, 0.81, 0.56, 1)
DOWN_COLOR = (0.94, 0.33, 0.42, 1)
GOLD_COLOR = (0.83, 0.66, 0.23, 1)
MUTED = (0.55, 0.58, 0.65, 1)
TEXT = (0.91, 0.9, 0.87, 1)
PANEL = (0.09, 0.11, 0.14, 1)

QUICK_TICKERS = {"Stock": ["AAPL", "TSLA", "MSFT", "NVDA"], "Crypto": ["BTC", "ETH", "SOL", "DOGE"]}


def score_color(score):
    if score >= 1:
        return UP_COLOR
    if score <= -1:
        return DOWN_COLOR
    return GOLD_COLOR


class LineChart(Widget):
    """Simple canvas-drawn line chart. No matplotlib/numpy needed."""

    def set_series(self, series_list):
        # series_list: list of (values_list, color_tuple)
        self.series_list = series_list
        self.redraw()

    def on_size(self, *args):
        if hasattr(self, "series_list"):
            self.redraw()

    def redraw(self):
        self.canvas.clear()
        if not getattr(self, "series_list", None):
            return
        all_vals = [v for series, _ in self.series_list for v in series if v is not None]
        if not all_vals:
            return
        vmin, vmax = min(all_vals), max(all_vals)
        vrange = (vmax - vmin) or 1

        with self.canvas:
            Color(0.16, 0.19, 0.25, 1)
            for frac in (0.0, 0.5, 1.0):
                y = self.y + frac * self.height
                Line(points=[self.x, y, self.x + self.width, y], width=1)

            for values, color in self.series_list:
                pts = []
                n = len(values)
                if n < 2:
                    continue
                for i, v in enumerate(values):
                    if v is None:
                        continue
                    x = self.x + (i / (n - 1)) * self.width
                    y = self.y + ((v - vmin) / vrange) * self.height
                    pts.extend([x, y])
                if len(pts) >= 4:
                    Color(*color)
                    Line(points=pts, width=1.6)


class Gauge(Widget):
    """The signature 'see-saw' tendency gauge, tied to the app's plain-language metaphor."""

    def set_score(self, score):
        self.score = score
        self.redraw()

    def on_size(self, *args):
        if hasattr(self, "score"):
            self.redraw()

    def redraw(self):
        self.canvas.clear()
        clamped = max(-4, min(4, self.score))
        color = score_color(self.score)
        cx = self.x + self.width / 2
        cy = self.y + dp(14)
        bar_w = self.width * 0.8
        bar_left = cx - bar_w / 2

        with self.canvas:
            # base bar (the "see-saw")
            Color(0.16, 0.19, 0.25, 1)
            Line(points=[bar_left, cy, bar_left + bar_w, cy], width=3)

            # tilt indicator: a needle offset from center based on score
            Color(*color)
            offset = (clamped / 4) * (bar_w / 2 - dp(10))
            needle_x = cx + offset
            needle_y = cy + dp(28)
            Line(points=[cx, cy, needle_x, needle_y], width=3)
            Ellipse(pos=(needle_x - dp(6), needle_y - dp(6)), size=(dp(12), dp(12)))
            Ellipse(pos=(cx - dp(4), cy - dp(4)), size=(dp(8), dp(8)))


class RootLayout(BoxLayout):
    def on_kv_post(self, base_widget):
        self.build_chips("Stock")
        self.ids.asset_type.bind(text=lambda spinner, val: self.build_chips(val))

    def build_chips(self, asset_type):
        from kivy.factory import Factory
        box = self.ids.quick_chips
        box.clear_widgets()
        for sym in QUICK_TICKERS.get(asset_type, []):
            chip = Factory.Chip(text=sym)
            chip.bind(on_release=lambda inst, s=sym: self.quick_pick(s))
            box.add_widget(chip)

    def quick_pick(self, symbol):
        self.ids.symbol_input.text = symbol
        self.run_analysis()

    def run_analysis(self):
        symbol = self.ids.symbol_input.text.strip()
        if not symbol:
            return
        asset_type = "crypto" if self.ids.asset_type.text == "Crypto" else "stock"

        self.ids.status_label.text = f"Fetching {symbol.upper()}..."
        self.ids.status_label.height = dp(30)
        self.ids.results_box.clear_widgets()
        self.ids.analyze_btn.disabled = True

        thread = threading.Thread(target=self._fetch, args=(symbol, asset_type), daemon=True)
        thread.start()

    def _fetch(self, symbol, asset_type):
        try:
            data = market.analyze(symbol, asset_type)
            Clock.schedule_once(lambda dt: self._render(data))
        except Exception as e:
            Clock.schedule_once(lambda dt: self._show_error(str(e)))

    def _show_error(self, msg):
        self.ids.analyze_btn.disabled = False
        self.ids.status_label.text = f"Error: {msg}"

    def _render(self, data):
        self.ids.analyze_btn.disabled = False
        self.ids.status_label.text = ""
        self.ids.status_label.height = 0
        box = self.ids.results_box
        box.clear_widgets()

        v = data["verdict"]
        m = v["metrics"]

        # --- Price header ---
        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(64), padding=[dp(12), dp(8)])
        name_lbl = Label(text=f"{data['display_name']} \u00b7 {data['symbol']}", font_size="12sp", color=MUTED,
                          size_hint_y=None, height=dp(18), halign="left", valign="middle")
        name_lbl.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
        price = m["close"] or 0
        price_lbl = Label(text=f"$ {price:,.2f}", font_size="24sp", bold=True,
                           color=score_color(v["score"]), size_hint_y=None, height=dp(34),
                           halign="left", valign="middle")
        price_lbl.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
        header.add_widget(name_lbl)
        header.add_widget(price_lbl)
        box.add_widget(header)

        # --- Chart card ---
        chart_card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(180), padding=dp(10), spacing=dp(6))
        chart_title = Label(text="PRICE \u00b7 20 & 50 DAY TREND", font_size="10sp", color=MUTED,
                             size_hint_y=None, height=dp(16), halign="left")
        chart_title.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
        chart = LineChart(size_hint_y=1)
        chart.bind(size=lambda w, *_: chart.on_size())
        chart_card.add_widget(chart_title)
        chart_card.add_widget(chart)
        box.add_widget(chart_card)
        chart.set_series([
            (data["close"], TEXT),
            (data["indicators"]["sma20"], GOLD_COLOR),
            (data["indicators"]["sma50"], (0.36, 0.55, 0.94, 1)),
        ])

        # --- Gauge + verdict card ---
        verdict_card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(240), padding=dp(12), spacing=dp(6))
        gauge = Gauge(size_hint_y=None, height=dp(70))
        gauge.bind(size=lambda w, *_: gauge.on_size())
        headline_lbl = Label(text=v["headline"], font_size="18sp", bold=True, color=score_color(v["score"]),
                              size_hint_y=None, height=dp(26))
        kid_lbl = Label(text=v["kid_explain"], font_size="12sp", color=MUTED, size_hint_y=None,
                         height=dp(50), halign="center", valign="top")
        kid_lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))

        reasons_text = "\n".join(f"\u2013 {r}" for r in v["reasons"])
        reasons_lbl = Label(text=reasons_text, font_size="12sp", color=TEXT, size_hint_y=None,
                             halign="left", valign="top")
        reasons_lbl.bind(width=lambda w, *_: setattr(w, "text_size", (w.width, None)))
        reasons_lbl.bind(texture_size=lambda w, *_: setattr(w, "height", w.texture_size[1]))

        verdict_card.add_widget(gauge)
        verdict_card.add_widget(headline_lbl)
        verdict_card.add_widget(kid_lbl)
        verdict_card.add_widget(reasons_lbl)
        box.add_widget(verdict_card)
        gauge.set_score(v["score"])

        # --- Metrics row ---
        metrics_row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        for label, val in [("SMA20", m["sma20"]), ("SMA50", m["sma50"]), ("RSI14", m["rsi14"])]:
            cell = BoxLayout(orientation="vertical", padding=dp(6))
            cell.add_widget(Label(text=label, font_size="9sp", color=MUTED, size_hint_y=0.4))
            cell.add_widget(Label(text=f"{val:.2f}" if val is not None else "\u2014", font_size="13sp", color=TEXT))
            metrics_row.add_widget(cell)
        box.add_widget(metrics_row)

        # --- News ---
        news_title = Label(text="RECENT HEADLINES & TONE", font_size="10sp", color=MUTED,
                            size_hint_y=None, height=dp(20), halign="left")
        news_title.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
        box.add_widget(news_title)

        if not data["news"]:
            box.add_widget(Label(text="No recent headlines found.", font_size="12sp", color=MUTED,
                                  size_hint_y=None, height=dp(30)))
        for item in data["news"]:
            tone = "positive" if item["sentiment"] > 0 else "negative" if item["sentiment"] < 0 else "neutral"
            color = UP_COLOR if item["sentiment"] > 0 else DOWN_COLOR if item["sentiment"] < 0 else MUTED
            news_box = BoxLayout(orientation="vertical", size_hint_y=None, padding=[0, dp(6)], spacing=dp(2))
            title_lbl = Label(text=item["title"], font_size="12.5sp", color=TEXT, size_hint_y=None,
                               halign="left", valign="top")
            title_lbl.bind(width=lambda w, *_: setattr(w, "text_size", (w.width, None)))
            title_lbl.bind(texture_size=lambda w, *_: setattr(w, "height", w.texture_size[1]))
            tone_lbl = Label(text=f"[{tone} tone]", font_size="10sp", color=color, size_hint_y=None,
                              height=dp(16), halign="left")
            tone_lbl.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
            news_box.add_widget(title_lbl)
            news_box.add_widget(tone_lbl)
            news_box.bind(minimum_height=news_box.setter("height"))
            box.add_widget(news_box)


class TendencyApp(App):
    def build(self):
        self.title = "Tendency"
        return RootLayout()


if __name__ == "__main__":
    TendencyApp().run()
