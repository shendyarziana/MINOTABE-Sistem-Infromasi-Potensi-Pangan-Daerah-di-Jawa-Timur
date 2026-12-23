from tkinter import messagebox

import customtkinter as ctk
import pymysql

from ..components import make_button, make_card
from ..theme import COLORS, load_ctk_image, project_path


class AuthScreen(ctk.CTkFrame):
    def __init__(self, master, app, register=False):
        super().__init__(master, fg_color=COLORS["background"])
        self.app = app
        self.register = register
        self._images = []
        self._food_art_images = {}
        self._food_art_sizes = {}
        self._login_background_image = None
        self._login_background_size = None
        if register:
            self.grid_columnconfigure(0, weight=1)
            self.grid_rowconfigure(0, weight=1)
            self._build_register_screen()
        else:
            self.grid_columnconfigure((0, 1), weight=1, uniform="auth")
            self.grid_rowconfigure(0, weight=1)
            self._build_left()
            self._build_right()

    def _build_left(self):
        left = ctk.CTkFrame(self, fg_color="#E8F1FA", corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew")
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(4, weight=1)

        self._login_art_label = ctk.CTkLabel(
            left, text="", fg_color="transparent"
        )
        self._login_art_label.place(relx=0.5, rely=1, anchor="s")
        left.bind("<Configure>", lambda _event: self._resize_login_art(left), add="+")

        logo = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "logo minotabe.png"),
            (42, 42),
        )
        brand = ctk.CTkFrame(left, fg_color=COLORS["surface"], corner_radius=28)
        brand.grid(row=0, column=0, sticky="w", padx=40, pady=(28, 0))
        if logo:
            self._images.append(logo)
            ctk.CTkLabel(brand, text="", image=logo).pack(
                side="left", padx=(8, 8), pady=6
            )
        ctk.CTkLabel(
            brand,
            text="MINOTABE",
            font=self.app.fonts.make("sans", 19, "bold"),
            text_color=COLORS["navy"],
        ).pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            left,
            text="Informasi Potensi\nPangan Daerah",
            font=self.app.fonts.make("display", 34, "bold"),
            text_color=COLORS["navy"],
            justify="left",
            wraplength=500,
        ).grid(row=1, column=0, sticky="w", padx=40, pady=(44, 8))
        ctk.CTkLabel(
            left,
            text="Sistem Informasi Perencanaan Kebutuhan\nBahan Pangan SPPG Jawa Timur",
            font=self.app.fonts.make("sans", 15, "bold"),
            text_color="#50627A",
            justify="left",
        ).grid(row=2, column=0, sticky="w", padx=40)

        stats = ctk.CTkFrame(left, fg_color="transparent")
        stats.grid(row=3, column=0, sticky="nw", padx=40, pady=(26, 12))
        stat_cards = []
        for column in range(2):
            stat_card = make_card(stats, corner_radius=12, width=160, height=104)
            stat_card.grid(row=0, column=column, padx=(0, 12), sticky="nsew")
            stat_card.grid_propagate(False)
            stat_cards.append(stat_card)
        self.region_count = ctk.CTkLabel(
            stat_cards[0], text="—", font=self.app.fonts.make("display", 28, "bold"),
            text_color="#B45309", anchor="w"
        )
        self.region_count.pack(anchor="w", padx=16, pady=(13, 0))
        ctk.CTkLabel(
            stat_cards[0], text="Wilayah", font=self.app.fonts.make("sans", 13),
            text_color=COLORS["muted"], anchor="w"
        ).pack(anchor="w", padx=16)
        self.commodity_count = ctk.CTkLabel(
            stat_cards[1], text="—", font=self.app.fonts.make("display", 28, "bold"),
            text_color=COLORS["blue"], anchor="w"
        )
        self.commodity_count.pack(anchor="w", padx=16, pady=(13, 0))
        ctk.CTkLabel(
            stat_cards[1], text="Komoditas", font=self.app.fonts.make("sans", 13),
            text_color=COLORS["muted"], anchor="w"
        ).pack(anchor="w", padx=16)
        self.region_stat = self.region_count
        self.commodity_stat = self.commodity_count
        self._load_stats()

    def _resize_login_art(self, parent):
        width, height = parent.winfo_width(), parent.winfo_height()
        if width < 2 or height < 2:
            return
        art_height = max(1, min(int(height * 0.52), int(width * 9 / 16)))
        art_width = max(1, min(width, int(art_height * 16 / 9)))
        size = (art_width, art_height)
        if self._food_art_sizes.get("login") == size:
            return
        image = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "buah buahan transparan.png"),
            size,
            mode="contain",
        )
        if image:
            self._food_art_images["login"] = image
            self._food_art_sizes["login"] = size
            self._login_art_label.configure(image=image)

    def _load_stats(self):
        try:
            regions = [
                area for area in self.app.produksi_service.semua_wilayah()
                if area.tipe != "provinsi"
            ]
            commodities = self.app.produksi_service.semua_komoditas()
        except pymysql.MySQLError:
            self.region_stat.configure(text="—")
            self.commodity_stat.configure(text="—")
            return
        self.region_stat.configure(text=str(len(regions)))
        self.commodity_stat.configure(text=str(len(commodities)))

    def _build_right(self):
        right = ctk.CTkFrame(self, fg_color="#F4F7FB", corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self._login_background_label = ctk.CTkLabel(
            right, text="", fg_color="transparent"
        )
        self._login_background_label.place(relx=0.5, rely=0.5, anchor="center")
        right.bind(
            "<Configure>",
            lambda _event: self._resize_login_background(right),
            add="+",
        )
        self.after_idle(lambda: self._resize_login_background(right))

        card = make_card(
            right,
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
            width=430,
            height=460,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.grid_propagate(False)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Selamat Datang,\npetugas SPPG",
            font=self.app.fonts.make("sans", 24, "bold"),
            text_color=COLORS["navy"],
            justify="center",
            wraplength=360,
        ).grid(row=0, column=0, sticky="ew", padx=30, pady=(28, 6))
        ctk.CTkLabel(
            card,
            text="Masuk menggunakan email SPPG yang terdaftar",
            font=self.app.fonts.make("sans", 12),
            text_color=COLORS["muted"],
            wraplength=350,
            justify="center",
        ).grid(row=1, column=0, sticky="ew", padx=30, pady=(0, 18))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.grid(row=2, column=0, sticky="ew", padx=30)
        form.grid_columnconfigure(0, weight=1)
        self.name_entry = None
        self.confirm_entry = None
        self.email_entry = self._add_field(form, 0, "Email SPPG", "nama@sppg.go.id")
        self.password_entry, self.password_toggle = self._add_password(
            form, 1, "Kata Sandi", "Kata sandi"
        )

        action = make_button(
            card,
            "Masuk",
            self._submit_login,
            self.app.fonts,
            height=40,
            corner_radius=18,
        )
        action.grid(row=3, column=0, sticky="ew", padx=30, pady=(12, 14))

        footer = ctk.CTkLabel(
            card,
            text="Belum punya akun? Daftar akun SPPG",
            font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["blue"],
            cursor="hand2",
        )
        footer.grid(row=4, column=0, pady=(0, 22))
        footer.bind("<Button-1>", lambda _event: self.app.show_auth(register=True))

    def _resize_login_background(self, parent):
        width, height = parent.winfo_width(), parent.winfo_height()
        if width < 2 or height < 2:
            return
        size = (int(width * 1.15), int(height * 1.15))
        if self._login_background_size == size:
            return
        image = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "background belakang login.png"),
            size,
            mode="cover",
        )
        if image:
            self._login_background_image = image
            self._login_background_size = size
            self._login_background_label.configure(image=image)

    def _build_register_screen(self):
        self.configure(fg_color="#F4F7FB")
        self._register_art_label = ctk.CTkLabel(
            self, text="", fg_color="transparent"
        )
        self._register_art_label.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.bind("<Configure>", lambda _event: self._resize_register_art(), add="+")
        self.after_idle(self._resize_register_art)

        logo = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "logo minotabe.png"),
            (48, 48),
        )
        if logo:
            self._images.append(logo)
            brand = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=24)
            brand.place(x=28, y=20)
            ctk.CTkLabel(brand, text="", image=logo).pack(
                side="left", padx=(6, 8), pady=5
            )
            ctk.CTkLabel(
                brand, text="MINOTABE", font=self.app.fonts.make("sans", 16, "bold"),
                text_color=COLORS["navy"]
            ).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            self,
            text="Pendaftaran Petugas SPPG",
            font=self.app.fonts.make("sans", 26, "bold"),
            text_color=COLORS["navy"],
        ).place(relx=0.5, y=25, anchor="n")
        ctk.CTkLabel(
            self,
            text="Bergabung untuk mengakses pemetaan potensi produksi pangan Jawa Timur",
            font=self.app.fonts.make("sans", 13),
            text_color=COLORS["navy"],
        ).place(relx=0.5, y=64, anchor="n")

        card = make_card(
            self,
            corner_radius=16,
            border_width=1,
            border_color="#93C5FD",
            width=420,
            height=530,
        )
        card.place(relx=0.5, rely=0.57, anchor="center")
        card.grid_propagate(False)
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card, text="Buat Akun Baru", font=self.app.fonts.make("sans", 17, "bold"),
            text_color=COLORS["navy"]
        ).grid(row=0, column=0, pady=(14, 2))
        ctk.CTkLabel(
            card, text="Lengkapi data petugas SPPG untuk mendaftar",
            font=self.app.fonts.make("sans", 11), text_color=COLORS["muted"]
        ).grid(row=1, column=0, pady=(0, 8))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.grid(row=2, column=0, sticky="ew", padx=30)
        form.grid_columnconfigure(0, weight=1)
        self.name_entry = self._add_field(form, 0, "Nama Lengkap", "Nama petugas SPPG")
        self.email_entry = self._add_field(form, 1, "Email SPPG", "nama@sppg.go.id")
        ctk.CTkLabel(
            form, text="Wajib menggunakan email resmi SPPG",
            font=self.app.fonts.make("sans", 10), text_color=COLORS["muted"]
        ).grid(row=4, column=0, sticky="w", pady=(0, 3))
        self.password_entry, self.password_toggle = self._add_password(
            form, 3, "Kata Sandi", "Kata sandi"
        )
        ctk.CTkLabel(
            form, text="Minimal 6 karakter", font=self.app.fonts.make("sans", 10),
            text_color=COLORS["muted"]
        ).grid(row=8, column=0, sticky="w", pady=(0, 3))
        self.confirm_entry, self.confirm_toggle = self._add_password(
            form, 5, "Konfirmasi Kata Sandi", "Ulangi kata sandi"
        )

        make_button(
            card, "Daftar Akun", self._submit_register, self.app.fonts, height=38,
            corner_radius=18
        ).grid(row=3, column=0, sticky="ew", padx=30, pady=(6, 4))
        footer = ctk.CTkLabel(
            card,
            text="Sudah punya akun? Masuk",
            font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["blue"],
            cursor="hand2",
        )
        footer.grid(row=4, column=0, pady=(0, 12))
        footer.bind("<Button-1>", lambda _event: self.app.show_auth(register=False))

    def _resize_register_art(self):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 2 or height < 2:
            return
        size = (width, height)
        if self._food_art_sizes.get("register") == size:
            return
        image = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "buah buahan transparan.png"),
            size,
            mode="contain",
        )
        if image:
            self._food_art_images["register"] = image
            self._food_art_sizes["register"] = size
            self._register_art_label.configure(image=image)

    def _add_field(self, parent, row, label, placeholder):
        ctk.CTkLabel(
            parent,
            text=label,
            font=self.app.fonts.make("sans", 12, "bold"),
            text_color=COLORS["text"],
        ).grid(row=row * 2, column=0, sticky="w", pady=(0, 5))
        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=38,
            corner_radius=18,
            border_color=COLORS["border"],
            font=self.app.fonts.make("sans", 12),
        )
        entry.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 7))
        return entry

    def _add_password(self, parent, row, label, placeholder):
        ctk.CTkLabel(
            parent,
            text=label,
            font=self.app.fonts.make("sans", 12, "bold"),
            text_color=COLORS["text"],
        ).grid(row=row * 2, column=0, sticky="w", pady=(0, 5))
        line = ctk.CTkFrame(parent, fg_color="transparent")
        line.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 7))
        line.grid_columnconfigure(0, weight=1)
        entry = ctk.CTkEntry(
            line,
            placeholder_text=placeholder,
            show="*",
            height=38,
            corner_radius=18,
            border_color=COLORS["border"],
            font=self.app.fonts.make("sans", 12),
        )
        entry.grid(row=0, column=0, sticky="ew")
        toggle = ctk.CTkButton(
            line,
            text="Lihat",
            width=48,
            height=34,
            corner_radius=17,
            fg_color=COLORS["blue_light"],
            hover_color="#D8E8FA",
            text_color=COLORS["navy"],
            command=lambda: self._toggle_password(entry, toggle),
        )
        toggle.grid(row=0, column=1, padx=(6, 0))
        return entry, toggle

    @staticmethod
    def _toggle_password(entry, button):
        visible = entry.cget("show") == ""
        entry.configure(show="*" if visible else "")
        button.configure(text="Lihat" if visible else "Sembunyi")

    def _submit_login(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        if not email or not password:
            messagebox.showwarning("Input belum lengkap", "Masukkan email dan kata sandi.")
            return
        try:
            user = self.app.user_service.login(email, password)
        except pymysql.MySQLError as error:
            messagebox.showerror("Database tidak tersedia", str(error), parent=self)
            return
        if user is None:
            messagebox.showerror(
                "Gagal masuk", "Email atau kata sandi tidak sesuai.", parent=self
            )
            return
        self.app.start_session(user)

    def _submit_register(self):
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        confirmation = self.confirm_entry.get()
        try:
            self.app.user_service.daftar(name, email, password, confirmation)
        except ValueError as error:
            messagebox.showerror("Pendaftaran gagal", str(error), parent=self)
            return
        except pymysql.MySQLError as error:
            messagebox.showerror("Database tidak tersedia", str(error), parent=self)
            return
        messagebox.showinfo(
            "Pendaftaran berhasil", "Akun berhasil dibuat. Silakan masuk.", parent=self
        )
        self.app.show_auth(register=False)
