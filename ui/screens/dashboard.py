from collections import defaultdict
from tkinter import messagebox

import customtkinter as ctk
import pymysql

from ..components import make_card
from ..theme import COLORS
from utils import format_angka


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.workspace = workspace
        self.user = user
        self.years = []
        self.year_var = ctk.StringVar(value="Memuat tahun…")

        # Area scroll untuk seluruh isi Dashboard.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.scroll_area = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["blue_light"],
            scrollbar_button_hover_color="#DBEAFE",
        )
        self.scroll_area.grid(row=0, column=0, sticky="nsew")
        self.scroll_area.grid_columnconfigure(0, weight=1)

        self._build_header()
        self.metrics = ctk.CTkFrame(self.scroll_area, fg_color="transparent")
        self.metrics.grid(row=1, column=0, sticky="ew", pady=(8, 12))
        for column in range(3):
            self.metrics.grid_columnconfigure(column, weight=1, uniform="metric")

        self.categories = ctk.CTkFrame(self.scroll_area, fg_color="transparent")
        self.categories.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        for column in range(3):
            self.categories.grid_columnconfigure(column, weight=1, uniform="category")

        self.table_card = make_card(self.scroll_area)
        self.table_card.grid(row=3, column=0, sticky="nsew")
        self._load()

    def _build_header(self):
        header = ctk.CTkFrame(self.scroll_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            title_block,
            text="Dashboard Potensi Produksi Pangan",
            font=self.app.fonts.make("sans", 22, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_block,
            text="Ringkasan potensi produksi pangan Jawa Timur",
            font=self.app.fonts.make("sans", 12),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.grid(row=0, column=1, sticky="e", pady=(0, 8))
        ctk.CTkLabel(
            controls,
            text="Provinsi Jawa Timur",
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["blue"],
            fg_color=COLORS["blue_light"],
            corner_radius=14,
            height=28,
            width=145,
        ).grid(row=0, column=0, padx=(0, 8))
        self.year_menu = ctk.CTkOptionMenu(
            controls,
            values=["Memuat tahun…"],
            variable=self.year_var,
            command=self._select_year,
            width=135,
            height=34,
            font=self.app.fonts.make("sans", 11, "bold"),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )
        self.year_menu.grid(row=0, column=1)

    def _load(self):
        try:
            self.years = self.app.produksi_service.semua_tahun()
        except pymysql.MySQLError as error:
            self._show_error(error)
            return
        if not self.years:
            self._show_empty("Belum ada data produksi di database.")
            return
        self.year_var.set(str(self.years[0]))
        self.year_menu.configure(values=[str(year) for year in self.years])
        self._render_year(self.years[0])

    def _select_year(self, value):
        try:
            year = int(value)
        except ValueError:
            return
        self._render_year(year)

    def _render_year(self, year):
        try:
            dashboard = self.app.produksi_service.dashboard(year)
        except pymysql.MySQLError as error:
            self._show_error(error)
            return
        for child in self.metrics.winfo_children():
            child.destroy()
        for child in self.categories.winfo_children():
            child.destroy()
        for child in self.table_card.winfo_children():
            child.destroy()

        values = [
            ("Total Produksi Pangan", format_angka(dashboard.total_produksi()), "ton"),
            ("Total Komoditas Terdata", str(dashboard.jumlah_komoditas()), "komoditas"),
            ("Wilayah Penghasil Aktif", str(dashboard.jumlah_wilayah()), "kabupaten/kota"),
        ]
        for column, (title, value, suffix) in enumerate(values):
            card = make_card(self.metrics)
            card.grid(row=0, column=column, padx=(0 if column == 0 else 8, 8), sticky="ew")
            ctk.CTkLabel(
                card, text=title, font=self.app.fonts.make("poppins", 13),
                text_color=COLORS["muted"], anchor="w"
            ).pack(anchor="w", padx=18, pady=(16, 5))
            ctk.CTkLabel(
                card, text=value, font=self.app.fonts.make("sans", 24, "bold"),
                text_color=COLORS["navy"], anchor="w"
            ).pack(anchor="w", padx=18)
            ctk.CTkLabel(
                card, text=suffix, font=self.app.fonts.make("sans", 11),
                text_color=COLORS["muted"], anchor="w"
            ).pack(anchor="w", padx=18, pady=(0, 15))

        category_totals = dict(dashboard.per_kategori())
        category_statuses = defaultdict(set)
        for item in dashboard.daftar:
            if item.komoditas.nama != "Beras":
                category_statuses[item.komoditas.kategori].add(item.status.casefold())
        category_colors = {
            "Tanaman Pangan": COLORS["blue_light"],
            "Peternakan": COLORS["green"],
            "Hortikultura": COLORS["yellow"],
        }
        category_text = {
            "Tanaman Pangan": COLORS["navy"],
            "Peternakan": COLORS["green_text"],
            "Hortikultura": COLORS["yellow_text"],
        }
        for column, category in enumerate(("Tanaman Pangan", "Peternakan", "Hortikultura")):
            card = make_card(
                self.categories,
                fg_color=category_colors[category],
                border_color=category_colors[category],
            )
            card.grid(row=0, column=column, padx=(0 if column == 0 else 8, 8), sticky="ew")
            ctk.CTkLabel(
                card, text=category, font=self.app.fonts.make("poppins", 13, "bold"),
                text_color=category_text[category], anchor="w"
            ).pack(anchor="w", padx=18, pady=(14, 4))
            total = category_totals.get(category)
            text = f"{format_angka(total)} ton" if total is not None else "Belum ada data"
            ctk.CTkLabel(
                card, text=text, font=self.app.fonts.make("sans", 17, "bold"),
                text_color=category_text[category], anchor="w"
            ).pack(anchor="w", padx=18, pady=(0, 6))
            statuses = category_statuses.get(category, set())
            badge_text = (
                "Campuran"
                if len(statuses) > 1
                else next(iter(statuses)).title()
                if statuses
                else "Belum ada status"
            )
            ctk.CTkLabel(
                card,
                text=badge_text,
                font=self.app.fonts.make("sans", 9, "bold"),
                text_color=category_text[category],
                fg_color=COLORS["surface"],
                corner_radius=10,
                height=22,
                width=100,
            ).pack(anchor="w", padx=18, pady=(0, 10))

        self._render_top_regions(dashboard)

    def _render_top_regions(self, dashboard):
        ctk.CTkLabel(
            self.table_card,
            text="5 Wilayah Penghasil Terbesar Jawa Timur",
            font=self.app.fonts.make("sans", 17, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(anchor="w", padx=20, pady=(16, 10))
        table = ctk.CTkFrame(self.table_card, fg_color="transparent")
        table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        headers = ["#", "Kabupaten/Kota", "Komoditas Unggulan", "Total Produksi (Ton)", "Perbandingan"]
        widths = [35, 150, 150, 140, 170]
        for column, (title, width) in enumerate(zip(headers, widths)):
            table.grid_columnconfigure(column, minsize=width, weight=1 if column in (1, 4) else 0)
            ctk.CTkLabel(
                table, text=title, font=self.app.fonts.make("sans", 11, "bold"),
                text_color=COLORS["muted"], anchor="w"
            ).grid(row=0, column=column, sticky="ew", padx=7, pady=(4, 8))

        totals = defaultdict(float)
        by_commodity = defaultdict(lambda: defaultdict(float))
        for item in dashboard.daftar:
            if item.wilayah.tipe == "provinsi" or item.komoditas.nama == "Beras":
                continue
            tons = item.jumlah_ton()
            totals[item.wilayah.nama] += tons
            by_commodity[item.wilayah.nama][item.komoditas.nama] += tons
        ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:5]
        max_total = ranked[0][1] if ranked else 0
        if not ranked:
            ctk.CTkLabel(
                table, text="Tidak ada data wilayah untuk tahun ini.",
                font=self.app.fonts.make("sans", 13), text_color=COLORS["muted"]
            ).grid(row=1, column=0, columnspan=5, sticky="w", padx=7, pady=14)
            return

        for row, (region, total) in enumerate(ranked, start=1):
            favorite = max(by_commodity[region].items(), key=lambda pair: pair[1])[0]
            row_color = "#F7F9FC" if row % 2 == 0 else COLORS["surface"]
            for column, text in (
                (0, str(row)),
                (1, region),
                (2, favorite),
                (3, format_angka(total)),
            ):
                family = "poppins" if column == 1 else "sans"
                ctk.CTkLabel(
                    table,
                    text=text,
                    font=self.app.fonts.make(family, 12, "bold" if column == 1 else "normal"),
                    text_color=COLORS["text"],
                    fg_color=row_color,
                    anchor="w",
                    corner_radius=6,
                ).grid(row=row, column=column, sticky="ew", padx=3, pady=2, ipady=8)
            progress = ctk.CTkProgressBar(
                table,
                height=11,
                progress_color=COLORS["blue"],
                fg_color=COLORS["blue_light"],
            )
            progress.grid(row=row, column=4, sticky="ew", padx=9, pady=8)
            progress.set(total / max_total if max_total else 0)

    def _show_empty(self, text):
        for child in self.table_card.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self.table_card, text=text, font=self.app.fonts.make("poppins", 15),
            text_color=COLORS["muted"]
        ).pack(expand=True, padx=20, pady=30)

    def _show_error(self, error):
        messagebox.showerror(
            "Database MINOTABE",
            f"Tidak dapat memuat dashboard.\n\n{error}",
            parent=self,
        )

class Dashboard:
    """Ringkasan produksi untuk satu tahun."""

    def __init__(self, tahun, daftar_produksi):
        self.tahun = tahun
        # aggregation: Dashboard menampung produksi yang dibuat dari luar
        self.daftar = list(daftar_produksi)
        # Beras tidak dihitung pada total karena berasal dari padi.
        # Baris provinsi hanya dihitung jika komoditas itu belum punya data
        # kabupaten/kota, supaya tidak terhitung dua kali.
        punya_kabupaten = {p.komoditas.id for p in self.daftar if p.wilayah.tipe != "provinsi"}
        self.__untuk_total = [
            p for p in self.daftar
            if p.komoditas.nama != "Beras"
            and not (p.wilayah.tipe == "provinsi" and p.komoditas.id in punya_kabupaten)
        ]

    def jumlah_komoditas(self):
        return len({p.komoditas.id for p in self.daftar})

    def jumlah_wilayah(self):
        return len({p.wilayah.id for p in self.daftar if p.wilayah.tipe != "provinsi"})

    def total_produksi(self):
        return sum(p.jumlah_ton() for p in self.__untuk_total)

    def per_kategori(self):
        hasil = {}
        for p in self.__untuk_total:
            hasil[p.komoditas.kategori] = hasil.get(p.komoditas.kategori, 0) + p.jumlah_ton()
        return sorted(hasil.items(), key=lambda x: x[1], reverse=True)

    def wilayah_terbesar(self, banyak=5):
        hasil = {}
        for p in self.__untuk_total:
            if p.wilayah.tipe != "provinsi":
                hasil[p.wilayah.nama] = hasil.get(p.wilayah.nama, 0) + p.jumlah_ton()
        return sorted(hasil.items(), key=lambda x: x[1], reverse=True)[:banyak]
