import math
from tkinter import messagebox

import customtkinter as ctk
import pymysql
from tkintermapview import TkinterMapView

from ..components import add_page_heading, make_button, make_card
from ..theme import COLORS
from utils.windows_location import current_location


class LocationPage(ctk.CTkFrame):
    def __init__(self, parent, app, workspace, user):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.user = user
        self.regions_by_label = {}
        self.labels_by_region_id = {}
        self.marker = None
        self.coordinate_source = "peta_manual"
        self.accuracy_meter = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build()
        self._load_data()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        add_page_heading(
            header,
            "Pendataan Lokasi & Titik Koordinat Wilayah",
            "Simpan lokasi SPPG dengan GPS perangkat atau pilih titik secara manual di peta.",
            self.app.fonts,
        )

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=40)
        body.grid_columnconfigure(1, weight=60)
        body.grid_rowconfigure(0, weight=1)

        self.form_card = make_card(body)
        self.form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(
            self.form_card,
            text="Formulir Data Wilayah",
            font=self.app.fonts.make("poppins", 16, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 6))
        self.form = ctk.CTkScrollableFrame(
            self.form_card,
            fg_color="transparent",
            scrollbar_button_color=COLORS["blue_light"],
            scrollbar_button_hover_color="#DBEAFE",
        )
        self.form.pack(fill="both", expand=True, padx=4, pady=(0, 8))
        self._build_form()

        self.map_card = make_card(body)
        self.map_card.grid(row=0, column=1, sticky="nsew")
        self.map_card.grid_columnconfigure(0, weight=1)
        self.map_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.map_card,
            text="Peta Lokasi Interaktif",
            font=self.app.fonts.make("poppins", 16, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))

        self.map_widget = TkinterMapView(
            self.map_card,
            height=460,
            corner_radius=10,
            max_zoom=18,
            user_agent="MINOTABE/1.0 (desktop location form)",
        )
        self.map_widget.grid(row=1, column=0, sticky="nsew", padx=12)
        self.map_widget.set_tile_server(
            "https://tile.openstreetmap.de/{z}/{x}/{y}.png",
            max_zoom=18,
        )
        self.map_widget.set_position(-7.65, 112.5)
        self.map_widget.set_zoom(7)
        self.map_widget.add_left_click_map_command(self._on_map_click)
        ctk.CTkLabel(
            self.map_card,
            text="Klik peta untuk memilih atau memindahkan pin. "
            "Peta © OpenStreetMap contributors.",
            font=self.app.fonts.make("sans", 10),
            text_color=COLORS["muted"],
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(8, 12))

    def _build_form(self):
        self.name_var = ctk.StringVar()
        self.rt_var = ctk.StringVar()
        self.rw_var = ctk.StringVar()
        self.village_var = ctk.StringVar()
        self.region_var = ctk.StringVar(value="Pilih kabupaten/kota")
        self.province_var = ctk.StringVar(value="Jawa Timur")
        self.latitude_var = ctk.StringVar()
        self.longitude_var = ctk.StringVar()
        self.status_var = ctk.StringVar(
            value="Pilih titik pada peta atau gunakan GPS perangkat."
        )

        self.name_entry = self._entry_field(
            self.form, "Nama/Kode SPPG (opsional)", self.name_var
        )
        self.name_entry.bind("<KeyRelease>", self._update_marker_label)

        address_row = ctk.CTkFrame(self.form, fg_color="transparent")
        address_row.pack(fill="x", padx=12, pady=4)
        address_row.grid_columnconfigure(0, weight=1)
        address_row.grid_columnconfigure(1, weight=1)
        rt_field, self.rt_entry = self._field_components(
            address_row, "RT", self.rt_var
        )
        rt_field.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        rw_field, self.rw_entry = self._field_components(
            address_row, "RW", self.rw_var
        )
        rw_field.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        self.village_entry = self._entry_field(
            self.form,
            "Kelurahan / Desa",
            self.village_var,
            "Contoh: Desa Tarik",
        )

        region_field = ctk.CTkFrame(self.form, fg_color="transparent")
        region_field.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(
            region_field,
            text="Kabupaten / Kota",
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.region_menu = ctk.CTkOptionMenu(
            region_field,
            values=["Memuat wilayah…"],
            variable=self.region_var,
            height=36,
            font=self.app.fonts.make("sans", 11),
            fg_color=COLORS["blue_light"],
            button_color=COLORS["blue_light"],
            button_hover_color="#DBEAFE",
            text_color=COLORS["navy"],
            dropdown_text_color=COLORS["text"],
        )
        self.region_menu.pack(fill="x")

        province_field, province_entry = self._field_components(
            self.form, "Provinsi", self.province_var
        )
        province_field.pack(fill="x", padx=12, pady=4)
        province_entry.configure(state="disabled")

        ctk.CTkLabel(
            self.form,
            text="Titik Koordinat Lokasi",
            font=self.app.fonts.make("poppins", 13, "bold"),
            text_color=COLORS["navy"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=(12, 4))
        self.gps_button = make_button(
            self.form,
            "Gunakan Lokasi Saya (GPS)",
            self._use_gps,
            self.app.fonts,
            height=38,
            corner_radius=10,
        )
        self.gps_button.pack(fill="x", padx=12, pady=(2, 4))
        ctk.CTkLabel(
            self.form,
            textvariable=self.status_var,
            font=self.app.fonts.make("sans", 9),
            text_color=COLORS["muted"],
            anchor="w",
            wraplength=330,
        ).pack(fill="x", padx=12, pady=(0, 4))

        coordinate_row = ctk.CTkFrame(self.form, fg_color="transparent")
        coordinate_row.pack(fill="x", padx=12, pady=4)
        coordinate_row.grid_columnconfigure(0, weight=1)
        coordinate_row.grid_columnconfigure(1, weight=1)
        latitude_field, self.latitude_entry = self._field_components(
            coordinate_row, "Latitude", self.latitude_var
        )
        latitude_field.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        longitude_field, self.longitude_entry = self._field_components(
            coordinate_row, "Longitude", self.longitude_var
        )
        longitude_field.grid(row=0, column=1, sticky="ew", padx=(5, 0))
        self.latitude_entry.bind("<FocusOut>", self._on_coordinate_entry_change)
        self.longitude_entry.bind("<FocusOut>", self._on_coordinate_entry_change)

        make_button(
            self.form,
            "Simpan Data Lokasi",
            self._save,
            self.app.fonts,
            height=40,
            corner_radius=10,
        ).pack(fill="x", padx=12, pady=(10, 14))
        self.delete_button = make_button(
            self.form,
            "Hapus Data Lokasi",
            self._delete,
            self.app.fonts,
            variant="danger",
            height=40,
            corner_radius=10,
        )
        self.delete_button.pack(fill="x", padx=12, pady=(0, 14))
        self.delete_button.configure(state="disabled")

    def _field_components(self, parent, label, variable, placeholder=None):
        field = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(
            field,
            text=label,
            font=self.app.fonts.make("sans", 10, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        entry = ctk.CTkEntry(
            field,
            textvariable=variable,
            placeholder_text=placeholder or "",
            height=34,
            font=self.app.fonts.make("sans", 11),
        )
        entry.pack(fill="x")
        return field, entry

    def _entry_field(self, parent, label, variable, placeholder=None):
        field, entry = self._field_components(parent, label, variable, placeholder)
        field.pack(fill="x", padx=12, pady=4)
        return entry

    def _load_data(self):
        try:
            regions = self.app.produksi_service.semua_wilayah()
        except pymysql.MySQLError as error:
            self._show_database_error("memuat daftar wilayah", error)
            return

        regions = [region for region in regions if region.tipe in ("kabupaten", "kota")]
        self.regions_by_label = {
            self._region_label(region): region for region in regions
        }
        self.labels_by_region_id = {
            region.id: label for label, region in self.regions_by_label.items()
        }
        labels = list(self.regions_by_label)
        self.region_menu.configure(values=labels or ["Wilayah tidak tersedia"])
        if not labels:
            self.status_var.set("Daftar kabupaten/kota belum tersedia di database.")
            return

        try:
            location = self.app.lokasi_service.milik(self.user.id)
        except pymysql.MySQLError as error:
            self._show_database_error("memuat lokasi SPPG", error)
            return
        if location is not None:
            self._populate(location)

    @staticmethod
    def _region_label(region):
        prefix = "Kota" if region.tipe == "kota" else "Kabupaten"
        if region.nama.casefold().startswith(prefix.casefold() + " "):
            return region.nama
        return f"{prefix} {region.nama}"

    def _populate(self, location):
        self.delete_button.configure(state="normal")
        self.name_var.set(location.nama_sppg or "")
        self.rt_var.set(location.rt or "")
        self.rw_var.set(location.rw or "")
        self.village_var.set(location.desa_kelurahan)
        self.region_var.set(
            self.labels_by_region_id.get(
                location.wilayah_id, "Pilih kabupaten/kota"
            )
        )
        self.province_var.set(location.provinsi)
        self.coordinate_source = location.sumber_koordinat
        self.accuracy_meter = location.akurasi_meter
        self._set_coordinates(
            location.latitude,
            location.longitude,
            center=True,
        )
        self.status_var.set("Lokasi tersimpan. Klik peta untuk mengubah titik.")

    def _on_map_click(self, coordinates):
        latitude, longitude = coordinates
        self.coordinate_source = "peta_manual"
        self.accuracy_meter = None
        self._set_coordinates(latitude, longitude)
        self.status_var.set(
            f"Titik dipilih dari peta: {latitude:.6f}, {longitude:.6f}"
        )

    def _on_coordinate_entry_change(self, _event=None):
        try:
            latitude = float(self.latitude_var.get().strip())
            longitude = float(self.longitude_var.get().strip())
        except ValueError:
            return
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            return
        self.coordinate_source = "peta_manual"
        self.accuracy_meter = None
        self._set_marker(latitude, longitude)
        self.status_var.set("Koordinat manual siap disimpan.")

    def _set_coordinates(self, latitude, longitude, center=False):
        self.latitude_var.set(f"{latitude:.7f}")
        self.longitude_var.set(f"{longitude:.7f}")
        self._set_marker(latitude, longitude)
        if center:
            self.map_widget.set_position(latitude, longitude)
            self.map_widget.set_zoom(14)

    def _set_marker(self, latitude, longitude):
        marker_text = self.name_var.get().strip() or "Lokasi SPPG"
        if self.marker is None:
            self.marker = self.map_widget.set_marker(
                latitude,
                longitude,
                text=marker_text,
                marker_color_circle=COLORS["red_text"],
                marker_color_outside="#991B1B",
            )
        else:
            self.marker.set_position(latitude, longitude)
            self.marker.set_text(marker_text)

    def _update_marker_label(self, _event=None):
        if self.marker is not None:
            self.marker.set_text(self.name_var.get().strip() or "Lokasi SPPG")

    def _use_gps(self):
        self.gps_button.configure(state="disabled", text="Mencari lokasi…")
        self.update_idletasks()
        try:
            latitude, longitude, accuracy = current_location()
        except PermissionError as error:
            messagebox.showwarning(
                "Izin lokasi diperlukan", str(error), parent=self
            )
            return
        except (ImportError, OSError, RuntimeError, TimeoutError) as error:
            messagebox.showerror(
                "Lokasi GPS tidak tersedia", str(error), parent=self
            )
            return
        else:
            self.coordinate_source = "gps"
            self.accuracy_meter = accuracy
            self._set_coordinates(latitude, longitude, center=True)
            self.status_var.set(f"Lokasi perangkat didapat (akurasi ±{accuracy:.0f} m).")
        finally:
            self.gps_button.configure(
                state="normal",
                text="Gunakan Lokasi Saya (GPS)",
            )

    def _save(self):
        region = self.regions_by_label.get(self.region_var.get())
        if region is None:
            messagebox.showwarning(
                "Data belum lengkap",
                "Pilih kabupaten atau kota.",
                parent=self,
            )
            return

        try:
            location = self.app.lokasi_service.simpan(
                user_id=self.user.id,
                nama_sppg=self.name_var.get(),
                rt=self.rt_var.get(),
                rw=self.rw_var.get(),
                desa_kelurahan=self.village_var.get(),
                wilayah_id=region.id,
                provinsi=self.province_var.get(),
                latitude=self.latitude_var.get(),
                longitude=self.longitude_var.get(),
                sumber_koordinat=self.coordinate_source,
                akurasi_meter=self.accuracy_meter,
            )
        except ValueError as error:
            messagebox.showwarning("Periksa data lokasi", str(error), parent=self)
            return
        except pymysql.MySQLError as error:
            self._show_database_error("menyimpan lokasi SPPG", error)
            return

        if location is None:
            messagebox.showerror(
                "Lokasi tidak tersimpan",
                "Data tidak ditemukan setelah proses penyimpanan.",
                parent=self,
            )
            return
        self.delete_button.configure(state="normal")
        self.status_var.set("Lokasi berhasil disimpan.")
        messagebox.showinfo(
            "Lokasi tersimpan",
            "Data lokasi SPPG berhasil disimpan untuk akun ini.",
            parent=self,
        )

    def _delete(self):
        if not messagebox.askyesno(
            "Hapus data lokasi",
            "Hapus data lokasi SPPG yang tersimpan untuk akun ini?",
            parent=self,
        ):
            return

        try:
            deleted = self.app.lokasi_service.hapus(self.user.id)
        except pymysql.MySQLError as error:
            self._show_database_error("menghapus lokasi SPPG", error)
            return

        if not deleted:
            messagebox.showerror(
                "Lokasi belum terhapus",
                "Data lokasi masih ditemukan. Coba lagi.",
                parent=self,
            )
            return

        self._clear_location_form()
        self.status_var.set("Data lokasi tersimpan berhasil dihapus.")
        messagebox.showinfo(
            "Lokasi terhapus",
            "Data lokasi SPPG untuk akun ini berhasil dihapus.",
            parent=self,
        )

    def _clear_location_form(self):
        self.delete_button.configure(state="disabled")
        self.name_var.set("")
        self.rt_var.set("")
        self.rw_var.set("")
        self.village_var.set("")
        self.region_var.set("Pilih kabupaten/kota")
        self.province_var.set("Jawa Timur")
        self.latitude_var.set("")
        self.longitude_var.set("")
        self.coordinate_source = "peta_manual"
        self.accuracy_meter = None
        if self.marker is not None:
            self.marker.delete()
            self.marker = None
        self.map_widget.set_position(-7.65, 112.5)
        self.map_widget.set_zoom(7)

    def _show_database_error(self, action, error):
        messagebox.showerror(
            "Database MINOTABE",
            f"Tidak dapat {action}.\n\n{error}",
            parent=self,
        )
