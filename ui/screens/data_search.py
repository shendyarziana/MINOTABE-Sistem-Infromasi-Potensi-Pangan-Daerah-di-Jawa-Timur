from tkinter import messagebox

import customtkinter as ctk
import pymysql

from ..components import make_button, make_card
from ..theme import COLORS
from utils import format_angka


PAGE_SIZE = 30
COLUMN_WEIGHTS = (18, 17, 9, 18, 14, 12)
COLUMN_MIN_WIDTHS = (115, 105, 65, 110, 90, 85)


class DataSearchPage(ctk.CTkFrame):
    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.user = user
        self.items = []
        self.selected = None
        self.page = 0
        self.commodities = []
        self.regions = []
        self.years = []
        self.commodity_by_name = {}
        self.region_by_name = {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build()
        self._load_filters()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="Informasi & Pencarian Produksi Pangan",
            font=self.app.fonts.make("sans", 22, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(anchor="w")
        self.summary_label = ctk.CTkLabel(
            header,
            text="Provinsi Jawa Timur • Memuat data produksi...",
            font=self.app.fonts.make("sans", 11),
            text_color=COLORS["muted"],
            anchor="w",
        )
        self.summary_label.pack(anchor="w", pady=(2, 10))

        self.filter_card = make_card(self)
        self.filter_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for column, weight in enumerate((30, 12, 14, 13, 9, 7)):
            self.filter_card.grid_columnconfigure(column, weight=weight)

        self.search_entry = ctk.CTkEntry(
            self.filter_card,
            placeholder_text="Cari nama komoditas atau wilayah...",
            height=36,
            font=self.app.fonts.make("sans", 11),
        )
        self.search_entry.grid(row=0, column=0, padx=(12, 5), pady=12, sticky="ew")
        self.search_entry.bind("<Return>", lambda _event: self.search())

        self.category_var = ctk.StringVar(value="Semua kategori")
        self.category_menu = self._filter_menu(
            self.filter_card, self.category_var, ["Semua kategori"], self._category_changed, 118
        )
        self.category_menu.grid(row=0, column=1, padx=4, pady=12, sticky="ew")

        self.commodity_var = ctk.StringVar(value="Semua komoditas")
        self.commodity_menu = self._filter_menu(
            self.filter_card, self.commodity_var, ["Semua komoditas"], lambda _value: self.search(), 132
        )
        self.commodity_menu.grid(row=0, column=2, padx=4, pady=12, sticky="ew")

        self.region_var = ctk.StringVar(value="Semua wilayah")
        self.region_menu = self._filter_menu(
            self.filter_card, self.region_var, ["Semua wilayah"], lambda _value: self.search(), 124
        )
        self.region_menu.grid(row=0, column=3, padx=4, pady=12, sticky="ew")

        self.year_var = ctk.StringVar(value="Semua tahun")
        self.year_menu = self._filter_menu(
            self.filter_card, self.year_var, ["Semua tahun"], lambda _value: self.search(), 102
        )
        self.year_menu.grid(row=0, column=4, padx=4, pady=12, sticky="ew")

        make_button(
            self.filter_card, "Cari", self.search, self.app.fonts,
            width=70, height=36, corner_radius=10
        ).grid(row=0, column=5, sticky="ew", padx=(4, 12), pady=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=62)
        body.grid_columnconfigure(1, weight=38)
        body.grid_rowconfigure(0, weight=1)

        self.list_card = make_card(body)
        self.list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.list_card.grid_columnconfigure(0, weight=1)
        self.list_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.list_card, text="Data Produksi", font=self.app.fonts.make("poppins", 17, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 6))
        self.table = ctk.CTkScrollableFrame(
            self.list_card, fg_color="transparent", corner_radius=10
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 4))
        self.pager = ctk.CTkFrame(self.list_card, fg_color="transparent")
        self.pager.grid(row=2, column=0, sticky="ew", padx=14, pady=(4, 12))
        self.pager.grid_columnconfigure(1, weight=1)

        self.detail_card = make_card(body)
        self.detail_card.grid(row=0, column=1, sticky="nsew", padx=(0, 0))
        self.detail_card.grid_columnconfigure(0, weight=1)
        self.detail_card.grid_rowconfigure(0, weight=1)
        self.detail = ctk.CTkScrollableFrame(
            self.detail_card, fg_color="transparent", corner_radius=10
        )
        self.detail.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self._show_detail_empty()

    def _filter_menu(self, parent, variable, values, command, width):
        return ctk.CTkOptionMenu(
            parent,
            values=values,
            variable=variable,
            command=command,
            height=36,
            width=width,
            font=self.app.fonts.make("sans", 10),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )

    def _load_filters(self):
        try:
            self.commodities = self.app.produksi_service.semua_komoditas()
            self.regions = self.app.produksi_service.semua_wilayah()
            self.years = self.app.produksi_service.semua_tahun()
        except pymysql.MySQLError as error:
            self._show_db_error(error)
            return

        categories = sorted({commodity.kategori for commodity in self.commodities})
        self.category_menu.configure(values=["Semua kategori"] + categories)
        self.commodity_by_name = {commodity.nama: commodity for commodity in self.commodities}
        self.region_by_name = {region.nama: region for region in self.regions}
        self.region_menu.configure(values=["Semua wilayah"] + list(self.region_by_name))
        self.year_menu.configure(values=["Semua tahun"] + [str(year) for year in self.years])
        self._update_commodity_options()
        self.search()

    def _category_changed(self, _value):
        self._update_commodity_options()
        self.search()

    def _update_commodity_options(self):
        category = self.category_var.get()
        options = [
            commodity.nama for commodity in self.commodities
            if category == "Semua kategori" or commodity.kategori == category
        ]
        values = ["Semua komoditas"] + options
        self.commodity_menu.configure(values=values)
        if self.commodity_var.get() not in values:
            self.commodity_var.set("Semua komoditas")

    def search(self):
        category = self.category_var.get()
        commodity_name = self.commodity_var.get()
        region_name = self.region_var.get()
        year_value = self.year_var.get()
        commodity = self.commodity_by_name.get(commodity_name)
        region = self.region_by_name.get(region_name)
        try:
            self.items = self.app.produksi_service.cari(
                kata=self.search_entry.get().strip(),
                kategori=None if category == "Semua kategori" else category,
                komoditas_id=commodity.id if commodity else None,
                wilayah_id=region.id if region else None,
                tahun=int(year_value) if year_value != "Semua tahun" else None,
            )
        except pymysql.MySQLError as error:
            self._show_db_error(error)
            return
        self.page = 0
        self.selected = None
        self._render_rows()
        self._show_detail_empty()

    def _render_rows(self):
        for child in self.table.winfo_children():
            child.destroy()
        for child in self.pager.winfo_children():
            child.destroy()
        start = self.page * PAGE_SIZE
        visible = self.items[start:start + PAGE_SIZE]
        if not visible:
            ctk.CTkLabel(
                self.table,
                text="Tidak ada data yang cocok dengan pencarian/filter.",
                font=self.app.fonts.make("sans", 13),
                text_color=COLORS["muted"],
            ).pack(anchor="w", padx=10, pady=16)
        else:
            header = ctk.CTkFrame(self.table, fg_color=COLORS["blue_light"], corner_radius=8)
            header.pack(fill="x", padx=3, pady=(2, 6))
            columns = [
                ("Komoditas", 1.4), ("Wilayah", 1.2), ("Tahun", 0.6),
                ("Jumlah Asli", 0.8), ("Setara Ton", 0.7), ("Status", 0.7),
            ]
            for col, (title, weight) in enumerate(columns):
                header.grid_columnconfigure(
                    col,
                    weight=COLUMN_WEIGHTS[col],
                    minsize=COLUMN_MIN_WIDTHS[col]
                )
                ctk.CTkLabel(
                    header,
                    text=title,
                    font=self.app.fonts.make("sans", 10, "bold"),
                    text_color=COLORS["navy"],
                    anchor="center"
                ).grid(row=0, column=col, sticky="ew", padx=4, pady=9)
            for item in visible:
                self._add_row(item, columns)

        pages = max(1, (len(self.items) + PAGE_SIZE - 1) // PAGE_SIZE)
        shown = min(PAGE_SIZE, max(0, len(self.items) - start))
        self.summary_label.configure(
            text=(
                f"Provinsi Jawa Timur • Menampilkan {shown} data pada halaman "
                f"{self.page + 1} dari {pages} ({format_angka(len(self.items))} rekaman)"
            )
        )
        ctk.CTkLabel(
            self.pager, text=f"Halaman {self.page + 1} dari {pages} • {len(self.items)} data",
            font=self.app.fonts.make("sans", 11), text_color=COLORS["muted"]
        ).grid(row=0, column=1)
        make_button(
            self.pager, "Sebelumnya", self._previous, self.app.fonts,
            variant="secondary", width=104, height=32
        ).grid(row=0, column=0, sticky="w")
        make_button(
            self.pager, "Berikutnya", self._next, self.app.fonts,
            variant="secondary", width=104, height=32
        ).grid(row=0, column=2, sticky="e")

    def _add_row(self, item, columns):
        selected = self.selected is item
        row = ctk.CTkFrame(
            self.table,
            fg_color=COLORS["blue_light"] if selected else COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        row.pack(fill="x", padx=3, pady=2)
        values = [
            item.komoditas.nama,
            item.wilayah.nama,
            str(item.tahun),
            f"{format_angka(item.jumlah)} {item.komoditas.satuan()}",
            format_angka(item.jumlah_ton()),
            item.status.title(),
        ]
        for column, ((_, weight), value) in enumerate(zip(columns, values)):
            row.grid_columnconfigure(
                column,
                weight=COLUMN_WEIGHTS[column],
                minsize=COLUMN_MIN_WIDTHS[column]
            )
            if column == 5:
                status_colors = (
                    (COLORS["green"], COLORS["green_text"])
                    if item.status.casefold() == "tetap"
                    else (COLORS["yellow"], COLORS["yellow_text"])
                )
                label = ctk.CTkLabel(
                    row,
                    text=value,
                    font=self.app.fonts.make("sans", 9, "bold"),
                    text_color=status_colors[1],
                    fg_color=status_colors[0],
                    corner_radius=12,
                    height=24,
                    width=78,
                )
                label.grid(row=0, column=column, sticky="", padx=4, pady=5)
                label.bind(
                    "<Button-1>",
                    lambda _event, selected_item=item: self._select(selected_item),
                )
                continue
            label = ctk.CTkLabel(
                row,
                text=value,
                font=self.app.fonts.make("poppins" if column == 0 else "sans", 10),
                text_color=COLORS["text"],
                anchor="center",
            )
            label.grid(row=0, column=column, sticky="ew", padx=4, pady=9)
            label.bind("<Button-1>", lambda _event, selected_item=item: self._select(selected_item))
        row.bind("<Button-1>", lambda _event, selected_item=item: self._select(selected_item))

    def _previous(self):
        if self.page > 0:
            self.page -= 1
            self._render_rows()

    def _next(self):
        pages = max(1, (len(self.items) + PAGE_SIZE - 1) // PAGE_SIZE)
        if self.page + 1 < pages:
            self.page += 1
            self._render_rows()

    def _select(self, item):
        self.selected = item
        self._render_rows()
        self._render_detail(item)

    def _clear_detail(self):
        for child in self.detail.winfo_children():
            child.destroy()

    def _show_detail_empty(self):
        self._clear_detail()
        ctk.CTkLabel(
            self.detail, text="Pilih satu data produksi untuk melihat rinciannya.",
            font=self.app.fonts.make("poppins", 13), text_color=COLORS["muted"],
            wraplength=320, justify="left"
        ).pack(anchor="w", padx=12, pady=18)

    def _render_detail(self, item):
        self._clear_detail()
        title_row = ctk.CTkFrame(self.detail, fg_color="transparent")
        title_row.pack(fill="x", padx=8, pady=(8, 10))
        title_row.grid_columnconfigure(1, weight=1)
        image = self.app.image_store.get(item.komoditas.nama, (82, 72), radius=12)
        if image:
            self._detail_image = image
            ctk.CTkLabel(title_row, text="", image=image).grid(
                row=0, column=0, sticky="nw", padx=(0, 10)
            )
        ctk.CTkLabel(
            title_row,
            text=f"{item.komoditas.nama} — {item.wilayah.nama} ({item.tahun})",
            font=self.app.fonts.make("sans", 15, "bold"),
            text_color=COLORS["navy"],
            wraplength=250,
            justify="left",
        ).grid(row=0, column=1, sticky="ew")

        metric_row = ctk.CTkFrame(self.detail, fg_color="transparent")
        metric_row.pack(fill="x", padx=6, pady=(0, 8))
        metric_row.grid_columnconfigure((0, 1), weight=1)
        for column, (label, value) in enumerate((
            ("Jumlah Asli", f"{format_angka(item.jumlah)} {item.komoditas.satuan()}"),
            ("Setara Ton", f"{format_angka(item.jumlah_ton())} ton"),
        )):
            metric = make_card(
                metric_row,
                fg_color=COLORS["background"],
                border_width=0,
                corner_radius=10,
            )
            metric.grid(row=0, column=column, padx=3, sticky="ew")
            ctk.CTkLabel(
                metric, text=label, font=self.app.fonts.make("sans", 10),
                text_color=COLORS["muted"], anchor="w"
            ).pack(anchor="w", padx=10, pady=(8, 2))
            ctk.CTkLabel(
                metric, text=value, font=self.app.fonts.make("sans", 11, "bold"),
                text_color=COLORS["navy"], anchor="w", wraplength=150
            ).pack(anchor="w", padx=10, pady=(0, 8))

        status_color = (
            (COLORS["green"], COLORS["green_text"])
            if item.status.casefold() == "tetap"
            else (COLORS["yellow"], COLORS["yellow_text"])
        )
        status = ctk.CTkFrame(
            self.detail, fg_color=status_color[0], corner_radius=12
        )
        status.pack(anchor="w", padx=10, pady=(0, 8))
        ctk.CTkLabel(
            status, text=item.status.title(), font=self.app.fonts.make("sans", 10, "bold"),
            text_color=status_color[1]
        ).pack(padx=12, pady=4)

        ctk.CTkLabel(
            self.detail, text="Riwayat Produksi 2022–2025",
            font=self.app.fonts.make("sans", 13, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).pack(anchor="w", padx=10, pady=(4, 4))
        try:
            history = self.app.produksi_service.riwayat(item)
        except pymysql.MySQLError as error:
            messagebox.showerror("Gagal memuat riwayat", str(error), parent=self)
            history = []
        history_table = ctk.CTkFrame(self.detail, fg_color="transparent")
        history_table.pack(fill="x", padx=8)
        for column, title in enumerate(("Tahun", "Setara Ton", "Status")):
            history_table.grid_columnconfigure(column, weight=1)
            ctk.CTkLabel(
                history_table, text=title, font=self.app.fonts.make("sans", 9, "bold"),
                text_color=COLORS["muted"], anchor="w"
            ).grid(row=0, column=column, sticky="ew", padx=4, pady=(0, 3))
        for row, record in enumerate(history, start=1):
            ctk.CTkLabel(
                history_table, text=str(record.tahun),
                font=self.app.fonts.make("sans", 10, "bold"),
                text_color=COLORS["text"], anchor="w"
            ).grid(row=row, column=0, sticky="ew", padx=4, pady=2)
            ctk.CTkLabel(
                history_table, text=format_angka(record.jumlah_ton()),
                font=self.app.fonts.make("sans", 10),
                text_color=COLORS["text"], anchor="w"
            ).grid(row=row, column=1, sticky="ew", padx=4, pady=2)
            ctk.CTkLabel(
                history_table, text=record.status.title(),
                font=self.app.fonts.make("sans", 10),
                text_color=COLORS["text"], anchor="w"
            ).grid(row=row, column=2, sticky="ew", padx=4, pady=2)

        ctk.CTkLabel(
            self.detail, text="Nama Koleksi", font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).pack(anchor="w", padx=10, pady=(8, 4))
        self.collection_entry = ctk.CTkEntry(
            self.detail, height=34, font=self.app.fonts.make("sans", 11)
        )
        self.collection_entry.pack(fill="x", padx=8, pady=(0, 6))
        self.collection_entry.insert(0, "Favorit")

        ctk.CTkLabel(
            self.detail, text="Catatan Pribadi", font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).pack(anchor="w", padx=10, pady=(4, 4))
        note = ctk.CTkTextbox(
            self.detail, height=62, corner_radius=10, font=self.app.fonts.make("sans", 11)
        )
        note.pack(fill="x", padx=8, pady=(0, 8))
        self.note_entry = note
        make_button(
            self.detail, "+ Simpan ke Koleksi", lambda: self._save(item),
            self.app.fonts, fg_color=COLORS["blue"], hover_color=COLORS["navy_hover"],
            height=36
        ).pack(fill="x", padx=8, pady=(0, 16))

    def _save(self, item):
        note = self.note_entry.get("1.0", "end").strip()
        collection = self.collection_entry.get().strip()
        try:
            self.app.simpanan_service.tambah(
                self.user.id, item.id, collection, note
            )
        except pymysql.MySQLError as error:
            messagebox.showerror("Gagal menyimpan", str(error), parent=self)
            return
        messagebox.showinfo("Tersimpan", "Data produksi berhasil disimpan.", parent=self)

    def _show_db_error(self, error):
        messagebox.showerror(
            "Database MINOTABE",
            f"Tidak dapat memuat data produksi.\n\n{error}",
            parent=self,
        )