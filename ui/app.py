from tkinter import messagebox

import customtkinter as ctk

from services import (
    HargaService,
    LokasiSppgService,
    ProduksiService,
    SimpananService,
    UserService,
)
from utils import Database

from .screens.auth import AuthScreen
from .screens.comparison import ComparisonPage
from .screens.dashboard import DashboardPage
from .screens.data_search import DataSearchPage
from .screens.location import LocationPage
from .screens.price_trend import PriceTrendPage
from .screens.savings import SavingsPage
from .theme import COLORS, CommodityImageStore, FontManager, load_ctk_image, project_path


class MinotabeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MINOTABE — Informasi Potensi Pangan Daerah")
        self.geometry("1280x720")
        self.minsize(1080, 640)
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=COLORS["background"])

        self.fonts = FontManager(self)
        self.image_store = CommodityImageStore()
        self.db = Database()
        self.user_service = UserService(self.db)
        self.produksi_service = ProduksiService(self.db)
        self.simpanan_service = SimpananService(self.db)
        self.lokasi_service = LokasiSppgService(self.db)
        self.harga_service = HargaService(self.db)
        self.current_user = None
        self.current_view = None
        self._logo = load_ctk_image(
            project_path("assets", "images", "gambar_UI", "logo minotabe.png"),
            (42, 42),
        )
        self.show_auth()
        self.after(350, self._show_font_notice)

    def _show_font_notice(self):
        if self.fonts.missing:
            missing = "\n".join(f"• {name}" for name in self.fonts.missing)
            messagebox.showwarning(
                "Font MINOTABE belum terpasang",
                "Font berikut belum ditemukan di Windows:\n\n"
                f"{missing}\n\n"
                "Tampilan memakai Arial sebagai pengganti sementara. "
                "Pasang font tersebut lalu jalankan ulang untuk mendapatkan "
                "tampilan sesuai rancangan.",
                parent=self,
            )

    def _replace_view(self, view):
        if self.current_view is not None:
            self.current_view.destroy()
        self.current_view = view
        self.current_view.pack(fill="both", expand=True)

    def show_auth(self, register=False):
        self.current_user = None
        self._replace_view(AuthScreen(self, self, register=register))

    def start_session(self, user):
        self.current_user = user
        self._replace_view(Workspace(self, user))

    def logout(self):
        self.current_user = None
        self.show_auth(register=False)


class Workspace(ctk.CTkFrame):
    PAGES = {
        "dashboard": DashboardPage,
        "data": DataSearchPage,
        "comparison": ComparisonPage,
        "price_trend": PriceTrendPage,
        "savings": SavingsPage,
        "location": LocationPage,
    }

    NAV_ITEMS = [
        ("dashboard", "Dashboard Produksi"),
        ("data", "Data & Pencarian"),
        ("comparison", "Perbandingan Wilayah"),
        ("price_trend", "Tren Harga Produsen"),
        ("savings", "Simpanan Saya"),
        ("location", "Pendataan Lokasi"),
    ]

    def __init__(self, master, user):
        super().__init__(master, fg_color=COLORS["background"], corner_radius=0)
        self.app = master
        self.user = user
        self.active_page = None
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_content()
        self.show_page("dashboard")

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self,
            width=230,
            fg_color=COLORS["surface"],
            corner_radius=0,
            border_width=1,
            border_color=COLORS["border"],
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(7, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, padx=20, pady=(24, 28), sticky="ew")
        if self.app._logo:
            ctk.CTkLabel(brand, text="", image=self.app._logo).pack(side="left", padx=(0, 9))
        ctk.CTkLabel(
            brand,
            text="MINOTABE",
            font=self.app.fonts.make("poppins", 19, "bold"),
            text_color=COLORS["navy"],
        ).pack(side="left")

        self.nav_buttons = {}
        for row, (key, label) in enumerate(self.NAV_ITEMS, start=1):
            button = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=40,
                corner_radius=20,
                font=self.app.fonts.make("poppins", 13, "bold"),
                command=lambda page=key: self.show_page(page),
            )
            button.grid(row=row, column=0, padx=14, pady=5, sticky="ew")
            self.nav_buttons[key] = button

        ctk.CTkButton(
            sidebar,
            text="→  Keluar",
            command=self._logout,
            anchor="w",
            height=40,
            corner_radius=10,
            fg_color="transparent",
            hover_color=COLORS["red"],
            text_color=COLORS["muted"],
            font=self.app.fonts.make("sans", 13, "bold"),
        ).grid(row=8, column=0, padx=14, pady=(0, 16), sticky="ew")

    def _build_content(self):
        self.content = ctk.CTkFrame(self, fg_color=COLORS["background"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=24, pady=20)
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text=f"Pengguna aktif  •  {self.user.nama}",
            font=self.app.fonts.make("poppins", 13, "bold"),
            text_color=COLORS["navy"],
            anchor="e",
        ).grid(row=0, column=1, sticky="e")
        ctk.CTkLabel(
            header,
            text=self.user.email,
            font=self.app.fonts.make("sans", 12),
            text_color=COLORS["muted"],
        ).grid(row=1, column=1, sticky="e")

        self.page_host = ctk.CTkFrame(self.content, fg_color="transparent")
        self.page_host.grid(row=1, column=0, sticky="nsew")
        self.page_host.grid_rowconfigure(0, weight=1)
        self.page_host.grid_columnconfigure(0, weight=1)

    def show_page(self, page_key):
        page_class = self.PAGES[page_key]
        for key, button in self.nav_buttons.items():
            active = key == page_key
            button.configure(
                fg_color=COLORS["navy"] if active else "transparent",
                hover_color=COLORS["navy_hover"] if active else COLORS["blue_light"],
                text_color="white" if active else COLORS["muted"],
            )
        for child in self.page_host.winfo_children():
            child.destroy()
        page = page_class(self.page_host, self.app, self, self.user)
        page.grid(row=0, column=0, sticky="nsew")
        self.active_page = page

    def _logout(self):
        if messagebox.askyesno("Keluar", "Akhiri sesi MINOTABE sekarang?", parent=self):
            self.app.logout()
