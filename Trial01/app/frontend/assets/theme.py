COLORS: dict[str, str] = {
    "white": "#ffffff",
    "background": "#f3f5f7",
    "card": "#ffffff",
    "ink": "#17212b",
    "muted": "#65717d",
    "accent": "#1f6b78",
    "line": "#e3e8ec",
    "soft": "#f6f8f9",
    "image_background": "#e9eef1",
    "window_background": "#101827",
    "login_title_text": "#172033",
    "login_support_text": "#667085",
    "login_label_text": "#344054",
    "button_active_background": "#263746",
    "accent_active_background": "#285d68",
    "soft_active_background": "#f2f7f8",
    "booking_reference_background": "#174c56",
    "booking_reference_label": "#b8eef2",
    "invoice_header_text": "#8bd9f5",
    "invoice_total": "#228b22",
}

FONTS: dict[str, tuple[str, int] | tuple[str, int, str]] = {
    "label_small": ("Arial", 8, "bold"),
    "text_small": ("Arial", 9),
    "text_small_bold": ("Arial", 9, "bold"),
    "text": ("Arial", 10),
    "text_bold": ("Arial", 10, "bold"),
    "text_medium": ("Arial", 11),
    "text_medium_bold": ("Arial", 11, "bold"),
    "text_large_bold": ("Arial", 12, "bold"),
    "price_large": ("Arial", 16, "bold"),
    "price": ("Arial", 17, "bold"),
    "page_title": ("Georgia", 27, "bold"),
    "model_title": ("Georgia", 21, "bold"),
    "section_title": ("Georgia", 18, "bold"),
    "card_title": ("Georgia", 15, "bold"),
    "comparison_title": ("Georgia", 13, "bold"),
    "invoice_brand": ("Georgia", 17, "bold"),
    "login_brand": ("Georgia", 21, "bold"),
    "wordmark": ("Georgia", 20, "italic"),
    "login_support": ("Segoe UI", 10),
}

PDF_FONTS: dict[str, str] = {
    "regular": "Helvetica",
    "bold": "Helvetica-Bold",
}

PDF_FONT_SIZES: dict[str, int] = {
    "title": 22,
    "heading": 14,
    "body": 10,
    "note": 9,
    "total": 15,
}

WINDOW_SIZES: dict[str, tuple[int, int]] = {
    "login": (460, 400),
    "login_card": (380, 300),
}

COMPONENT_SIZES: dict[str, int] = {
    "main_header_height": 58,
    "catalog_search_entry_width": 28,
}

COMPARISON_LABELS: tuple[str, ...] = (
    "EXTERIOR",
    "INTERIOR",
    "WHEELS",
    "DIMENSIONS",
    "HIGHLIGHTS",
    "POWERTRAIN",
    "EFFICIENCY",
    "TOP SPEED",
    "PRICE",
    "CATEGORY",
)