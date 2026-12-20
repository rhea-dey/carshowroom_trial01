import tkinter as tk
from typing import Any, Callable
from PIL import ImageTk

from app.frontend.assets.catalog_assets import format_price, load_car_image
from app.frontend.assets.theme import COLORS, COMPARISON_LABELS, FONTS

class ComparisonPage(tk.Frame):
    '''ComparisonPage shows the chosen cars side by side in a table. It uses
    the selection data and the theme settings to build each column.'''

    def __init__(
        self,
        parent: tk.Misc,
        selections: list[dict[str, Any]],
        on_back: Callable[[], None],
        on_book: Callable[[dict[str, Any]], None],
        on_remove: Callable[[dict[str, Any]], None],
    ):
        '''Builds the comparison page with a table of cars and action buttons.'''
        super().__init__(parent, bg=COLORS["background"])
        self.image_references: list[ImageTk.PhotoImage] = []

        navigation = tk.Frame(self, bg=COLORS["background"])
        navigation.pack(fill="x", padx=28, pady=(14, 4))
        tk.Button(
            navigation,
            text="<   BACK TO COLLECTION",
            font=FONTS["text_bold"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
            activebackground=COLORS["soft_active_background"],
            activeforeground=COLORS["accent"],
            relief="solid",
            bd=1,
            padx=12,
            pady=6,
            cursor="hand2",
            command=on_back,
        ).pack(side="right")

        heading = tk.Frame(self, bg=COLORS["background"])
        heading.pack(fill="x", padx=28, pady=(14, 16))
        tk.Label(
            heading,
            text="SIDE BY SIDE",
            font=FONTS["text_small_bold"],
            fg=COLORS["accent"],
            bg=COLORS["background"],
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            heading,
            text="Compare your shortlist.",
            font=FONTS["page_title"],
            fg=COLORS["ink"],
            bg=COLORS["background"],
        ).pack(anchor="w")
        tk.Label(
            heading,
            text=(
                "Review up to three vehicles and their "
                "selected configurations  "
                f"·  {len(selections)}/3 selected"
            ),
            font=FONTS["text"],
            fg=COLORS["muted"],
            bg=COLORS["background"],
        ).pack(anchor="w", pady=(4, 0))

        if not selections:
            empty_state = tk.Frame(self, bg=COLORS["card"], padx=30, pady=28)
            empty_state.pack(fill="x", padx=28, pady=(0, 24))
            tk.Label(
                empty_state,
                text="Your comparison is empty.",
                font=FONTS["section_title"],
                fg=COLORS["ink"],
                bg=COLORS["card"],
            ).pack(anchor="w")
            tk.Label(
                empty_state,
                text=(
                    "Return to the collection and add vehicles to compare "
                    "their details."
                ),
                font=FONTS["text"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(anchor="w", pady=(6, 0))
            return

        table_frame = tk.Frame(self, bg=COLORS["background"])
        table_frame.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        canvas = tk.Canvas(
            table_frame,
            bg=COLORS["background"],
            highlightthickness=0,
        )
        scrollbar = tk.Scrollbar(
            table_frame,
            orient="vertical",
            command=canvas.yview,
        )
        table = tk.Frame(canvas, bg=COLORS["background"])
        window_id = canvas.create_window((0, 0), window=table, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.comparison_canvas = canvas

        def resize_table(_event: tk.Event) -> None:
            '''Updates the scroll area and table width when the size changes.'''
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(window_id, width=canvas.winfo_width())

        table.bind("<Configure>", resize_table)
        canvas.bind("<Configure>", resize_table)
        canvas.bind("<MouseWheel>", self._scroll_comparison)
        table.bind("<MouseWheel>", self._scroll_comparison)

        table.grid_columnconfigure(0, weight=1, minsize=145)
        for column, selection in enumerate(selections, start=1):
            table.grid_columnconfigure(column, weight=2, minsize=180)
            self._render_car_header(table, column, selection)

        for row_index, label in enumerate(COMPARISON_LABELS, start=1):
            label_cell = tk.Frame(table, bg=COLORS["soft"], padx=12, pady=12)
            label_cell.grid(
                row=row_index,
                column=0,
                sticky="nsew",
                padx=(0, 1),
                pady=(0, 1),
            )
            tk.Label(
                label_cell,
                text=label,
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["soft"],
                anchor="w",
            ).pack(fill="both", expand=True, anchor="w")

            for column, selection in enumerate(selections, start=1):
                car = selection["car"]
                value = self._comparison_value(label, selection, car)
                cell = tk.Frame(table, bg=COLORS["card"], padx=12, pady=12)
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
                    font=(
                        FONTS["text_small_bold"]
                        if label == "PRICE"
                        else FONTS["text_small"]
                    ),
                    fg=COLORS["ink"],
                    bg=COLORS["card"],
                    wraplength=240,
                    justify="left",
                    anchor="w",
                ).pack(fill="both", expand=True, anchor="w")

        action_row = len(COMPARISON_LABELS) + 1
        empty_label = tk.Frame(table, bg=COLORS["background"])
        empty_label.grid(row=action_row, column=0)
        for column, selection in enumerate(selections, start=1):
            actions = tk.Frame(table, bg=COLORS["background"], pady=10)
            actions.grid(
                row=action_row,
                column=column,
                sticky="ew",
                padx=(0, 12),
            )
            actions.grid_columnconfigure(0, weight=1)
            tk.Button(
                actions,
                text="RESERVE VEHICLE",
                font=FONTS["text_small_bold"],
                fg=COLORS["white"],
                bg=COLORS["ink"],
                activebackground=COLORS["button_active_background"],
                activeforeground=COLORS["white"],
                relief="flat",
                bd=0,
                cursor="hand2",
                pady=10,
                command=lambda selected=selection: on_book(selected),
            ).grid(row=0, column=0, sticky="ew")
            tk.Button(
                actions,
                text="REMOVE",
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["background"],
                activebackground=COLORS["background"],
                activeforeground=COLORS["ink"],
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
        '''Builds the top cell of a column with the car image, name and price.'''
        car = selection["car"]
        header = tk.Frame(table, bg=COLORS["card"], padx=12, pady=12)
        header.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0, 1),
            pady=(0, 1),
        )
        header.grid_columnconfigure(0, weight=1)
        photo = load_car_image(
            car,
            size=(220, 100),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=selection.get("carColour"),
        )
        if photo is not None:
            image = tk.Label(header, image=photo, bg=COLORS["image_background"])
            setattr(image, "image", photo)
            image.pack(fill="x", pady=(0, 8))
        else:
            tk.Label(
                header,
                text="IMAGE UNAVAILABLE",
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["image_background"],
                height=5,
            ).pack(fill="x", pady=(0, 8))
        tk.Label(
            header,
            text=str(car.get("model", "Car")),
            font=FONTS["comparison_title"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
            wraplength=230,
            justify="left",
        ).pack(anchor="w")
        tk.Label(
            header,
            text=str(
                car.get(
                    "displayPrice",
                    format_price(car.get("price", "")),
                )
            ),
            font=FONTS["text_bold"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
        ).pack(anchor="w", pady=(3, 0))

    def _comparison_value(
        self,
        label: str,
        selection: dict[str, Any],
        car: dict[str, Any],
    ) -> str:
        '''Returns the text to show in the table for the given row label.'''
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
            return (
                " · ".join(str(feature) for feature in features)
                or "Not listed"
            )
        if label == "POWERTRAIN":
            return str(car.get("engine", "Not listed"))
        if label == "EFFICIENCY":
            return str(car.get("mileage", "Not listed"))
        if label == "TOP SPEED":
            return str(car.get("highestSpeed", "Not listed"))
        if label == "PRICE":
            return str(
                car.get(
                    "displayPrice",
                    format_price(car.get("price", "")),
                )
            )
        return str(car.get("category", "Not listed"))

    def _scroll_comparison(self, event: tk.Event) -> None:
        '''Scrolls the comparison table up or down with the mouse wheel.'''
        self.comparison_canvas.yview_scroll(-int(event.delta / 120), "units")