import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from Trial01.app.frontend.assets.catalog_assets import format_price, load_car_image
from Trial01.app.frontend.assets.theme import (
    ACCENT,
    BACKGROUND,
    CARD,
    IMAGE_BACKGROUND,
    INK,
    LINE,
    MUTED,
    SOFT,
)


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
        super().__init__(parent, bg=BACKGROUND)
        self.image_references: list[ImageTk.PhotoImage] = []

        navigation = tk.Frame(self, bg=BACKGROUND)
        navigation.pack(fill="x", padx=28, pady=(14, 4))
        tk.Button(
            navigation,
            text="<   BACK TO COLLECTION",
            font=("Arial", 10, "bold"),
            fg=ACCENT,
            bg=CARD,
            activebackground=SOFT,
            activeforeground=ACCENT,
            relief="solid",
            bd=1,
            padx=12,
            pady=6,
            cursor="hand2",
            command=on_back,
        ).pack(side="right")

        heading = tk.Frame(self, bg=BACKGROUND)
        heading.pack(fill="x", padx=28, pady=(14, 16))
        tk.Label(
            heading,
            text="SIDE BY SIDE",
            font=("Arial", 9, "bold"),
            fg=ACCENT,
            bg=BACKGROUND,
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            heading,
            text="Compare your shortlist.",
            font=("Georgia", 27, "bold"),
            fg=INK,
            bg=BACKGROUND,
        ).pack(anchor="w")
        tk.Label(
            heading,
            text=f"Review up to three vehicles and their selected configurations  ·  {len(selections)}/3 selected",
            font=("Arial", 10),
            fg=MUTED,
            bg=BACKGROUND,
        ).pack(anchor="w", pady=(4, 0))

        if not selections:
            empty_state = tk.Frame(self, bg=CARD, padx=30, pady=28)
            empty_state.pack(fill="x", padx=28, pady=(0, 24))
            tk.Label(
                empty_state,
                text="Your comparison is empty.",
                font=("Georgia", 18, "bold"),
                fg=INK,
                bg=CARD,
            ).pack(anchor="w")
            tk.Label(
                empty_state,
                text="Return to the collection and add vehicles to compare their details.",
                font=("Arial", 10),
                fg=MUTED,
                bg=CARD,
            ).pack(anchor="w", pady=(6, 0))
            return

        table_frame = tk.Frame(self, bg=BACKGROUND)
        table_frame.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        canvas = tk.Canvas(table_frame, bg=BACKGROUND, highlightthickness=0)
        scrollbar = tk.Scrollbar(table_frame, orient="vertical", command=canvas.yview)
        table = tk.Frame(canvas, bg=BACKGROUND)
        window_id = canvas.create_window((0, 0), window=table, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.comparison_canvas = canvas

        def resize_table(_event: tk.Event) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(window_id, width=canvas.winfo_width())

        table.bind("<Configure>", resize_table)
        canvas.bind("<Configure>", resize_table)
        canvas.bind("<MouseWheel>", self._scroll_comparison)
        table.bind("<MouseWheel>", self._scroll_comparison)

        labels = [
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
        ]
        table.grid_columnconfigure(0, weight=1, minsize=145)
        for column, selection in enumerate(selections, start=1):
            table.grid_columnconfigure(column, weight=2, minsize=180)
            self._render_car_header(table, column, selection)

        for row_index, label in enumerate(labels, start=1):
            label_cell = tk.Frame(table, bg=SOFT, padx=12, pady=12)
            label_cell.grid(row=row_index, column=0, sticky="nsew", padx=(0, 1), pady=(0, 1))
            tk.Label(
                label_cell,
                text=label,
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=SOFT,
                anchor="w",
            ).pack(fill="both", expand=True, anchor="w")

            for column, selection in enumerate(selections, start=1):
                car = selection["car"]
                value = self._comparison_value(label, selection, car)
                cell = tk.Frame(table, bg=CARD, padx=12, pady=12)
                cell.grid(
                    row=row_index,
                    column=column,
                    sticky="nsew",
                    padx=(0, 1),
                    pady=(0, 1),
                )
                tk.Label(
                    cell,
                    text=value,
                    font=("Arial", 9, "bold" if label == "PRICE" else "normal"),
                    fg=INK,
                    bg=CARD,
                    wraplength=240,
                    justify="left",
                    anchor="w",
                ).pack(fill="both", expand=True, anchor="w")

        action_row = len(labels) + 1
        empty_label = tk.Frame(table, bg=BACKGROUND)
        empty_label.grid(row=action_row, column=0)
        for column, selection in enumerate(selections, start=1):
            actions = tk.Frame(table, bg=BACKGROUND, pady=10)
            actions.grid(row=action_row, column=column, sticky="ew", padx=(0, 12))
            actions.grid_columnconfigure(0, weight=1)
            tk.Button(
                actions,
                text="RESERVE VEHICLE",
                font=("Arial", 9, "bold"),
                fg="white",
                bg=INK,
                activebackground="#263746",
                activeforeground="white",
                relief="flat",
                bd=0,
                cursor="hand2",
                pady=10,
                command=lambda selected=selection: on_book(selected),
            ).grid(row=0, column=0, sticky="ew")
            tk.Button(
                actions,
                text="REMOVE",
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=BACKGROUND,
                activebackground=BACKGROUND,
                activeforeground=INK,
                relief="flat",
                bd=0,
                cursor="hand2",
                pady=7,
                command=lambda selected=selection: on_remove(selected),
            ).grid(row=1, column=0, sticky="ew", pady=(3, 0))

    def _render_car_header(
        self,
        table: tk.Frame,
        column: int,
        selection: dict[str, Any],
    ) -> None:
        car = selection["car"]
        header = tk.Frame(table, bg=CARD, padx=12, pady=12)
        header.grid(row=0, column=column, sticky="nsew", padx=(0, 1), pady=(0, 1))
        header.grid_columnconfigure(0, weight=1)
        photo = load_car_image(
            car,
            size=(220, 100),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=selection.get("carColour"),
        )
        if photo is not None:
            image = tk.Label(header, image=photo, bg=IMAGE_BACKGROUND)
            image.image = photo
            image.pack(fill="x", pady=(0, 8))
        else:
            tk.Label(
                header,
                text="IMAGE UNAVAILABLE",
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=IMAGE_BACKGROUND,
                height=5,
            ).pack(fill="x", pady=(0, 8))
        tk.Label(
            header,
            text=str(car.get("model", "Car")),
            font=("Georgia", 13, "bold"),
            fg=INK,
            bg=CARD,
            wraplength=230,
            justify="left",
        ).pack(anchor="w")
        tk.Label(
            header,
            text=str(car.get("displayPrice", format_price(car.get("price", "")))),
            font=("Arial", 10, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).pack(anchor="w", pady=(3, 0))

    @staticmethod
    def _comparison_value(
        label: str,
        selection: dict[str, Any],
        car: dict[str, Any],
    ) -> str:
        if label == "EXTERIOR":
            return str(selection["carColour"])
        if label == "INTERIOR":
            return str(selection["seatColour"])
        if label == "WHEELS":
            return str(selection["tyreSize"])
        if label == "DIMENSIONS":
            return str(car.get("dimensions", "Not listed"))
        if label == "HIGHLIGHTS":
            features = car.get("features", [])
            return " · ".join(str(feature) for feature in features) or "Not listed"
        if label == "POWERTRAIN":
            return str(car.get("engine", "Not listed"))
        if label == "EFFICIENCY":
            return str(car.get("mileage", "Not listed"))
        if label == "TOP SPEED":
            return str(car.get("highestSpeed", "Not listed"))
        if label == "PRICE":
            return str(car.get("displayPrice", format_price(car.get("price", ""))))
        return str(car.get("category", "Not listed"))

    def _scroll_comparison(self, event: tk.Event) -> None:
        self.comparison_canvas.yview_scroll(-int(event.delta / 120), "units")
