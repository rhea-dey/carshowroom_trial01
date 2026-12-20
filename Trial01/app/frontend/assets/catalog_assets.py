from io import BytesIO
import tkinter as tk
from typing import Any

from PIL import Image, ImageTk

DEFAULT_CAR_COLOURS = {
    "CR-101": "Purple",
    "CR-102": "Red",
    "CR-103": "Black",
    "CR-104": "Blue",
    "CR-105": "White",
    "CR-106": "Silver",
}

CAR_COLOUR_SWATCHES = {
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
}
CAR_COLOUR_FALLBACK = "#dddddd"

def car_colours(car: dict[str, Any]) -> list[str]:
    '''Returns the list of colour names offered for the given car.'''
    return {
        "CR-101": ["Black", "Red", "Silver", "Purple", "Pink", "Blue"],
        "CR-102": ["Black", "Red", "Blue", "Silver", "Yellow", "Turquoise"],
        "CR-103": ["Black", "Red", "Blue", "White", "Silver", "Burgundy"],
        "CR-104": ["Black", "Orange", "Blue", "Silver", "White", "Brown"],
        "CR-105": ["Black", "Red", "White", "Blue", "Silver", "Pink"],
        "CR-106": ["Black", "Green", "Red", "Blue", "Silver", "Yellow"],
    }.get(
        str(car.get("carId", "")),
        ["Black", "Red", "Blue", "White", "Silver", "Yellow"],
    )


def default_car_colour(car: dict[str, Any]) -> str:
    '''Returns the colour a car starts with, or Black if it is not listed.'''
    return DEFAULT_CAR_COLOURS.get(str(car.get("carId", "")), "Black")


def colour_value(value: str) -> str:
    '''Returns the hex code for a colour name, or a grey if it is unknown.'''
    return CAR_COLOUR_SWATCHES.get(value, CAR_COLOUR_FALLBACK)


def format_price(price: object) -> str:
    '''Returns a price as rupee text with Indian-style commas, e.g. ₹12,50,000.'''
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
    '''Loads a car picture resized to fit, or returns None if none can be read.'''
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
            image = image.crop(
                (
                    (index % 2) * width // 2,
                    (index // 2) * height // 3,
                    (index % 2 + 1) * width // 2,
                    (index // 2 + 1) * height // 3,
                )
            )
    image.thumbnail(size, Image.Resampling.LANCZOS)
    photo = ImageTk.PhotoImage(image, master=master)
    image_references.append(photo)
    return photo