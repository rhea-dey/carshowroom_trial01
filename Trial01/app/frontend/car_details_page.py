import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from app.backend.backend_service import backendservice
from app.frontend.catalog_assets import (
    car_colours,
    colour_value,
    default_car_colour,
    format_price,
    load_car_image,
)
from app.frontend.theme import (
    ACCENT,
    BACKGROUND,
    CARD,
    IMAGE_BACKGROUND,
    INK,
    LINE,
    MUTED,
    SOFT,
)


class CarDetailsPage(tk.Frame):
    """Car specifications and customization controls."""

    def __init__(
        self,
        parent: tk.Misc,
        car: dict[str, Any],
        on_back: Callable[[], None],
        on_add_selection: Callable[[dict[str, Any]], None],
        on_book: Callable[[dict[str, Any]], None],
    ):
        super().__init__(parent, bg=BACKGROUND)
        car_detail = backendservice.fetch_car_detail(str(car.get("carId", "")))
        self.car = {**car, **car_detail}
        self.image_references: list[ImageTk.PhotoImage] = []
        self.selected_colour = default_car_colour(self.car)
        self.selected_seat_colour = "Black"
        self.selected_tyre_size = "16 Inch"
        self.on_back = on_back
        self.on_add_selection = on_add_selection
        self.on_book = on_book

        navigation = tk.Frame(self, bg=BACKGROUND)
        navigation.pack(fill="x", padx=28, pady=(14, 4))
        tk.Button(
            navigation,
            text="‹   BACK TO COLLECTION",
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
            command=self.on_back,
        ).pack(side="right")
        tk.Label(
            navigation,
            text=str(self.car.get("carId", "")).upper(),
            font=("Arial", 9, "bold"),
            fg=MUTED,
            bg=BACKGROUND,
        ).pack(side="left")

        content = tk.Frame(self, bg=BACKGROUND)
        content.pack(fill="both", expand=True, padx=28, pady=(8, 24))
        content.grid_columnconfigure(0, weight=7, uniform="details")
        content.grid_columnconfigure(1, weight=3, minsize=300, uniform="details")
        content.grid_rowconfigure(0, weight=1)

        showcase = tk.Frame(content, bg=BACKGROUND)
        showcase.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        showcase.grid_rowconfigure(1, weight=1)
        showcase.grid_columnconfigure(0, weight=1)

        title = tk.Frame(showcase, bg=BACKGROUND)
        title.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        title.grid_columnconfigure(0, weight=1)
        tk.Label(
            title,
            text=str(self.car.get("category", "THE COLLECTION")).upper(),
            font=("Arial", 9, "bold"),
            fg=ACCENT,
            bg=BACKGROUND,
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(
            title,
            text=str(self.car.get("model", "Car")),
            font=("Georgia", 27, "bold"),
            fg=INK,
            bg=BACKGROUND,
        ).grid(row=1, column=0, sticky="w")
        tk.Label(
            title,
            text=str(self.car.get("displayPrice", format_price(self.car.get("price", "")))),
            font=("Arial", 17, "bold"),
            fg=INK,
            bg=BACKGROUND,
        ).grid(row=1, column=1, sticky="e", padx=(12, 0))

        self.detail_image_box = tk.Frame(
            showcase,
            bg=IMAGE_BACKGROUND,
            highlightthickness=1,
            highlightbackground=LINE,
        )
        self.detail_image_box.grid(row=1, column=0, sticky="nsew")
        photo = load_car_image(
            self.car,
            size=(1100, 540),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=self.selected_colour,
        )
        if photo:
            self._set_detail_image(photo)
        else:
            tk.Label(
                self.detail_image_box,
                text="IMAGE UNAVAILABLE",
                font=("Arial", 10, "bold"),
                fg=MUTED,
                bg=IMAGE_BACKGROUND,
            ).pack(expand=True)

        customization = tk.Frame(showcase, bg=CARD, padx=20, pady=14)
        customization.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        customization.grid_columnconfigure(0, weight=5)
        customization.grid_columnconfigure(1, weight=3)
        customization.grid_columnconfigure(2, weight=2)
        tk.Label(
            customization,
            text="PERSONALIZE YOUR VEHICLE",
            font=("Arial", 10, "bold"),
            fg=INK,
            bg=CARD,
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))
        self._add_options(
            customization,
            "EXTERIOR",
            car_colours(self.car),
            0,
            on_change=self._change_car_colour,
            selected_value=self.selected_colour,
        )
        self._add_options(
            customization,
            "INTERIOR",
            ["Black", "White", "Tan"],
            1,
            on_change=self._change_seat_colour,
            selected_value=self.selected_seat_colour,
        )
        self._add_options(
            customization,
            "WHEELS",
            ["16 Inch", "17 Inch"],
            2,
            radio=True,
            on_change=self._change_tyre_size,
            selected_value=self.selected_tyre_size,
        )

        specs = tk.Frame(content, bg=CARD, padx=22, pady=22)
        specs.grid(row=0, column=1, sticky="nsew")
        specs.grid_rowconfigure(6, weight=1)
        self._render_specs(specs)
        actions = tk.Frame(specs, bg=CARD)
        actions.grid(row=7, column=0, sticky="ew", pady=(18, 0))
        actions.grid_columnconfigure(0, weight=1)
        tk.Button(
            actions,
            text="RESERVE THIS VEHICLE",
            font=("Arial", 10, "bold"),
            fg="white",
            bg=INK,
            activebackground="#263746",
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            pady=12,
            command=lambda: self.on_book(self._current_configuration()),
        ).grid(row=0, column=0, sticky="ew")
        tk.Button(
            actions,
            text="ADD TO COMPARISON",
            font=("Arial", 9, "bold"),
            fg=ACCENT,
            bg=CARD,
            activebackground="#f2f7f8",
            activeforeground=ACCENT,
            relief="flat",
            bd=0,
            cursor="hand2",
            pady=10,
            command=lambda: self.on_add_selection(self._current_configuration()),
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _add_options(
        self,
        parent: tk.Frame,
        title: str,
        options: list[str],
        column: int,
        radio: bool = False,
        on_change: Callable[[str], None] | None = None,
        selected_value: str | None = None,
    ) -> None:
        section = tk.Frame(parent, bg=CARD)
        section.grid(row=1, column=column, padx=(0, 12), sticky="nw")
        tk.Label(
            section,
            text=title,
            font=("Arial", 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", pady=(0, 6))
        variable = tk.StringVar(value=selected_value or options[0])

        if radio:
            for option in options:
                selected = option == variable.get()
                tk.Radiobutton(
                    section,
                    text=option,
                    variable=variable,
                    value=option,
                    font=("Arial", 9),
                    fg=INK,
                    bg=CARD,
                    activebackground=CARD,
                    selectcolor=CARD,
                    command=lambda value=option: self._select_option(
                        variable, value, on_change
                    ),
                ).pack(anchor="w")
            return

        swatches: list[tuple[str, tk.Button]] = []

        def select_colour(value: str) -> None:
            self._select_option(variable, value, on_change)
            for swatch_value, button in swatches:
                button.configure(
                    relief="sunken" if swatch_value == value else "flat",
                    bd=2 if swatch_value == value else 0,
                )

        for option in options:
            swatch = tk.Button(
                section,
                text="",
                width=2,
                height=1,
                bg=colour_value(option),
                activebackground=colour_value(option),
                relief="sunken" if option == variable.get() else "flat",
                bd=2 if option == variable.get() else 0,
                highlightthickness=1,
                highlightbackground=LINE,
                cursor="hand2",
                command=lambda value=option: select_colour(value),
            )
            swatch.pack(side="left", padx=(0, 5), pady=2)
            swatch.bind("<Enter>", lambda _event, value=option: self._show_status(value))
            swatches.append((option, swatch))

    @staticmethod
    def _select_option(
        variable: tk.StringVar,
        value: str,
        on_change: Callable[[str], None] | None,
    ) -> None:
        variable.set(value)
        if on_change:
            on_change(value)

    def _change_car_colour(self, colour: str) -> None:
        self.selected_colour = colour
        photo = load_car_image(
            self.car,
            size=(1100, 540),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=colour,
        )
        if photo:
            self._set_detail_image(photo)

    def _change_seat_colour(self, colour: str) -> None:
        self.selected_seat_colour = colour

    def _change_tyre_size(self, size: str) -> None:
        self.selected_tyre_size = size

    def _current_configuration(self) -> dict[str, Any]:
        return {
            "car": self.car,
            "carColour": self.selected_colour,
            "seatColour": self.selected_seat_colour,
            "tyreSize": self.selected_tyre_size,
        }

    def _render_specs(self, parent: tk.Frame) -> None:
        tk.Label(
            parent,
            text="VEHICLE OVERVIEW",
            font=("Arial", 10, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            parent,
            text=str(self.car.get("description") or "Description not available."),
            font=("Arial", 10),
            fg=INK,
            bg=CARD,
            wraplength=280,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(5, 18))

        rows = [
            ("POWERTRAIN", self.car.get("engine", "Not listed")),
            ("EFFICIENCY", self.car.get("mileage", "Not listed")),
            ("TOP SPEED", self.car.get("highestSpeed", "Not listed")),
            ("DIMENSIONS", self.car.get("dimensions", "Not listed")),
        ]
        for index, (label, value) in enumerate(rows, start=2):
            section = tk.Frame(parent, bg=CARD)
            section.grid(row=index, column=0, sticky="ew", pady=(0, 12))
            section.grid_columnconfigure(0, weight=1)
            tk.Label(
                section,
                text=label,
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=CARD,
            ).grid(row=0, column=0, sticky="w")
            tk.Label(
                section,
                text=str(value),
                font=("Arial", 10),
                fg=INK,
                bg=CARD,
                wraplength=280,
                justify="left",
                anchor="w",
            ).grid(row=1, column=0, sticky="w", pady=(3, 0))
            tk.Frame(section, bg=LINE, height=1).grid(
                row=2, column=0, sticky="ew", pady=(10, 0)
            )

        features = self.car.get("features", [])
        if features:
            feature_panel = tk.Frame(parent, bg=CARD)
            feature_panel.grid(row=6, column=0, sticky="new", pady=(2, 0))
            tk.Label(
                feature_panel,
                text="HIGHLIGHTS",
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=CARD,
            ).pack(anchor="w", pady=(0, 5))
            tk.Label(
                feature_panel,
                text="  ·  ".join(str(feature) for feature in features),
                font=("Arial", 9),
                fg=INK,
                bg=CARD,
                wraplength=280,
                justify="left",
            ).pack(anchor="w")

    def _set_detail_image(self, photo: ImageTk.PhotoImage) -> None:
        for child in self.detail_image_box.winfo_children():
            child.destroy()
        label = tk.Label(self.detail_image_box, image=photo, bg=IMAGE_BACKGROUND)
        label.image = photo
        label.pack(fill="both", expand=True)

    def _show_status(self, _value: str) -> None:
        self.configure(cursor="arrow")
