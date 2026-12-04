import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from app.frontend.catalog_assets import ACCENT, format_price, load_car_image

class ComparisonPage(tk.Frame):
    """Side-by-side comparison of selected car configurations."""

    def __init__(
        self,
        parent: tk.Misc,
        selections: list[dict[str, Any]],
        on_back: Callable[[], None],
        on_book: Callable[[dict[str, Any]], None],
        on_remove: Callable[[dict[str, Any]], None],
    ):
        super().__init__(parent, bg="white")
        self.image_references: list[ImageTk.PhotoImage] = []
        navigation = tk.Frame(self, bg="white")
        navigation.pack(fill="x", padx=24, pady=(12, 8))
        tk.Button(navigation, text="Back to catalog", font=("Arial", 14), width=16, command=on_back).pack(side="right")

        tk.Label(self, text="COMPARE YOUR SELECTION", font=("Arial", 30, "bold"), bg="white").pack(anchor="w", padx=24, pady=(16, 8))
        tk.Label(self, text=f"Compare up to 3 cars. Selected: {len(selections)}/3", font=("Arial", 16), bg="white").pack(anchor="w", padx=24, pady=(0, 12))
        if not selections:
            tk.Label(self, text="No cars selected yet.", font=("Arial", 18), bg="white").pack(pady=30)
            return

        table = tk.Frame(self, bg="white")
        table.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        labels = [
            "CRITERIAS",
            "CAR COLOUR",
            "SEAT COLOUR",
            "TYRE SIZE",
            "DIMENSIONS (mm)",
            "FEATURES",
            "ENGINE TYPE",
            "MILEAGE",
            "HIGHEST SPEED",
            "PRICE",
            "TYPE OF CAR",
        ]
        for row, title in enumerate(labels):
            tk.Label(table, text=title, font=("Arial", 15, "bold" if row == 0 else "normal"), bg=ACCENT if row == 0 else "white", relief="solid", bd=1, padx=10, pady=12, wraplength=220).grid(row=row, column=0, sticky="nsew")

        table.grid_columnconfigure(0, weight=1, minsize=190)
        for column, selection in enumerate(selections, start=1):
            car = selection["car"]
            details = car.get("details", {})
            values = [
                str(car.get("model", "Car")).upper(),
                selection["carColour"],
                selection["seatColour"],
                selection["tyreSize"],
                str(car.get("dimensions", details.get("dimensions", "Not listed"))),
                ", ".join(
                    str(feature)
                    for feature in car.get("features", details.get("features", []))
                ),
                str(
                    car.get(
                        "specs", {}
                    ).get("engine", details.get("engine", "Not listed"))
                ),
                str(car.get("mileage", details.get("mileage", "Not listed"))),
                str(car.get("highestSpeed", details.get("highestSpeed", "Not listed"))),
                str(car.get("displayPrice", format_price(car.get("price", "")))),
                str(car.get("category", details.get("category", "Not listed"))),
            ]
            for row, value in enumerate(values):
                if row == 0:
                    photo = load_car_image(car, size=(72, 48), master=self.winfo_toplevel(), image_references=self.image_references, colour=selection.get("carColour"))
                    cell = tk.Frame(table, bg=ACCENT, relief="solid", bd=1, height=64)
                    cell.grid_propagate(False)
                    cell.grid(row=row, column=column, sticky="nsew")
                    tk.Label(cell, text=value, font=("Arial", 15, "bold"), bg=ACCENT, anchor="center", justify="center", wraplength=105).place(x=0, y=0, relwidth=1, relheight=1)
                    if photo is not None:
                        image_label = tk.Label(cell, image=photo, bg=ACCENT)
                        image_label.image = photo
                        image_label.place(relx=1, rely=0.5, x=-10, anchor="e")
                else:
                    tk.Label(table, text=value, font=("Arial", 14), bg="white", relief="solid", bd=1, padx=10, pady=12, wraplength=340, justify="center").grid(row=row, column=column, sticky="nsew")

            table.grid_columnconfigure(column, weight=2, minsize=220)
            tk.Button(table, text="BOOK", font=("Arial", 11, "bold"), width=10, bg="#76d65b", command=lambda selected=selection: on_book(selected)).grid(row=len(labels), column=column, padx=8, pady=3)
            tk.Button(table, text="Remove", font=("Arial", 11, "bold"), width=10, command=lambda selected=selection: on_remove(selected)).grid(row=len(labels) + 1, column=column, padx=8, pady=3)
        
        for row in range(len(labels)):
            table.grid_rowconfigure(row, weight=1, uniform="comparison-data")