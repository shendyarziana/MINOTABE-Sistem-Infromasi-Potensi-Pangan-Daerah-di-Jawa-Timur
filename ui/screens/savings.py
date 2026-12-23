from tkinter import messagebox

import customtkinter as ctk
import pymysql

from ..components import add_page_heading, make_button, make_card
from ..theme import COLORS
from utils import format_angka


class SavingsPage(ctk.CTkFrame):
    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.user = user
        self.items = []
        self.selected = None
        self.collection_var = ctk.StringVar(value="Semua Koleksi")
        self.search_var = ctk.StringVar()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build()
        self._load()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        add_page_heading(
            header,
            "Simpanan & Koleksi Pribadi",
            "Kelola data produksi pangan tersimpan dan catatan perencanaan SPPG.",
            self.app.fonts,
        )

        filters = make_card(self)
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        filters.grid_columnconfigure(0, weight=1)
        self.collection_tabs = ctk.CTkScrollableFrame(
            filters,
            orientation="horizontal",
            height=52,
            fg_color="transparent",
            scrollbar_button_color=COLORS["blue_light"],
            scrollbar_button_hover_color="#DBEAFE",
        )
        self.collection_tabs.grid(row=0, column=0, sticky="ew", padx=(10, 4), pady=8)
        self.search_entry = ctk.CTkEntry(
            filters,
            textvariable=self.search_var,
            placeholder_text="Cari di simpanan...",
            height=36,
            width=190,
            font=self.app.fonts.make("sans", 11),
        )
        self.search_entry.grid(row=0, column=1, padx=5, pady=12)
        self.search_entry.bind("<Return>", lambda _event: self._render_items())
        make_button(
            filters, "Cari", self._render_items, self.app.fonts, width=64, height=36
        ).grid(row=0, column=2, padx=(4, 12), pady=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=62)
        body.grid_columnconfigure(1, weight=38)
        body.grid_rowconfigure(0, weight=1)

        self.list_card = make_card(body)
        self.list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.list_card.grid_columnconfigure(0, weight=1)
        self.list_card.grid_rowconfigure(1, weight=1)
        heading = ctk.CTkFrame(self.list_card, fg_color="transparent")
        heading.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 8))
        heading.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            heading, text="Koleksi Saya", font=self.app.fonts.make("poppins", 17, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).grid(row=0, column=0, sticky="w")
        self.count_label = ctk.CTkLabel(
            heading, text="Menampilkan 0 dari 0", font=self.app.fonts.make("sans", 11),
            text_color=COLORS["muted"]
        )
        self.count_label.grid(row=0, column=1, sticky="e")
        self.list_frame = ctk.CTkScrollableFrame(self.list_card, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        self.detail_card = make_card(body)
        self.detail_card.grid(row=0, column=1, sticky="nsew")
        self.detail_card.grid_columnconfigure(0, weight=1)
        self._build_editor_empty()

    def _load(self):
        try:
            self.items = self.app.simpanan_service.milik(self.user.id)
        except pymysql.MySQLError as error:
            self._database_error(error)
            return
        collections = sorted({item.koleksi for item in self.items})
        if self.collection_var.get() != "Semua Koleksi" and self.collection_var.get() not in collections:
            self.collection_var.set("Semua Koleksi")
        self._render_collection_tabs(collections)
        self._render_items()

    def _render_collection_tabs(self, collections=None):
        if collections is None:
            collections = sorted({item.koleksi for item in self.items})
        for child in self.collection_tabs.winfo_children():
            child.destroy()
        tabs = [("Semua Koleksi", f"Semua Koleksi ({len(self.items)})")]
        tabs.extend((name, name) for name in collections)
        for collection, label in tabs:
            active = self.collection_var.get() == collection
            ctk.CTkButton(
                self.collection_tabs,
                text=label,
                command=lambda selected=collection: self._select_collection(selected),
                height=32,
                width=max(112, min(200, 8 * len(label) + 22)),
                corner_radius=18,
                font=self.app.fonts.make("sans", 10, "bold"),
                fg_color=COLORS["navy"] if active else COLORS["background"],
                hover_color=COLORS["navy_hover"] if active else "#E2E8F0",
                text_color=COLORS["surface"] if active else COLORS["navy"],
            ).pack(side="left", padx=3, pady=(2, 4))

    def _select_collection(self, collection):
        self.collection_var.set(collection)
        self._render_collection_tabs()
        self._render_items()

    def _filtered_items(self):
        collection = self.collection_var.get()
        query = self.search_var.get().strip().casefold()
        filtered = self.items
        if collection != "Semua Koleksi":
            filtered = [item for item in filtered if item.koleksi == collection]
        if query:
            filtered = [
                item for item in filtered
                if query in item.produksi.komoditas.nama.casefold()
                or query in item.produksi.wilayah.nama.casefold()
                or query in item.koleksi.casefold()
                or query in item.catatan.casefold()
            ]
        return filtered

    def _render_items(self):
        for child in self.list_frame.winfo_children():
            child.destroy()
        filtered = self._filtered_items()
        self.count_label.configure(text=f"Menampilkan {len(filtered)} dari {len(self.items)}")
        if self.selected not in filtered:
            self.selected = filtered[0] if filtered else None
        if not filtered:
            ctk.CTkLabel(
                self.list_frame,
                text="Belum ada simpanan yang cocok. Simpan data dari halaman Data & Pencarian.",
                font=self.app.fonts.make("sans", 13),
                text_color=COLORS["muted"],
                wraplength=560,
                justify="left",
            ).pack(anchor="w", padx=10, pady=18)
            self._build_editor_empty()
            return

        for item in filtered:
            self._add_item_card(item)
        self._build_editor(self.selected)

    def _add_item_card(self, item):
        production = item.produksi
        selected = self.selected is item
        card = ctk.CTkFrame(
            self.list_frame,
            fg_color=COLORS["blue_light"] if selected else COLORS["background"],
            corner_radius=12,
            border_width=1 if selected else 0,
            border_color=COLORS["blue"] if selected else COLORS["background"],
        )
        card.pack(fill="x", padx=3, pady=5)
        card.grid_columnconfigure(0, weight=1)
        heading = ctk.CTkFrame(card, fg_color="transparent")
        heading.pack(fill="x", padx=14, pady=(10, 2))
        heading.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            heading,
            text=f"{production.komoditas.nama} — {production.wilayah.nama} ({production.tahun})",
            font=self.app.fonts.make("sans", 12, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
            wraplength=410,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkLabel(
            heading,
            text=item.koleksi,
            font=self.app.fonts.make("sans", 9, "bold"),
            text_color=COLORS["blue"],
            fg_color="#DBEAFE",
            corner_radius=12,
            height=24,
            width=max(80, min(150, len(item.koleksi) * 7 + 20)),
        ).grid(row=0, column=1, sticky="e")
        ctk.CTkLabel(
            card,
            text=(
                f"{production.wilayah.nama} • {production.tahun} • "
                f"{format_angka(production.jumlah_ton())} ton"
            ),
            font=self.app.fonts.make("sans", 10),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=2)
        if item.catatan:
            ctk.CTkLabel(
                card, text=item.catatan, font=self.app.fonts.make("sans", 10),
                text_color=COLORS["text"], anchor="w", wraplength=570, justify="left"
            ).pack(fill="x", padx=14, pady=(3, 11))
        else:
            ctk.CTkLabel(
                card, text="Belum ada catatan", font=self.app.fonts.make("sans", 10),
                text_color=COLORS["muted"], anchor="w"
            ).pack(fill="x", padx=14, pady=(3, 11))
        card.bind("<Button-1>", lambda _event, selected_item=item: self._select(selected_item))
        for child in card.winfo_children():
            child.bind("<Button-1>", lambda _event, selected_item=item: self._select(selected_item))

    def _select(self, item):
        self.selected = item
        self._render_items()

    def _build_editor_empty(self):
        for child in self.detail_card.winfo_children():
            child.destroy()
        self.editor_frame = ctk.CTkScrollableFrame(
            self.detail_card, fg_color="transparent"
        )
        self.editor_frame.pack(fill="both", expand=True, padx=4, pady=4)
        ctk.CTkLabel(
            self.editor_frame, text="Edit & Kelola Simpanan",
            font=self.app.fonts.make("poppins", 16, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(
            self.editor_frame, text="Pilih simpanan untuk mengubah koleksi atau catatannya.",
            font=self.app.fonts.make("sans", 12), text_color=COLORS["muted"],
            wraplength=380, justify="left"
        ).pack(anchor="w", padx=18, pady=(4, 18))

    def _build_editor(self, item):
        for child in self.detail_card.winfo_children():
            child.destroy()
        self.editor_frame = ctk.CTkScrollableFrame(
            self.detail_card, fg_color="transparent"
        )
        self.editor_frame.pack(fill="both", expand=True, padx=4, pady=4)
        ctk.CTkLabel(
            self.editor_frame, text="Edit & Kelola Simpanan",
            font=self.app.fonts.make("poppins", 16, "bold"),
            text_color=COLORS["navy"], anchor="w"
        ).pack(fill="x", padx=18, pady=(16, 10))
        production = item.produksi
        ctk.CTkLabel(
            self.editor_frame,
            text=f"{production.komoditas.nama} — {production.wilayah.nama} ({production.tahun})",
            font=self.app.fonts.make("poppins", 13, "bold"),
            text_color=COLORS["navy"],
            fg_color=COLORS["blue_light"],
            corner_radius=10,
            wraplength=380,
            justify="left",
        ).pack(fill="x", padx=14, pady=(0, 6), ipady=10)
        ctk.CTkLabel(
            self.editor_frame,
            text=f"{format_angka(production.jumlah_ton())} ton • {item.koleksi}",
            font=self.app.fonts.make("sans", 11),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 18))

        ctk.CTkLabel(
            self.editor_frame, text="Nama Koleksi", font=self.app.fonts.make("poppins", 12, "bold"),
            text_color=COLORS["text"], anchor="w"
        ).pack(fill="x", padx=18, pady=(0, 5))
        self.collection_entry = ctk.CTkEntry(
            self.editor_frame, height=40, font=self.app.fonts.make("sans", 12)
        )
        self.collection_entry.pack(fill="x", padx=18, pady=(0, 14))
        self.collection_entry.insert(0, item.koleksi)

        ctk.CTkLabel(
            self.editor_frame, text="Catatan Pribadi",
            font=self.app.fonts.make("poppins", 12, "bold"), text_color=COLORS["text"], anchor="w"
        ).pack(fill="x", padx=18, pady=(0, 5))
        self.note_entry = ctk.CTkTextbox(
            self.editor_frame, height=110, corner_radius=10, font=self.app.fonts.make("sans", 12)
        )
        self.note_entry.pack(fill="x", padx=18, pady=(0, 18))
        self.note_entry.insert("1.0", item.catatan or "")

        make_button(
            self.editor_frame, "Simpan Perubahan", self._save_changes,
            self.app.fonts
        ).pack(fill="x", padx=18, pady=(0, 9))
        make_button(
            self.editor_frame, "Hapus dari Simpanan", self._delete,
            self.app.fonts, variant="danger"
        ).pack(fill="x", padx=18, pady=(0, 18))

    def _save_changes(self):
        if self.selected is None:
            return
        self.selected.ubah(
            self.collection_entry.get(),
            self.note_entry.get("1.0", "end"),
        )
        try:
            self.app.simpanan_service.perbarui(self.selected, self.user.id)
        except ValueError as error:
            messagebox.showerror("Perubahan gagal", str(error), parent=self)
            return
        except pymysql.MySQLError as error:
            self._database_error(error)
            return
        messagebox.showinfo("Tersimpan", "Simpanan berhasil diperbarui.", parent=self)
        self._load()

    def _delete(self):
        if self.selected is None:
            return
        if not messagebox.askyesno(
            "Hapus simpanan",
            "Hapus data ini dari simpanan pengguna?",
            parent=self,
        ):
            return
        try:
            self.app.simpanan_service.hapus(self.selected, self.user.id)
        except pymysql.MySQLError as error:
            self._database_error(error)
            return
        self.selected = None
        messagebox.showinfo("Terhapus", "Data berhasil dihapus dari simpanan.", parent=self)
        self._load()

    def _database_error(self, error):
        messagebox.showerror(
            "Database MINOTABE",
            f"Tidak dapat memproses simpanan.\n\n{error}",
            parent=self,
        )
