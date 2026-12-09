from io import BytesIO
import tkinter as tk
from typing import Any

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageTk


ACCENT = "#35b4ef"
PANEL = "#fff2b8"

DEFAULT_CAR_COLOURS = {
    "CR-101": "Purple",
    "CR-102": "Red",
    "CR-103": "Black",
    "CR-104": "Blue",
    "CR-105": "White",
    "CR-106": "Silver",
}


def car_colours(car: dict[str, Any]) -> list[str]:
    return {
        "CR-101": ["Black", "Red", "Silver", "Purple", "Pink", "Blue"],
        "CR-102": ["Black", "Red", "Blue", "Silver", "Yellow", "Turquoise"],
        "CR-103": ["Black", "Red", "Blue", "White", "Silver", "Burgundy"],
        "CR-104": ["Black", "Orange", "Blue", "Silver", "White", "Brown"],
        "CR-105": ["Black", "Red", "White", "Blue", "Silver", "Pink"],
        "CR-106": ["Black", "Green", "Red", "Blue", "Silver", "Yellow"],
    }.get(str(car.get("carId", "")), ["Black", "Red", "Blue", "White", "Silver", "Yellow"])


def default_car_colour(car: dict[str, Any]) -> str:
    return DEFAULT_CAR_COLOURS.get(str(car.get("carId", "")), "Black")


def colour_value(value: str) -> str:
    return {
        "Black": "#111111",
        "Red": "#ff2633",
        "Blue": "#2110b5",
        "White": "#f4f4f4",
        "Silver": "#c9c9c9",
        "Yellow": "#ffd957",
        "Tan": "#b8733f",
        "Purple": "#3c267d",
        "Green": "#16b95b",
        "Pink": "#d61d8d",
        "Cyan": "#32c8bd",
        "Turquoise": "#36c8ba",
        "Orange": "#f59b54",
        "Brown": "#a54f2c",
        "Burgundy": "#7d111d",
    }.get(value, "#dddddd")


def format_price(price: object) -> str:
    if isinstance(price, str) and price:
        return price
    if isinstance(price, (int, float)):
        text = str(int(price))
        if len(text) <= 3:
            return f"₹{text}"
        last_three = text[-3:]
        remaining = text[:-3]
        groups: list[str] = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        return f"₹{','.join(groups + [last_three])}"
    return "Price unavailable"


def load_car_image(
    car: dict[str, Any],
    size: tuple[int, int],
    master: tk.Misc | None,
    image_references: list[ImageTk.PhotoImage],
    colour: str | None = None,
) -> ImageTk.PhotoImage | None:
    image_candidates = []
    if colour and car.get("customImages"):
        image_candidates.append((car["customImages"][0], True))
    if car.get("images"):
        image_candidates.append((car["images"][0], False))

    image = None
    using_custom_image = False
    for image_data, is_custom_image in image_candidates:
        if not isinstance(image_data, bytes):
            continue
        try:
            candidate = Image.open(BytesIO(image_data))
            candidate.load()
        except (OSError, ValueError):
            continue
        image = candidate
        using_custom_image = is_custom_image
        break
    if image is None:
        return None

    if colour and using_custom_image:
        colours = car_colours(car)
        if colour in colours:
            index = colours.index(colour)
            width, height = image.size
            content_height = int(height * 0.84)
            image = image.crop(
                (
                    (index % 2) * width // 2,
                    (index // 2) * content_height // 3,
                    (index % 2 + 1) * width // 2,
                    (index // 2 + 1) * content_height // 3,
                )
            )
            image = trim_image_margins(image)
    if colour and using_custom_image:
        image = ImageOps.contain(image, size, method=Image.Resampling.LANCZOS)
        image = image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=125, threshold=3))
    else:
        image.thumbnail(size, Image.Resampling.LANCZOS)
    photo = ImageTk.PhotoImage(image, master=master)
    image_references.append(photo)
    return photo


def trim_image_margins(image: Image.Image) -> Image.Image:
    background = Image.new("RGB", image.size, "white")
    difference = ImageChops.difference(image.convert("RGB"), background)
    mask = difference.convert("L").point(lambda value: 255 if value > 10 else 0)
    bounds = mask.getbbox()
    if not bounds:
        return image
    left, top, right, bottom = bounds
    padding = 8
    return image.crop(
        (
            max(0, left - padding),
            max(0, top - padding),
            min(image.width, right + padding),
            min(image.height, bottom + padding),
        )
    )
