from datetime import date, timedelta
from tkinter import messagebox

import customtkinter as ctk
import pymysql
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from ..components import add_page_heading, make_button, make_card
from ..theme import COLORS
from utils import format_angka


MONTHS = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)
SHORT_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
)


def _format_percent(value):
    if value is None:
        return "—"
    return f"{float(value):+.1f}".replace(".", ",") + "%"


def _format_money(value):
    if value is None:
        return "—"
    return "Rp" + format_angka(value)


def _month_year(value):
    if value is None:
        return "—"
    return f"{MONTHS[value.month - 1]} {value.year}"


def _previous_month(value):
    return date(value.year, value.month, 1) - timedelta(days=1)


class PriceTrendPage(ctk.CTkFrame):
    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.user = user
        self.commodities = []
        self.commodity_by_name = {}
        self.periods_by_label = {}
        self.chart_canvas = None
        self.chart_figure = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self._build()
        self._load_commodities()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        add_page_heading(
            header,
            "Tren Harga Produsen",
            "Pantau harga produsen tingkat Provinsi Jawa Timur tahun 2020-2025 • Sumber : BPS",
            self.app.fonts,
        )

        filters = make_card(self)
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        filters.grid_columnconfigure(1, weight=2)
        filters.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            filters,
            text="Pilih Komoditas",
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["muted"],
        ).grid(row=0, column=0, sticky="w", padx=(14, 8), pady=12)
        self.commodity_var = ctk.StringVar(value="Memuat komoditas…")
        self.commodity_menu = ctk.CTkOptionMenu(
            filters,
            values=["Memuat komoditas…"],
            variable=self.commodity_var,
            command=self._commodity_changed,
            height=36,
            font=self.app.fonts.make("sans", 10),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )
        self.commodity_menu.grid(row=0, column=1, sticky="ew", padx=4, pady=12)

        ctk.CTkLabel(
            filters,
            text="Periode",
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["muted"],
        ).grid(row=0, column=2, sticky="w", padx=(12, 6), pady=12)
        self.period_var = ctk.StringVar(value="Pilih komoditas")
        self.period_menu = ctk.CTkOptionMenu(
            filters,
            values=["Pilih komoditas"],
            variable=self.period_var,
            command=self._period_changed,
            height=36,
            font=self.app.fonts.make("sans", 10),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )
        self.period_menu.grid(row=0, column=3, sticky="ew", padx=4, pady=12)

        self.show_button = make_button(
            filters,
            "Tampilkan Tren",
            self._show_trend,
            self.app.fonts,
            width=142,
            height=36,
            corner_radius=10,
        )
        self.show_button.grid(row=0, column=4, padx=(8, 14), pady=12)
        self.show_button.configure(state="disabled")

        self.metrics = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        for column in range(3):
            self.metrics.grid_columnconfigure(column, weight=1)
        self._render_metrics(None)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=55)
        body.grid_columnconfigure(1, weight=45)
        body.grid_rowconfigure(0, weight=1)

        self.chart_card = make_card(body)
        self.chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.chart_card.grid_columnconfigure(0, weight=1)
        self.chart_card.grid_rowconfigure(2, weight=1)
        self.chart_heading = ctk.CTkLabel(
            self.chart_card,
            text="Harga bulanan",
            font=self.app.fonts.make("poppins", 14, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        )
        self.chart_heading.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 0))
        self.chart_subheading = ctk.CTkLabel(
            self.chart_card,
            text="Pilih komoditas dan periode untuk menampilkan grafik.",
            font=self.app.fonts.make("sans", 9),
            text_color=COLORS["muted"],
            anchor="w",
        )
        self.chart_subheading.grid(
            row=1, column=0, sticky="ew", padx=14, pady=(2, 0)
        )
        self.chart_area = ctk.CTkFrame(self.chart_card, fg_color="transparent")
        self.chart_area.grid(row=2, column=0, sticky="nsew", padx=6, pady=(2, 8))
        self.chart_area.grid_columnconfigure(0, weight=1)
        self.chart_area.grid_rowconfigure(0, weight=1)
        self._show_chart_placeholder(
            "Grafik akan tampil setelah tombol Tampilkan Tren ditekan."
        )

        self.summary_card = make_card(body)
        self.summary_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.summary_card.grid_columnconfigure(0, weight=1)
        self.summary_card.grid_rowconfigure(1, weight=1)
        self.summary_heading = ctk.CTkLabel(
            self.summary_card,
            text="Ringkasan seluruh komoditas",
            font=self.app.fonts.make("poppins", 14, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        )
        self.summary_heading.grid(
            row=0, column=0, sticky="ew", padx=14, pady=(12, 6)
        )
        self.summary_table = ctk.CTkScrollableFrame(
            self.summary_card,
            fg_color="transparent",
            corner_radius=8,
        )
        self.summary_table.grid(
            row=1, column=0, sticky="nsew", padx=8, pady=(0, 10)
        )
        self._render_summary_table([])

    def _load_commodities(self):
        try:
            self.commodities = self.app.harga_service.semua_komoditas()
        except pymysql.MySQLError as error:
            self.commodity_menu.configure(values=["Data harga belum tersedia"])
            self.commodity_var.set("Data harga belum tersedia")
            self.period_menu.configure(values=["—"])
            self.period_var.set("—")
            self._show_database_error(error)
            return

        self.commodity_by_name = {
            item["nama"]: item for item in self.commodities
        }
        names = list(self.commodity_by_name)
        if not names:
            self.commodity_menu.configure(values=["Tidak ada komoditas"])
            self.commodity_var.set("Tidak ada komoditas")
            self.period_menu.configure(values=["—"])
            self.period_var.set("—")
            self._show_chart_placeholder(
                "Belum ada komoditas harga. Periksa isi tabel harga_komoditas."
            )
            return

        self.commodity_menu.configure(values=names)
        self.commodity_var.set(names[0])
        self._commodity_changed(names[0])

    def _commodity_changed(self, name):
        commodity = self.commodity_by_name.get(name)
        if commodity is None:
            return
        self.show_button.configure(state="disabled")
        try:
            periods = self.app.harga_service.periode_tersedia(commodity["id"])
        except pymysql.MySQLError as error:
            self._show_database_error(error)
            return

        self.periods_by_label = {}
        for period in periods:
            semester_label = (
                "Januari – Juni" if int(period["semester"]) == 1
                else "Juli – Desember"
            )
            label = f"{semester_label} {period['tahun']}"
            self.periods_by_label[label] = period

        labels = list(self.periods_by_label)
        if labels:
            self.period_menu.configure(values=labels)
            self.period_var.set(labels[0])
            self.show_button.configure(state="normal")
            self._period_changed(labels[0])
        else:
            self.period_menu.configure(values=["Tidak ada periode"])
            self.period_var.set("Tidak ada periode")
            self._reset_results(
                f"Belum ada data harga untuk {commodity['nama']}."
            )

    def _period_changed(self, _label):
        self._reset_results(
            "Tekan Tampilkan Tren untuk memuat harga dan ringkasan periode ini."
        )

    def _show_trend(self):
        commodity = self.commodity_by_name.get(self.commodity_var.get())
        period = self.periods_by_label.get(self.period_var.get())
        if commodity is None or period is None:
            messagebox.showwarning(
                "Pilihan belum lengkap",
                "Pilih komoditas dan periode yang tersedia.",
                parent=self,
            )
            return

        self.show_button.configure(state="disabled")
        self.update_idletasks()
        try:
            result = self.app.harga_service.tren(
                commodity["id"],
                period["awal"],
                period["akhir"],
            )
        except pymysql.MySQLError as error:
            self.show_button.configure(state="normal")
            self._show_database_error(error)
            return
        self.show_button.configure(state="normal")
        self._render_trend(commodity, period, result)

    def _render_trend(self, commodity, period, result):
        self._render_metrics(result)
        self._render_chart(commodity, result)
        self._render_summary_table(
            result["ringkasan"],
            period["akhir"],
        )

    def _render_metrics(self, result):
        for child in self.metrics.winfo_children():
            child.destroy()

        if result is None:
            cards = [
                ("Kenaikan tertinggi", "—", "Tampilkan tren untuk melihat data.", COLORS["red_text"]),
                ("Penurunan terbesar", "—", "Tampilkan tren untuk melihat data.", COLORS["green_text"]),
                ("Rata-rata perubahan", "—", "Tampilkan tren untuk melihat data.", COLORS["blue"]),
            ]
        else:
            increase = result["kenaikan"]
            decrease = result["penurunan"]
            aggregate = result["perubahan"] or {}
            cards = [
                self._change_metric("Kenaikan tertinggi bulan ini", increase, COLORS["red_text"]),
                self._change_metric("Penurunan terbesar bulan ini", decrease, COLORS["green_text"]),
                (
                    "Rata-rata perubahan harga",
                    _format_percent(aggregate.get("rata_persen")),
                    (
                        f"{int(aggregate.get('naik') or 0)} naik, "
                        f"{int(aggregate.get('turun') or 0)} turun dari "
                        f"{int(aggregate.get('jumlah_komoditas') or 0)} komoditas utama"
                    ),
                    COLORS["blue"],
                ),
            ]

        for column, (title, value, detail, accent) in enumerate(cards):
            card = make_card(self.metrics)
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 5, 5))
            ctk.CTkLabel(
                card,
                text=title,
                font=self.app.fonts.make("sans", 9),
                text_color=COLORS["muted"],
                anchor="w",
            ).pack(fill="x", padx=12, pady=(9, 2))
            ctk.CTkLabel(
                card,
                text=value,
                font=self.app.fonts.make("sans", 14, "bold"),
                text_color=COLORS["navy"],
                anchor="w",
                wraplength=250,
            ).pack(fill="x", padx=12, pady=(0, 2))
            ctk.CTkLabel(
                card,
                text=detail,
                font=self.app.fonts.make("sans", 9, "bold"),
                text_color=accent,
                anchor="w",
                wraplength=290,
            ).pack(fill="x", padx=12, pady=(0, 9))

    @staticmethod
    def _change_metric(title, item, accent):
        if item is None:
            return title, "Tidak ada data", "Tidak ada perubahan pada periode pembanding.", accent
        return (
            title,
            item["nama"],
            (
                f"{_format_money(item['harga'])}/{item['satuan']}  ·  "
                f"{_format_change(item.get('selisih'), item.get('persen'))}"
            ),
            accent,
        )

    def _render_chart(self, commodity, result):
        self._destroy_chart()
        monthly = result["bulanan"]
        if not monthly:
            self.chart_heading.configure(
                text=f"Harga bulanan: {commodity['nama']}"
            )
            self.chart_subheading.configure(text="Tidak ada data bulanan pada periode ini.")
            self._show_chart_placeholder("Data harga untuk grafik tidak tersedia.")
            return

        dates = [item["periode"] for item in monthly]
        prices = [float(item["harga"]) for item in monthly]
        average = result["rata_rata"] or {}
        month_count = int(average.get("jumlah_bulan") or 0)
        average_text = (
            f"Rata-rata {month_count} bulan: {_format_money(average.get('rata_rata'))}"
            f"/{commodity['satuan']}"
        )
        self.chart_heading.configure(
            text=f"Harga bulanan: {commodity['nama']} (Rp/{commodity['satuan']})"
        )
        self.chart_subheading.configure(text=average_text)

        figure = Figure(figsize=(5.2, 3.2), dpi=100, facecolor=COLORS["surface"])
        axis = figure.add_subplot(111)
        positions = list(range(len(prices)))
        axis.plot(
            positions,
            prices,
            color=COLORS["blue"],
            marker="o",
            markersize=5,
            linewidth=2.2,
        )
        for position, price in zip(positions, prices):
            axis.annotate(
                format_angka(price),
                (position, price),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                fontsize=8,
                color=COLORS["navy"],
                fontweight="bold",
            )
        axis.set_xticks(
            positions,
            [SHORT_MONTHS[item.month - 1] for item in dates],
        )
        axis.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _position: format_angka(value))
        )
        axis.set_ylabel(f"Rupiah/{commodity['satuan']}", fontsize=8)
        axis.grid(axis="y", color=COLORS["border"], linewidth=0.6)
        axis.set_axisbelow(True)
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.spines["left"].set_color(COLORS["border"])
        axis.spines["bottom"].set_color(COLORS["border"])
        axis.tick_params(colors=COLORS["muted"], labelsize=8)
        axis.margins(x=0.08, y=0.2)
        figure.tight_layout()
        self.chart_figure = figure
        self.chart_canvas = FigureCanvasTkAgg(figure, master=self.chart_area)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().grid(
            row=0, column=0, sticky="nsew", padx=4, pady=4
        )

    def _render_summary_table(self, rows, end_date=None):
        for child in self.summary_table.winfo_children():
            child.destroy()
        if end_date is not None:
            previous = _month_year(_previous_month(end_date))
            current = _month_year(end_date)
            self.summary_heading.configure(
                text=(
                    "Ringkasan seluruh komoditas Jawa Timur · "
                    f"{previous} ke {current}"
                )
            )
        else:
            self.summary_heading.configure(
                text="Ringkasan seluruh komoditas"
            )

        if not rows:
            ctk.CTkLabel(
                self.summary_table,
                text="Tidak ada komoditas dengan data untuk kedua bulan periode ini.",
                font=self.app.fonts.make("sans", 10),
                text_color=COLORS["muted"],
                wraplength=420,
                justify="left",
            ).pack(anchor="w", padx=8, pady=12)
            return

        columns = (
            ("Komoditas", 2.0),
            ("Bulan lalu", 1.0),
            ("Bulan ini", 1.0),
            ("Rata-rata", 1.0),
            ("Perubahan", 1.25),
        )
        table = ctk.CTkFrame(self.summary_table, fg_color="transparent")
        table.pack(fill="x", expand=True)
        for index, (_, weight) in enumerate(columns):
            table.grid_columnconfigure(index, weight=round(weight * 10), minsize=62)
        for column, (heading, _weight) in enumerate(columns):
            ctk.CTkLabel(
                table,
                text=heading,
                font=self.app.fonts.make("sans", 8, "bold"),
                text_color=COLORS["navy"],
                fg_color=COLORS["blue_light"],
                corner_radius=5,
                anchor="w" if column == 0 else "center",
            ).grid(row=0, column=column, sticky="ew", padx=2, pady=2, ipady=6)

        for row_index, item in enumerate(rows, start=1):
            background = "#F7F9FC" if row_index % 2 == 0 else COLORS["surface"]
            values = (
                f"{item['nama']} /{item['satuan']}",
                format_angka(item["bulan_lalu"]),
                format_angka(item["bulan_ini"]),
                format_angka(item["rata_6_bulan"]),
                _format_change(item.get("selisih"), item.get("persen")),
            )
            change_color = (
                COLORS["red_text"]
                if item.get("selisih") and item["selisih"] > 0
                else COLORS["green_text"]
                if item.get("selisih") and item["selisih"] < 0
                else COLORS["muted"]
            )
            for column, value in enumerate(values):
                ctk.CTkLabel(
                    table,
                    text=value,
                    font=self.app.fonts.make("sans", 8, "bold" if column == 0 else "normal"),
                    text_color=(
                        change_color if column == 4 else
                        COLORS["text"] if column == 0 else COLORS["muted"]
                    ),
                    fg_color=background,
                    corner_radius=4,
                    anchor="w" if column in (0, 4) else "center",
                    wraplength=150 if column == 0 else 120,
                ).grid(row=row_index, column=column, sticky="ew", padx=2, pady=2, ipady=5)

    def _show_chart_placeholder(self, text):
        for child in self.chart_area.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self.chart_area,
            text=text,
            font=self.app.fonts.make("sans", 11),
            text_color=COLORS["muted"],
            wraplength=460,
            justify="center",
        ).grid(row=0, column=0, sticky="nsew", padx=14, pady=20)

    def _destroy_chart(self):
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None
        if self.chart_figure is not None:
            self.chart_figure.clear()
            self.chart_figure = None

    def _reset_results(self, message):
        self._render_metrics(None)
        self.chart_heading.configure(text="Harga bulanan")
        self.chart_subheading.configure(
            text="Pilih komoditas dan periode untuk menampilkan grafik."
        )
        self._destroy_chart()
        self._show_chart_placeholder(message)
        self._render_summary_table([])

    def _show_database_error(self, error):
        messagebox.showerror(
            "Data Tren Harga",
            "Tidak dapat memuat data harga. Pastikan tambahan_harga.sql "
            "sudah dijalankan pada database minotabe.\n\n"
            f"{error}",
            parent=self,
        )


def _format_change(amount, percent):
    if amount is None or percent is None:
        return "—"
    sign = "+" if amount > 0 else "−" if amount < 0 else ""
    arrow = "▲" if amount > 0 else "▼" if amount < 0 else "•"
    return (
        f"{arrow} {sign}{format_angka(abs(amount))} "
        f"({_format_percent(percent)})"
    )
