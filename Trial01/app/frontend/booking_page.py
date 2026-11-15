import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from app.frontend.catalog_assets import ACCENT, PANEL, format_price, load_car_image


class BookingPage(tk.Frame):
    """Booking confirmation and selected-car summary."""

    def __init__(
        self,
        parent: tk.Misc,
        selection: dict[str, Any],
        booking_id: str,
        on_back_to_comparison: Callable[[], None],
        on_back_to_catalog: Callable[[], None],
    ):
        super().__init__(parent, bg="white")
        self.image_references: list[ImageTk.PhotoImage] = []
        tk.Label(
            self,
            text="ORDER SUMMARY",
            font=("Arial", 36, "bold"),
            bg="white",
        ).pack(anchor="w", padx=24, pady=(14, 10))
        content = tk.Frame(self, bg="white")
        content.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        car = selection["car"]
        car_panel = tk.Frame(content, bg="white")
        car_panel.pack(side="left", fill="both", expand=True, padx=(0, 28))
        photo = load_car_image(
            car,
            size=(520, 350),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=selection["carColour"],
        )
        if photo:
            image_label = tk.Label(car_panel, image=photo, bg="white")
            image_label.image = photo
            image_label.pack(fill="both", expand=True)
        tk.Label(
            car_panel,
            text=str(car.get("model", "Car")),
            font=("Arial", 24),
            bg="white",
        ).pack(pady=8)
        tk.Label(
            car_panel,
            text=f"CONFIGURATION ID: {booking_id}",
            font=("Arial", 17, "bold"),
            bg=PANEL,
            padx=10,
            pady=8,
        ).pack(pady=8)
        tk.Label(
            car_panel,
            text="Your selection is ready for billing. Payment processing is not configured in this demo.",
            font=("Arial", 14),
            bg="white",
            wraplength=480,
            justify="center",
        ).pack(pady=8)
        specs_panel = tk.Frame(content, bg="white")
        specs_panel.pack(side="right", fill="both", expand=True)
        self._render_configuration_table(specs_panel, selection)

        actions = tk.Frame(self, bg="white")
        actions.pack(fill="x", padx=24, pady=(0, 18))
        tk.Button(
            actions,
            text="Back to comparison",
            font=("Arial", 14),
            command=on_back_to_comparison,
        ).pack(side="left")
        tk.Button(
            actions,
            text="Back to catalog",
            font=("Arial", 14),
            command=on_back_to_catalog,
        ).pack(side="right")

    @staticmethod
    def _render_configuration_table(
        parent: tk.Frame,
        selection: dict[str, Any],
    ) -> None:
        car = selection["car"]
        details = car.get("details", {})
        rows = [
            ("CRITERIAS", str(car.get("model", "Car")).upper()),
            ("CAR COLOUR", selection["carColour"]),
            ("SEAT COLOUR", selection["seatColour"]),
            ("TYRE SIZE", selection["tyreSize"]),
            ("DIMENSIONS (mm)", str(car.get("dimensions", details.get("dimensions", "Not listed")))),
            (
                "FEATURES",
                ", ".join(
                    str(feature)
                    for feature in car.get("features", details.get("features", []))
                ),
            ),
            (
                "ENGINE TYPE",
                str(car.get("specs", {}).get("engine", details.get("engine", "Not listed"))),
            ),
            ("MILEAGE", str(car.get("mileage", details.get("mileage", "Not listed")))),
            (
                "HIGHEST SPEED",
                str(car.get("highestSpeed", details.get("highestSpeed", "Not listed"))),
            ),
            ("PRICE", str(car.get("displayPrice", format_price(car.get("price", ""))))),
            ("TYPE OF CAR", str(car.get("category", details.get("category", "Not listed")))),
        ]
        for row, (label, value) in enumerate(rows):
            for column, text in enumerate((label, value)):
                tk.Label(
                    parent,
                    text=text,
                    font=(
                        "Arial",
                        13 if label in {"FEATURES", "DIMENSIONS (mm)", "ENGINE TYPE"} else 16,
                    ),
                    bg=ACCENT if row == 0 else "white",
                    relief="solid",
                    bd=1,
                    padx=12,
                    pady=12,
                    wraplength=340,
                    justify="center",
                ).grid(row=row, column=column, sticky="nsew")
            parent.grid_rowconfigure(row, weight=1, uniform="summary-data")
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=2)
