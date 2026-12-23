import customtkinter as ctk

from .theme import COLORS


def make_card(parent, **kwargs):
    options = {
        "fg_color": COLORS["surface"],
        "corner_radius": 12,
        "border_width": 1,
        "border_color": COLORS["border"],
    }
    options.update(kwargs)
    return ctk.CTkFrame(parent, **options)


def add_page_heading(parent, title, subtitle, fonts):
    ctk.CTkLabel(
        parent,
        text=title,
        font=fonts.make("sans", 22, "bold"),
        text_color=COLORS["navy"],
        anchor="w",
    ).pack(anchor="w")
    if subtitle:
        ctk.CTkLabel(
            parent,
            text=subtitle,
            font=fonts.make("sans", 11),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(anchor="w", pady=(3, 14))


def make_button(parent, text, command, fonts, variant="primary", **kwargs):
    if variant == "danger":
        fg_color, hover_color, text_color = COLORS["red"], "#F5D1D1", COLORS["red_text"]
    elif variant == "secondary":
        fg_color, hover_color, text_color = COLORS["blue_light"], "#D8E8FA", COLORS["navy"]
    else:
        fg_color, hover_color, text_color = COLORS["navy"], COLORS["navy_hover"], "white"
    options = {
        "text": text,
        "command": command,
        "font": fonts.make("sans", 13, "bold"),
        "fg_color": fg_color,
        "hover_color": hover_color,
        "text_color": text_color,
        "corner_radius": 18,
        "height": 40,
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)
