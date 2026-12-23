import math
import queue
import threading

from tkinter import messagebox

import customtkinter as ctk
import pymysql
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from PIL import Image, ImageTk
from tkintermapview import TkinterMapView

from ..components import make_button, make_card
from ..theme import COLORS, project_path
from services.routing_service import OsrmRoutingService, RoutingError
from utils import format_angka
from utils.region_map import (
    DECLINE_COLOR,
    GROWTH_COLOR,
    MILD_DECLINE_COLOR,
    NEUTRAL_COLOR,
    NO_DATA_COLOR,
    get_region_rings,
    load_region_boundaries,
    production_change_percent,
    region_label_position,
    trend_color,
)


def _production_trend_segments(positions, values):
    segments = []
    for index in range(len(values) - 1):
        start_value = values[index]
        end_value = values[index + 1]
        if start_value is None or end_value is None:
            continue
        if end_value > start_value:
            color = COLORS["green_text"]
        elif end_value < start_value:
            color = COLORS["red_text"]
        else:
            color = COLORS["muted"]
        segments.append(
            (
                (positions[index], start_value),
                (positions[index + 1], end_value),
                color,
            )
        )
    return segments


def _label_text_color(fill_color):
    red, green, blue = (
        int(fill_color[index:index + 2], 16) for index in (1, 3, 5)
    )
    brightness = (0.299 * red + 0.587 * green + 0.114 * blue) / 255
    return "#FFFFFF" if brightness < 0.5 else COLORS["text"]


def _rank_route_distances(targets, distances):
    ranked = [{**target, **distance} for target, distance in zip(targets, distances)]
    return sorted(
        ranked,
        key=lambda item: (
            item["distance_m"] is None,
            item["distance_m"] if item["distance_m"] is not None else float("inf"),
            item["name"].casefold(),
        ),
    )


class ComparisonPage(ctk.CTkFrame):
    ROUTE_COLORS = ("#2563EB", "#9333EA", "#EA580C", "#0891B2", "#BE123C")
    WINNER_COLOR = "#FACC15"
    WINNER_OUTLINE_COLOR = "#A16207"

    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.user = user
        self.commodities = []
        self.regions = []
        self.years = []
        self.commodity_by_label = {}
        self.selected_region_ids = set()
        self.selected_years = set()
        self.year_buttons = {}
        self._chart_canvases = []
        self._routing_service = OsrmRoutingService()
        self._routing_results = queue.Queue()
        self._routing_poll_after = None
        self._routing_pending = 0
        self._map_generation = 0
        self._route_selection_generation = 0
        self._active_map_widget = None
        self._route_origin = None
        self._route_status_label = None
        self._route_note_label = None
        self._route_rows_frame = None
        self._destination_markers = {}
        self._region_polygon_items = {}
        self._nearest_region_id = None
        self._map_fit_after = None
        self.commodity_var = ctk.StringVar(value="Memuat komoditas…")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build()
        self._load_options()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            header,
            text="Perbandingan Produksi Antarwilayah",
            font=self.app.fonts.make("sans", 22, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Bandingkan potensi komoditas pada beberapa kabupaten/kota dan tahun.",
            font=self.app.fonts.make("sans", 11),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 10))

        selectors = make_card(self)
        selectors.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        selectors.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            selectors, text="Pilih Komoditas",
            font=self.app.fonts.make("sans", 11, "bold"), text_color=COLORS["muted"]
        ).grid(row=0, column=0, sticky="w", padx=(18, 12), pady=(14, 8))
        self.commodity_menu = ctk.CTkOptionMenu(
            selectors,
            values=["Memuat komoditas…"],
            variable=self.commodity_var,
            height=36,
            font=self.app.fonts.make("sans", 11, "bold"),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )
        self.commodity_menu.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(12, 8))

        ctk.CTkLabel(
            selectors, text="Pilih Wilayah (Multi-pilih)",
            font=self.app.fonts.make("sans", 11, "bold"), text_color=COLORS["muted"]
        ).grid(row=1, column=0, sticky="w", padx=(18, 12), pady=8)
        self.region_chips = ctk.CTkScrollableFrame(
            selectors,
            orientation="horizontal",
            height=40,
            fg_color="transparent",
            scrollbar_button_color=COLORS["blue_light"],
            scrollbar_button_hover_color="#DBEAFE",
        )
        self.region_chips.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=4)
        self.region_add_button = make_button(
            selectors, "+ Tambah Wilayah", self._open_region_picker,
            self.app.fonts, variant="secondary", width=132, height=34
        )
        self.region_add_button.grid(row=1, column=2, padx=(0, 16), pady=6)

        ctk.CTkLabel(
            selectors, text="Pilih Tahun",
            font=self.app.fonts.make("sans", 11, "bold"), text_color=COLORS["muted"]
        ).grid(row=2, column=0, sticky="w", padx=(18, 12), pady=(8, 14))
        self.year_chips = ctk.CTkFrame(selectors, fg_color="transparent")
        self.year_chips.grid(row=2, column=1, sticky="w", padx=(0, 8), pady=(6, 12))
        make_button(
            selectors, "Tampilkan Perbandingan", self._compare, self.app.fonts,
            width=190, height=36
        ).grid(row=2, column=2, padx=(0, 16), pady=(6, 12))

        self.result_card = make_card(self)
        self.result_card.grid(row=2, column=0, sticky="nsew")
        self.result_card.grid_columnconfigure(0, weight=1)
        self.result_card.grid_rowconfigure(1, weight=1)
        self.result_heading = ctk.CTkLabel(
            self.result_card, text="Hasil Perbandingan",
            font=self.app.fonts.make("poppins", 16, "bold"),
            text_color=COLORS["navy"], anchor="w"
        )
        self.result_heading.grid(row=0, column=0, sticky="w", padx=18, pady=(14, 8))
        self.results = ctk.CTkScrollableFrame(self.result_card, fg_color="transparent")
        self.results.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self._empty_result("Pilih komoditas, wilayah, dan tahun untuk melihat hasil.")

    def _render_region_chips(self):
        for child in self.region_chips.winfo_children():
            child.destroy()
        chosen = [region for region in self.regions if region.id in self.selected_region_ids]
        if not chosen:
            ctk.CTkLabel(
                self.region_chips, text="Belum ada wilayah dipilih",
                font=self.app.fonts.make("sans", 10), text_color=COLORS["muted"]
            ).pack(side="left", padx=6, pady=5)
        for region in chosen:
            ctk.CTkButton(
                self.region_chips,
                text=f"{region.nama}  ×",
                command=lambda region_id=region.id: self._remove_region(region_id),
                height=28,
                corner_radius=14,
                font=self.app.fonts.make("sans", 10, "bold"),
                fg_color=COLORS["blue_light"],
                hover_color="#DBEAFE",
                text_color=COLORS["blue"],
            ).pack(side="left", padx=3, pady=3)

    def _remove_region(self, region_id):
        self.selected_region_ids.discard(region_id)
        self._render_region_chips()

    def _render_year_buttons(self):
        for child in self.year_chips.winfo_children():
            child.destroy()
        self.year_buttons.clear()
        for year in sorted(self.years):
            selected = year in self.selected_years
            button = ctk.CTkButton(
                self.year_chips,
                text=f"{'✓ ' if selected else ''}{year}",
                command=lambda selected_year=year: self._toggle_year(selected_year),
                height=30,
                corner_radius=16,
                font=self.app.fonts.make("sans", 10, "bold"),
                fg_color=COLORS["blue"] if selected else COLORS["blue_light"],
                hover_color=COLORS["navy_hover"] if selected else "#DBEAFE",
                text_color=COLORS["surface"] if selected else COLORS["blue"],
                width=74,
            )
            button.pack(side="left", padx=(0, 6))
            self.year_buttons[year] = button

    def _toggle_year(self, year):
        if year in self.selected_years:
            self.selected_years.remove(year)
        else:
            self.selected_years.add(year)
        self._render_year_buttons()

    def _load_options(self):
        try:
            self.commodities = self.app.produksi_service.semua_komoditas()
            self.regions = [
                region for region in self.app.produksi_service.semua_wilayah()
                if region.tipe != "provinsi"
            ]
            self.years = self.app.produksi_service.semua_tahun()
        except pymysql.MySQLError as error:
            self._database_error(error)
            return

        labels = [
            f"{commodity.nama} ({commodity.kategori})"
            for commodity in self.commodities
        ]
        self.commodity_by_label = dict(zip(labels, self.commodities))
        self.commodity_menu.configure(values=labels or ["Tidak ada komoditas"])
        if labels:
            self.commodity_var.set(labels[0])
        self.selected_years = set(sorted(self.years)[-4:])
        self._render_region_chips()
        self._render_year_buttons()

    def _open_region_picker(self):
        options = {region.id: region.nama for region in self.regions}
        self._open_picker(
            "Pilih kabupaten/kota",
            options,
            self.selected_region_ids,
            self._set_regions,
        )

    def _open_picker(self, title, options, selected, on_save):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("440x560")
        dialog.minsize(360, 420)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            dialog, text=title, font=self.app.fonts.make("poppins", 17, "bold"),
            text_color=COLORS["navy"]
        ).grid(row=0, column=0, sticky="w", padx=18, pady=16)
        list_frame = ctk.CTkScrollableFrame(dialog, fg_color=COLORS["surface"])
        list_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 12))
        state = {}
        for row, (identifier, label) in enumerate(options.items()):
            variable = ctk.BooleanVar(value=identifier in selected)
            state[identifier] = variable
            ctk.CTkCheckBox(
                list_frame,
                text=label,
                variable=variable,
                font=self.app.fonts.make("sans", 12),
                text_color=COLORS["text"],
                checkbox_width=20,
                checkbox_height=20,
            ).grid(row=row, column=0, sticky="w", padx=10, pady=6)

        actions = ctk.CTkFrame(dialog, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 14))
        actions.grid_columnconfigure((0, 1), weight=1)

        def save():
            on_save({identifier for identifier, variable in state.items() if variable.get()})
            dialog.destroy()

        make_button(
            actions, "Batal", dialog.destroy, self.app.fonts, variant="secondary"
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        make_button(actions, "Terapkan", save, self.app.fonts).grid(
            row=0, column=1, padx=(5, 0), sticky="ew"
        )

    def _set_regions(self, identifiers):
        self.selected_region_ids = identifiers
        self._render_region_chips()

    def _set_years(self, years):
        self.selected_years = years
        self._render_year_buttons()

    def _compare(self):
        if not self.selected_region_ids:
            messagebox.showwarning("Pilihan belum lengkap", "Pilih minimal satu wilayah.", parent=self)
            return
        if not self.selected_years:
            messagebox.showwarning("Pilihan belum lengkap", "Pilih minimal satu tahun.", parent=self)
            return
        commodity = self.commodity_by_label.get(self.commodity_var.get())
        if commodity is None:
            messagebox.showwarning("Komoditas tidak tersedia", "Pilih komoditas yang tersedia.", parent=self)
            return
        try:
            result = self.app.produksi_service.bandingkan(
                commodity.id,
                sorted(self.selected_region_ids),
                sorted(self.selected_years),
            )
        except pymysql.MySQLError as error:
            self._database_error(error)
            return
        if result is None or not result.ada_data():
            self._empty_result("Tidak ada data untuk kombinasi komoditas, wilayah, dan tahun ini.")
            return
        self._render_result(result)

    def _render_result(self, result):
        self._clear_results()
        self.result_heading.configure(
            text=f"Hasil Perbandingan: {result.komoditas.nama} (Setara ton)"
        )
        years = result.tahun
        self._render_table(result, years)
        self._render_charts(result, years)
        self._render_map(result, years)

    def _render_charts(self, result, years):
        self._chart_canvases.clear()
        positions = list(range(len(years)))
        for comparison_row in result.baris:
            card = ctk.CTkFrame(
                self.results,
                fg_color=COLORS["surface"],
                corner_radius=12,
                border_width=1,
                border_color=COLORS["border"],
            )
            card.pack(fill="x", padx=4, pady=(0, 10))
            ctk.CTkLabel(
                card,
                text=f"{comparison_row.wilayah.nama} — {result.komoditas.nama}",
                font=self.app.fonts.make("sans", 13, "bold"),
                text_color=COLORS["navy"],
                anchor="w",
            ).pack(fill="x", padx=14, pady=(10, 0))

            figure = Figure(figsize=(9, 2.8), dpi=100, facecolor=COLORS["surface"])
            axis = figure.add_subplot(111)
            productions = [comparison_row.nilai(year) for year in years]
            values = [
                production.jumlah_ton() if production is not None else None
                for production in productions
            ]
            for start, end, color in _production_trend_segments(positions, values):
                axis.plot(
                    [start[0], end[0]],
                    [start[1], end[1]],
                    color=color,
                    linewidth=2.5,
                    solid_capstyle="round",
                    zorder=2,
                )
            valid_points = [
                (position, value)
                for position, value in zip(positions, values)
                if value is not None
            ]
            if valid_points:
                point_positions, point_values = zip(*valid_points)
                axis.scatter(
                    point_positions,
                    point_values,
                    s=38,
                    color=COLORS["navy"],
                    edgecolors=COLORS["surface"],
                    linewidths=1.2,
                    zorder=3,
                )
            for position, value in valid_points:
                axis.annotate(
                    format_angka(value),
                    (position, value),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    color=COLORS["text"],
                )
            axis.set_xticks(positions)
            axis.set_xticklabels([str(year) for year in years])
            axis.set_ylabel("Produksi (ton)")
            axis.set_title("Produksi per tahun", loc="left", fontsize=10)
            axis.legend(
                handles=[
                    Line2D([0], [0], color=COLORS["green_text"], lw=2.5, label="Naik"),
                    Line2D([0], [0], color=COLORS["red_text"], lw=2.5, label="Turun"),
                    Line2D([0], [0], color=COLORS["muted"], lw=2.5, label="Tetap"),
                ],
                loc="best",
                frameon=False,
                ncol=3,
                fontsize=8,
            )
            axis.set_axisbelow(True)
            axis.grid(axis="y", color=COLORS["border"], linewidth=0.6, alpha=0.8)
            axis.spines["top"].set_visible(False)
            axis.spines["right"].set_visible(False)
            axis.spines["left"].set_color(COLORS["border"])
            axis.spines["bottom"].set_color(COLORS["border"])
            axis.tick_params(colors=COLORS["muted"], labelsize=9)
            axis.margins(x=0.08, y=0.18)
            axis.set_ylim(bottom=0)
            figure.tight_layout()
            canvas = FigureCanvasTkAgg(figure, master=card)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="x", padx=8, pady=(0, 8))
            self._chart_canvases.append(canvas)

    def _render_map(self, result, years):
        self._cancel_map_fit()
        self._map_generation += 1
        map_generation = self._map_generation
        self._active_map_widget = None
        self._destination_markers = {}
        self._region_polygon_items = {}
        self._nearest_region_id = None
        self._map_fit_after = None
        self._pending_route_target = None
        self._route_targets = []
        self._missing_route_coordinates = []
        card = make_card(self.results)
        card.pack(fill="x", padx=4, pady=(0, 12))
        ctk.CTkLabel(
            card,
            text="Peta Tren Produksi Wilayah",
            font=self.app.fonts.make("poppins", 15, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 4))

        legend = ctk.CTkFrame(card, fg_color="transparent")
        legend.pack(fill="x", padx=14, pady=(0, 8))
        for label, color in (
            ("Turun ≥15%", DECLINE_COLOR),
            ("Turun ringan", MILD_DECLINE_COLOR),
            ("0% (netral)", NEUTRAL_COLOR),
            ("Naik ≥15%", GROWTH_COLOR),
            ("Data tidak cukup", NO_DATA_COLOR),
            ("Lokasi SPPG saya", COLORS["blue"]),
            ("★ Wilayah terdekat", self.WINNER_COLOR),
        ):
            item = ctk.CTkFrame(legend, fg_color="transparent")
            item.pack(side="left", padx=(0, 12))
            ctk.CTkFrame(item, width=14, height=14, fg_color=color).pack(
                side="left", padx=(0, 4)
            )
            ctk.CTkLabel(
                item,
                text=label,
                font=self.app.fonts.make("sans", 9),
                text_color=COLORS["muted"],
            ).pack(side="left")

        boundary_path = project_path(
            "assets", "maps", "geoBoundaries-IDN-ADM2_simplified.geojson"
        )
        try:
            boundaries = load_region_boundaries(str(boundary_path))
        except (OSError, ValueError) as error:
            ctk.CTkLabel(
                card,
                text=f"Data batas wilayah peta tidak dapat dibaca: {error}",
                font=self.app.fonts.make("sans", 11),
                text_color=COLORS["red_text"],
                wraplength=850,
                anchor="w",
            ).pack(fill="x", padx=16, pady=10)
            return

        mapped = []
        missing_boundaries = []
        latitudes = []
        longitudes = []
        for comparison_row in result.baris:
            rings = get_region_rings(
                boundaries,
                comparison_row.wilayah.nama,
                comparison_row.wilayah.tipe,
            )
            if not rings:
                missing_boundaries.append(comparison_row.wilayah.nama)
                continue
            first = comparison_row.nilai(years[0]) if len(years) > 1 else None
            last = comparison_row.nilai(years[-1]) if len(years) > 1 else None
            initial = first.jumlah_ton() if first is not None else None
            final = last.jumlah_ton() if last is not None else None
            color = trend_color(production_change_percent(initial, final))
            mapped.append((comparison_row, rings, color))
            for ring in rings:
                latitudes.extend(point[0] for point in ring)
                longitudes.extend(point[1] for point in ring)

        if not mapped:
            message = "Batas peta tidak ditemukan untuk wilayah terpilih."
            if missing_boundaries:
                message += " Wilayah: " + ", ".join(missing_boundaries)
            ctk.CTkLabel(
                card,
                text=message,
                font=self.app.fonts.make("sans", 11),
                text_color=COLORS["muted"],
                wraplength=850,
                anchor="w",
            ).pack(fill="x", padx=16, pady=10)
            return

        map_widget = TkinterMapView(
            card,
            height=420,
            corner_radius=8,
            max_zoom=16,
            user_agent="MINOTABE/1.0 (desktop data visualization)",
        )
        self._active_map_widget = map_widget
        map_widget.pack(fill="x", padx=12, pady=(0, 8))
        map_widget.set_tile_server(
            "https://tile.openstreetmap.de/{z}/{x}/{y}.png",
            max_zoom=16,
        )
        label_icon = ImageTk.PhotoImage(
            Image.new("RGBA", (1, 1), (0, 0, 0, 0)),
            master=map_widget,
        )
        for comparison_row, rings, color in mapped:
            for ring in rings:
                polygon = map_widget.set_polygon(
                    ring,
                    fill_color=color,
                    outline_color=COLORS["surface"],
                    border_width=2,
                    name=comparison_row.wilayah.nama,
                )
                self._region_polygon_items.setdefault(
                    comparison_row.wilayah.id, []
                ).append(polygon)
                map_widget.canvas.itemconfigure(
                    polygon.canvas_polygon,
                    stipple="",
                )
            label_position = region_label_position(rings)
            if label_position is not None:
                map_widget.set_marker(
                    *label_position,
                    text=comparison_row.wilayah.nama,
                    text_color=_label_text_color(color),
                    font=("Segoe UI", 10, "bold"),
                    icon=label_icon,
                )

        route_panel = ctk.CTkFrame(
            card,
            fg_color=COLORS["surface"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        route_panel.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        route_panel.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(
            route_panel,
            text="Urutan Jarak Jalan Terdekat",
            font=self.app.fonts.make("poppins", 14, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=5, sticky="ew", padx=12, pady=(10, 2))
        ctk.CTkLabel(
            route_panel,
            text="Dari lokasi SPPG ke titik koordinat acuan setiap wilayah yang dibandingkan.",
            font=self.app.fonts.make("sans", 10),
            text_color=COLORS["muted"],
            anchor="w",
        ).grid(row=1, column=0, columnspan=5, sticky="ew", padx=12, pady=(0, 4))

        self._route_status_label = ctk.CTkLabel(
            route_panel,
            text="",
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["blue"],
            anchor="w",
            wraplength=900,
        )
        self._route_status_label.grid(
            row=2, column=0, columnspan=5, sticky="ew", padx=12, pady=(0, 4)
        )
        self._route_note_label = ctk.CTkLabel(
            route_panel,
            text=(
                "OSRM menghitung rute jalan dan dapat menyesuaikan titik tujuan ke jalan terdekat. "
                "Waktu merupakan estimasi, bukan lalu lintas langsung. "
                "Koordinat dikirim ke layanan OSRM online."
            ),
            font=self.app.fonts.make("sans", 9),
            text_color=COLORS["muted"],
            anchor="w",
            wraplength=900,
        )
        self._route_note_label.grid(
            row=3, column=0, columnspan=5, sticky="ew", padx=12, pady=(0, 8)
        )

        route_table = ctk.CTkFrame(route_panel, fg_color="transparent")
        route_table.grid(row=4, column=0, columnspan=5, sticky="ew", padx=8, pady=(0, 10))
        route_table.grid_columnconfigure(0, weight=0, minsize=56)
        route_table.grid_columnconfigure(1, weight=1, minsize=220)
        route_table.grid_columnconfigure(2, weight=0, minsize=150)
        route_table.grid_columnconfigure(3, weight=0, minsize=150)
        route_table.grid_columnconfigure(4, weight=0, minsize=105)
        for column, heading in enumerate(
            ("Urutan", "Nama Wilayah", "Jarak Jalan", "Estimasi Waktu", "Aksi")
        ):
            ctk.CTkLabel(
                route_table,
                text=heading,
                font=self.app.fonts.make("sans", 10, "bold"),
                text_color=COLORS["navy"],
                fg_color=COLORS["blue_light"],
                corner_radius=5,
                anchor="w" if column == 1 else "center",
            ).grid(row=0, column=column, sticky="ew", padx=2, pady=2, ipady=7)
        self._route_rows_frame = route_table

        try:
            own_location = self.app.lokasi_service.milik(self.user.id)
        except pymysql.MySQLError as error:
            messagebox.showwarning(
                "Lokasi SPPG",
                f"Lokasi akun ini tidak dapat dimuat pada peta.\n\n{error}",
                parent=self,
            )
            own_location = None
        if own_location is not None:
            self._route_origin = (own_location.latitude, own_location.longitude)
            latitudes.append(own_location.latitude)
            longitudes.append(own_location.longitude)
            map_widget.set_marker(
                own_location.latitude,
                own_location.longitude,
                text=own_location.nama_sppg or "Lokasi SPPG saya",
                marker_color_circle=COLORS["blue"],
                marker_color_outside=COLORS["navy"],
            )
        else:
            self._route_origin = None

        top_left = (max(latitudes), min(longitudes))
        bottom_right = (min(latitudes), max(longitudes))

        def fit_selected_regions():
            self._map_fit_after = None
            if map_generation != self._map_generation or not map_widget.winfo_exists():
                return
            map_widget.set_zoom(6)
            map_widget.set_position(
                (top_left[0] + bottom_right[0]) / 2,
                (top_left[1] + bottom_right[1]) / 2,
            )
            map_widget.fit_bounding_box(top_left, bottom_right)

        attribution = (
            "Tile OpenStreetMap.de · Data peta © OpenStreetMap contributors · "
            "Batas wilayah geoBoundaries, BPS, WFP, dan OCHA ROAP "
            "(CC BY 3.0 IGO) · Perutean jalan: OSRM"
        )
        if missing_boundaries:
            attribution += " · Batas tidak tersedia: " + ", ".join(missing_boundaries)
        ctk.CTkLabel(
            card,
            text=attribution,
            font=self.app.fonts.make("sans", 9),
            text_color=COLORS["muted"],
            wraplength=900,
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 10))
        self._map_fit_after = self.after(250, fit_selected_regions)

        if self._route_origin is None:
            self._set_route_status(
                "Simpan lokasi SPPG terlebih dahulu melalui menu Pendataan Lokasi.",
                is_error=True,
            )
            self._render_route_rows(
                [],
                [
                    {"name": row.wilayah.nama, "reason": "Lokasi SPPG belum tersimpan"}
                    for row in result.baris
                ],
            )
            return

        try:
            coordinates_by_id = self.app.produksi_service.koordinat_wilayah(
                [row.wilayah.id for row in result.baris]
            )
        except pymysql.MySQLError as error:
            self._set_route_status(
                "Koordinat wilayah tidak dapat dimuat. Pastikan kolom latitude dan "
                f"longitude sudah ditambahkan dan diisi pada tabel wilayah. ({error})",
                is_error=True,
            )
            self._render_route_rows(
                [],
                [
                    {"name": row.wilayah.nama, "reason": "Koordinat belum tersedia"}
                    for row in result.baris
                ],
            )
            return

        targets = []
        missing_coordinates = []
        for comparison_row in result.baris:
            coordinates = coordinates_by_id.get(comparison_row.wilayah.id)
            if not self._valid_coordinates(coordinates):
                missing_coordinates.append({
                    "name": comparison_row.wilayah.nama,
                    "reason": "Koordinat belum tersedia",
                })
                continue
            latitude, longitude = (float(value) for value in coordinates)
            targets.append({
                "id": comparison_row.wilayah.id,
                "name": comparison_row.wilayah.nama,
                "latitude": latitude,
                "longitude": longitude,
            })

        self._missing_route_coordinates = missing_coordinates
        if missing_coordinates:
            names = ", ".join(item["name"] for item in missing_coordinates)
            self._set_route_note(
                "Koordinat belum tersedia untuk: "
                + names
                + ". Koordinat yang tersedia dikirim ke layanan OSRM online."
            )

        if not targets:
            self._set_route_status(
                "Tidak ada koordinat tujuan yang dapat dihitung. Periksa data latitude/longitude.",
                is_error=True,
            )
            self._render_route_rows([], missing_coordinates)
            return

        self._route_targets = targets
        self._set_route_status("Menghitung jarak jalan melalui OSRM…")
        self._render_route_rows(
            [],
            missing_coordinates,
            loading_targets=targets,
        )
        origin = self._route_origin
        destinations = [
            (target["latitude"], target["longitude"])
            for target in targets
        ]
        self._start_routing_task(
            "distances",
            map_generation,
            None,
            lambda: self._routing_service.jarak_ke_banyak(origin, destinations),
        )

    @staticmethod
    def _valid_coordinates(coordinates):
        if not isinstance(coordinates, (tuple, list)) or len(coordinates) != 2:
            return False
        try:
            latitude, longitude = (float(value) for value in coordinates)
        except (TypeError, ValueError):
            return False
        return (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        )

    def _start_routing_task(self, kind, map_generation, selection_generation, operation):
        self._routing_pending += 1

        def run():
            try:
                result = operation()
            except RoutingError as error:
                self._routing_results.put(
                    (kind, map_generation, selection_generation, None, str(error))
                )
            else:
                self._routing_results.put(
                    (kind, map_generation, selection_generation, result, None)
                )

        threading.Thread(target=run, daemon=True).start()
        if self._routing_poll_after is None:
            self._routing_poll_after = self.after(100, self._poll_routing_results)

    def _poll_routing_results(self):
        self._routing_poll_after = None
        while True:
            try:
                kind, map_generation, selection_generation, result, error = (
                    self._routing_results.get_nowait()
                )
            except queue.Empty:
                break

            self._routing_pending -= 1
            if map_generation != self._map_generation:
                continue
            if kind == "route" and selection_generation != self._route_selection_generation:
                continue
            if error is not None:
                if kind == "distances":
                    unavailable = [
                        {"name": target["name"], "reason": "Jarak tidak tersedia"}
                        for target in self._route_targets
                    ]
                    self._render_route_rows(
                        [],
                        unavailable + self._missing_route_coordinates,
                    )
                self._set_route_status(
                    f"Perhitungan rute gagal: {error}",
                    is_error=True,
                )
            elif kind == "distances":
                self._show_route_distances(result, map_generation)
            else:
                self._draw_route(result)

        if self._routing_pending:
            if self._routing_poll_after is None:
                self._routing_poll_after = self.after(100, self._poll_routing_results)

    def _show_route_distances(self, distances, map_generation):
        if len(distances) != len(self._route_targets):
            self._render_route_rows(
                [],
                [
                    {"name": target["name"], "reason": "Jarak tidak tersedia"}
                    for target in self._route_targets
                ] + self._missing_route_coordinates,
            )
            self._set_route_status(
                "Jumlah hasil OSRM tidak sesuai dengan jumlah wilayah.",
                is_error=True,
            )
            return

        ranked = _rank_route_distances(self._route_targets, distances)
        self._render_route_rows(
            ranked,
            self._missing_route_coordinates,
        )
        available = next(
            (item for item in ranked if item["distance_m"] is not None),
            None,
        )
        self._update_destination_markers(
            ranked,
            available["id"] if available is not None else None,
        )
        if available is None:
            self._set_route_status(
                "Tidak ada rute jalan yang tersedia untuk wilayah terpilih.",
                is_error=True,
            )
            return

        self._set_route_status(
            f"{len(ranked)} wilayah diurutkan dari jarak jalan terdekat."
        )
        self._request_route(available, map_generation)

    def _render_route_rows(self, ranked, unavailable, loading_targets=None):
        for child in self._route_rows_frame.winfo_children():
            if int(child.grid_info().get("row", 0)) > 0:
                child.destroy()

        row_number = 1
        available_rank = 1
        for item in ranked:
            distance_available = item.get("distance_m") is not None
            display_rank = str(available_rank) if distance_available else "—"
            is_nearest = distance_available and available_rank == 1
            if distance_available:
                available_rank += 1
            color = self.ROUTE_COLORS[(row_number - 1) % len(self.ROUTE_COLORS)]
            item["route_color"] = color
            self._add_route_row(
                row_number,
                display_rank,
                f"★ {item['name']}" if is_nearest else item["name"],
                self._format_route_distance(item.get("distance_m")),
                self._format_route_duration(item.get("duration_s")),
                item,
                color,
                is_nearest,
            )
            row_number += 1

        for item in unavailable:
            self._add_route_row(
                row_number,
                "—",
                item["name"],
                item.get("reason", "Rute tidak tersedia"),
                "—",
                None,
                COLORS["muted"],
            )
            row_number += 1

        if loading_targets:
            for item in loading_targets:
                self._add_route_row(
                    row_number,
                    "…",
                    item["name"],
                    "Menghitung…",
                    "—",
                    None,
                    COLORS["muted"],
                )
                row_number += 1

    def _add_route_row(
        self, row, rank, name, distance, duration, route_target, route_color,
        is_nearest=False,
    ):
        background = (
            "#FEF3C7"
            if is_nearest
            else "#F7F9FC" if row % 2 == 0 else COLORS["surface"]
        )
        ctk.CTkLabel(
            self._route_rows_frame,
            text=rank,
            font=self.app.fonts.make("sans", 11, "bold"),
            text_color=(
                self.WINNER_OUTLINE_COLOR
                if is_nearest
                else COLORS["surface"] if route_target else COLORS["muted"]
            ),
            fg_color=(
                self.WINNER_COLOR
                if is_nearest
                else route_color if route_target else background
            ),
            corner_radius=14,
            width=28,
        ).grid(row=row, column=0, sticky="ew", padx=3, pady=3, ipady=5)
        ctk.CTkLabel(
            self._route_rows_frame,
            text=name,
            font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["text"],
            fg_color=background,
            corner_radius=5,
            anchor="w",
        ).grid(row=row, column=1, sticky="ew", padx=3, pady=3, ipady=5)
        ctk.CTkLabel(
            self._route_rows_frame,
            text=distance,
            font=self.app.fonts.make("sans", 11, "bold"),
            text_color=COLORS["navy"],
            fg_color=background,
            corner_radius=5,
        ).grid(row=row, column=2, sticky="ew", padx=3, pady=3, ipady=5)
        ctk.CTkLabel(
            self._route_rows_frame,
            text=duration,
            font=self.app.fonts.make("sans", 10),
            text_color=COLORS["muted"],
            fg_color=background,
            corner_radius=5,
        ).grid(row=row, column=3, sticky="ew", padx=3, pady=3, ipady=5)
        button = ctk.CTkButton(
            self._route_rows_frame,
            text="Tampilkan Rute",
            command=(
                lambda target=route_target: self._request_route(
                    target, self._map_generation
                )
            ) if route_target else None,
            state="normal" if route_target else "disabled",
            width=96,
            height=28,
            corner_radius=8,
            font=self.app.fonts.make("sans", 9, "bold"),
            fg_color=COLORS["blue_light"],
            hover_color="#DBEAFE",
            text_color=COLORS["blue"] if route_target else COLORS["muted"],
        )
        button.grid(row=row, column=4, sticky="ew", padx=3, pady=3)

    def _update_destination_markers(self, ranked, nearest_region_id):
        map_widget = self._active_map_widget
        if map_widget is None or not map_widget.winfo_exists():
            return

        for marker in self._destination_markers.values():
            map_widget.delete(marker)
        self._destination_markers.clear()
        self._nearest_region_id = nearest_region_id

        for item in ranked:
            is_nearest = item["id"] == nearest_region_id
            self._destination_markers[item["id"]] = map_widget.set_marker(
                item["latitude"],
                item["longitude"],
                text=(
                    f"★ TERDEKAT · {item['name']}"
                    if is_nearest
                    else item["name"]
                ),
                text_color=(
                    self.WINNER_OUTLINE_COLOR if is_nearest else COLORS["navy"]
                ),
                marker_color_circle=(
                    self.WINNER_COLOR if is_nearest else COLORS["blue"]
                ),
                marker_color_outside=(
                    self.WINNER_OUTLINE_COLOR if is_nearest else COLORS["navy"]
                ),
                font=("Segoe UI", 9, "bold"),
            )

        for region_id, polygons in self._region_polygon_items.items():
            is_nearest = region_id == nearest_region_id
            for polygon in polygons:
                if polygon.canvas_polygon is not None:
                    map_widget.canvas.itemconfigure(
                        polygon.canvas_polygon,
                        outline=(
                            self.WINNER_COLOR if is_nearest else COLORS["surface"]
                        ),
                        width=5 if is_nearest else 2,
                    )

    @staticmethod
    def _format_route_distance(distance_m):
        if distance_m is None:
            return "Rute tidak tersedia"
        distance_km = distance_m / 1000
        return f"{distance_km:.1f}".replace(".", ",") + " km"

    @staticmethod
    def _format_route_duration(duration_s):
        if duration_s is None:
            return "—"
        total_minutes = math.ceil(duration_s / 60)
        hours, minutes = divmod(total_minutes, 60)
        if hours:
            return f"{hours} j {minutes} m"
        return f"{minutes} m"

    def _request_route(self, target, map_generation):
        if map_generation != self._map_generation or self._route_origin is None:
            return
        self._route_selection_generation += 1
        selection_generation = self._route_selection_generation
        origin = self._route_origin
        self._set_route_status(f"Memuat rute ke {target['name']}…")
        self._start_routing_task(
            "route",
            map_generation,
            selection_generation,
            lambda: self._routing_service.rute(
                origin,
                (target["latitude"], target["longitude"]),
            ),
        )
        self._pending_route_target = target

    def _draw_route(self, route):
        map_widget = self._active_map_widget
        target = self._pending_route_target
        if map_widget is None or not map_widget.winfo_exists():
            return

        self._cancel_map_fit()
        map_widget.delete_all_path()
        map_widget.set_path(
            route["positions"],
            color=target["route_color"],
            width=6,
        )
        destination_latitude, destination_longitude = route["positions"][-1]
        destination_marker = self._destination_markers.get(target["id"])
        if destination_marker is not None:
            destination_marker.set_position(
                destination_latitude,
                destination_longitude,
            )
        positions = route["positions"]
        top_left = (
            max(position[0] for position in positions),
            min(position[1] for position in positions),
        )
        bottom_right = (
            min(position[0] for position in positions),
            max(position[1] for position in positions),
        )
        map_widget.fit_bounding_box(top_left, bottom_right)
        distance = self._format_route_distance(route["distance_m"])
        duration = self._format_route_duration(route["duration_s"])
        self._set_route_status(
            f"Rute ditampilkan: {target['name']} — {distance}, estimasi {duration}."
        )

    def _set_route_status(self, text, is_error=False):
        if self._route_status_label is not None:
            self._route_status_label.configure(
                text=text,
                text_color=COLORS["red_text"] if is_error else COLORS["blue"],
            )

    def _set_route_note(self, text):
        if self._route_note_label is not None:
            self._route_note_label.configure(text=text)

    def _cancel_map_fit(self):
        if self._map_fit_after is not None:
            self.after_cancel(self._map_fit_after)
            self._map_fit_after = None

    def _render_table(self, result, years):
        headers = ["Kabupaten/Kota"] + [str(year) for year in years] + ["Selisih Tren"]
        table = ctk.CTkFrame(self.results, fg_color="transparent")
        table.pack(fill="both", expand=True)
        table.grid_columnconfigure(0, weight=2, minsize=180)
        for column in range(1, len(headers)):
            table.grid_columnconfigure(column, weight=1, minsize=90)
        for column, header in enumerate(headers):
            ctk.CTkLabel(
                table, text=header, font=self.app.fonts.make("sans", 11, "bold"),
                text_color=COLORS["navy"], fg_color=COLORS["blue_light"],
                corner_radius=6, anchor="w" if column == 0 else "center"
            ).grid(row=0, column=column, sticky="ew", padx=3, pady=3, ipady=9)

        for row, comparison_row in enumerate(result.baris, start=1):
            background = "#F7F9FC" if row % 2 == 0 else COLORS["surface"]
            ctk.CTkLabel(
                table, text=comparison_row.wilayah.nama,
                font=self.app.fonts.make("poppins", 11, "bold"),
                text_color=COLORS["text"], fg_color=background, anchor="w",
                corner_radius=5
            ).grid(row=row, column=0, sticky="ew", padx=3, pady=2, ipady=8)

            first = last = None
            for index, year in enumerate(years, start=1):
                production = comparison_row.nilai(year)
                text = "—" if production is None else format_angka(production.jumlah_ton())
                ctk.CTkLabel(
                    table, text=text, font=self.app.fonts.make("sans", 11),
                    text_color=COLORS["text"], fg_color=background, anchor="center",
                    corner_radius=5
                ).grid(row=row, column=index, sticky="ew", padx=3, pady=2, ipady=8)
                if index == 1:
                    first = production
                if index == len(years):
                    last = production
            trend = self._trend(first, last, len(years))
            if trend.startswith("Naik"):
                trend_background, trend_color = COLORS["green"], COLORS["green_text"]
            elif trend.startswith("Turun"):
                trend_background, trend_color = COLORS["red"], COLORS["red_text"]
            elif trend == "Data belum lengkap":
                trend_background, trend_color = background, COLORS["muted"]
            else:
                trend_background, trend_color = COLORS["blue_light"], COLORS["navy"]
            ctk.CTkLabel(
                table, text=trend, font=self.app.fonts.make("sans", 10, "bold"),
                text_color=trend_color, fg_color=trend_background, anchor="center",
                wraplength=170, corner_radius=14
            ).grid(row=row, column=len(headers) - 1, sticky="ew", padx=5, pady=5, ipady=4)

    @staticmethod
    def _trend(first, last, year_count):
        if year_count < 2:
            return "—"
        if first is None or last is None:
            return "Data belum lengkap"
        difference = last.jumlah_ton() - first.jumlah_ton()
        direction = "Naik" if difference > 0 else "Turun" if difference < 0 else "Tetap"
        if first.jumlah_ton() == 0:
            return f"{direction} {format_angka(abs(difference))} ton"
        percent = difference / first.jumlah_ton() * 100
        return f"{direction} {format_angka(abs(difference))} ton ({percent:+.1f}%)"

    def _clear_results(self):
        self._cancel_map_fit()
        self._map_generation += 1
        self._route_selection_generation += 1
        self._active_map_widget = None
        self._route_status_label = None
        self._route_note_label = None
        self._route_rows_frame = None
        self._chart_canvases.clear()
        for child in self.results.winfo_children():
            child.destroy()

    def _empty_result(self, text):
        self._clear_results()
        self.result_heading.configure(text="Hasil Perbandingan")
        ctk.CTkLabel(
            self.results, text=text, font=self.app.fonts.make("sans", 13),
            text_color=COLORS["muted"], wraplength=800
        ).pack(anchor="w", padx=12, pady=18)

    def _database_error(self, error):
        messagebox.showerror(
            "Database MINOTABE",
            f"Tidak dapat memproses perbandingan.\n\n{error}",
            parent=self,
        )
