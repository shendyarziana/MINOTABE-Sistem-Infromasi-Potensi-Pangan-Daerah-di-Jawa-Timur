def format_angka(nilai):
    """1234567.8 menjadi 1.234.568"""
    return f"{nilai:,.0f}".replace(",", ".")
