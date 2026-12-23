import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageOps


COLORS = {
    "navy": "#0F294A",
    "navy_hover": "#1E40AF",
    "blue": "#1D4ED8",
    "blue_light": "#EBF4FF",
    "background": "#F1F5F9",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#475569",
    "border": "#CBD5E1",
    "green": "#DCFCE7",
    "green_text": "#15803D",
    "yellow": "#FEF3C7",
    "yellow_text": "#B45309",
    "red": "#FEE2E2",
    "red_text": "#DC2626",
}

FONT_FAMILIES = {
    "display": "Georgia",
    "black": "Segoe UI",
    "body": "Segoe UI",
    "label": "Segoe UI",
    "poppins": "Segoe UI",
    "sans": "Segoe UI",
}


def project_path(*parts):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base.joinpath(*parts)


class FontManager:
    def __init__(self, root):
        try:
            installed = {family.casefold() for family in tkfont.families(root)}
        except tk.TclError:
            installed = set()
        self.missing = sorted({
            family for family in FONT_FAMILIES.values()
            if family.casefold() not in installed
        })
        self.installed = installed

    def make(self, role="body", size=14, weight="normal"):
        family = FONT_FAMILIES.get(role, FONT_FAMILIES["body"])
        if family.casefold() not in self.installed:
            family = "Arial"
        return ctk.CTkFont(family=family, size=size, weight=weight)


def normalize_name(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


class CommodityImageStore:
    def __init__(self):
        self.directory = project_path("assets", "images", "komoditas")
        self.paths = {}
        self.cache = {}
        if self.directory.is_dir():
            for path in self.directory.iterdir():
                if path.is_file() and path.suffix.casefold() in {
                    ".jpg", ".jpeg", ".png", ".webp", ".bmp"
                }:
                    self.paths[normalize_name(path.stem)] = path
        nenas = self.paths.get("nanas")
        if nenas:
            self.paths["nenas"] = nenas

    def get(self, commodity_name, size=(160, 130), radius=16):
        key = (normalize_name(commodity_name), size, radius)
        if key in self.cache:
            return self.cache[key]

        path = self.paths.get(key[0])
        if path is None or not path.is_file():
            return None

        with Image.open(path) as source:
            image = ImageOps.fit(
                source.convert("RGB"),
                size,
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            ).convert("RGBA")

        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size[0] - 1, size[1] - 1),
            radius=radius,
            fill=255,
        )
        image.putalpha(mask)
        result = ctk.CTkImage(light_image=image, dark_image=image, size=size)
        self.cache[key] = result
        return result


def load_ctk_image(path, size, mode="contain", radius=0):
    path = Path(path)
    if not path.is_file():
        return None

    with Image.open(path) as source:
        source = source.convert("RGBA")
        if mode == "cover":
            image = ImageOps.fit(
                source,
                size,
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
        else:
            contained = ImageOps.contain(source, size, method=Image.Resampling.LANCZOS)
            image = Image.new("RGBA", size, (0, 0, 0, 0))
            image.alpha_composite(
                contained,
                ((size[0] - contained.width) // 2, (size[1] - contained.height) // 2),
            )

    if radius:
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size[0] - 1, size[1] - 1),
            radius=radius,
            fill=255,
        )
        image.putalpha(mask)
    return ctk.CTkImage(light_image=image, dark_image=image, size=size)
