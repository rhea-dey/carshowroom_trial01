import tkinter as tk
from typing import Any, Callable
from PIL import ImageTk

from app.backend.backend_service import backendservice
from app.frontend.assets.catalog_assets import (
    car_colours,
    colour_value,
    default_car_colour,
    format_price,
    load_car_image,
)
from app.frontend.assets.theme import COLORS, FONTS

class CarDetailsPage(tk.Frame):
    '''CarDetailsPage shows one car with its image, specs and options. It
    loads extra details from the backend service and lets the user pick
    colours and wheels before reserving or comparing.'''

    def __init__(
        self,
        parent: tk.Misc,
        car: dict[str, Any],
        on_back: Callable[[], None],
        on_add_selection: Callable[[dict[str, Any]], None],
        on_book: Callable[[dict[str, Any]], None],
    ):
        '''Fetches the car details, sets default options and builds the page.'''
        super().__init__(parent, bg=COLORS["background"])
        car_detail = backendservice.fetch_car_detail(str(car.get("carId", "")))
        self.car = {**car, **car_detail}
        self.image_references: list[ImageTk.PhotoImage] = []
        self.selected_colour = default_car_colour(self.car)
        self.selected_seat_colour = "Black"
        self.selected_tyre_size = "16 Inch"
        self.on_back = on_back
        self.on_add_selection = on_add_selection
        self.on_book = on_book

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
            command=self.on_back,
        ).pack(side="right")

        content = tk.Frame(self, bg=COLORS["background"])
        content.pack(fill="both", expand=True, padx=28, pady=(8, 24))
        content.grid_columnconfigure(0, weight=78)
        content.grid_columnconfigure(1, weight=22, minsize=240)
        content.grid_rowconfigure(0, weight=1)

        showcase = tk.Frame(content, bg=COLORS["background"])
        showcase.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        showcase.grid_rowconfigure(1, weight=1)
        showcase.grid_columnconfigure(0, weight=1)

        title = tk.Frame(showcase, bg=COLORS["background"])
        title.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        title.grid_columnconfigure(0, weight=1)
        tk.Label(
            title,
            text=str(self.car.get("model", "<Car Model>")),
            font=FONTS["page_title"],
            fg=COLORS["ink"],
            bg=COLORS["background"],
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            title,
            text=str(self.car.get("category", "<Car Category>")).upper(),
            font=FONTS["text_small_bold"],
            fg=COLORS["accent"],
            bg=COLORS["background"],
        ).grid(row=1, column=0, sticky="w", pady=(0, 4))
        tk.Label(
            title,
            text=str(
                self.car.get(
                    "displayPrice",
                    format_price(self.car.get("price", "")),
                )
            ),
            font=FONTS["price"],
            fg=COLORS["ink"],
            bg=COLORS["background"],
        ).grid(row=1, column=1, sticky="e", padx=(12, 0))

        self.detail_image_box = tk.Frame(
            showcase,
            bg=COLORS["image_background"],
            highlightthickness=1,
            highlightbackground=COLORS["line"],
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
                font=FONTS["text_bold"],
                fg=COLORS["muted"],
                bg=COLORS["image_background"],
            ).pack(expand=True)

        customization = tk.Frame(showcase, bg=COLORS["card"], padx=20, pady=14)
        customization.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        customization.grid_columnconfigure(0, weight=5)
        customization.grid_columnconfigure(1, weight=3)
        customization.grid_columnconfigure(2, weight=2)
        tk.Label(
            customization,
            text="PERSONALIZE YOUR VEHICLE",
            font=FONTS["text_bold"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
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

        specs = tk.Frame(content, bg=COLORS["card"], padx=18, pady=18)
        specs.grid(row=0, column=1, sticky="nsew")
        specs.grid_columnconfigure(0, weight=1)
        specs.grid_rowconfigure(6, weight=1)
        self._render_specs(specs)
        actions = tk.Frame(specs, bg=COLORS["card"])
        actions.grid(row=7, column=0, sticky="ew", pady=(18, 0))
        actions.grid_columnconfigure(0, weight=1)
        tk.Button(
            actions,
            text="RESERVE THIS VEHICLE",
            font=FONTS["text_bold"],
            fg=COLORS["white"],
            bg=COLORS["ink"],
            activebackground=COLORS["button_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            bd=0,
            anchor="center",
            justify="center",
            cursor="hand2",
            pady=12,
            command=lambda: self.on_book(self._current_configuration()),
        ).grid(row=0, column=0, sticky="ew")
        tk.Button(
            actions,
            text="ADD TO COMPARISON",
            font=FONTS["text_small_bold"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
            activebackground=COLORS["soft_active_background"],
            activeforeground=COLORS["accent"],
            relief="flat",
            bd=0,
            anchor="center",
            justify="center",
            cursor="hand2",
            pady=10,
            command=lambda: self.on_add_selection(
                self._current_configuration()
            ),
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
        '''Adds a titled group of radio buttons or colour swatches.'''
        section = tk.Frame(parent, bg=COLORS["card"])
        section.grid(row=1, column=column, padx=(0, 12), sticky="nw")
        tk.Label(
            section,
            text=title,
            font=FONTS["label_small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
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
                    font=FONTS["text_small"],
                    fg=COLORS["ink"],
                    bg=COLORS["card"],
                    activebackground=COLORS["card"],
                    selectcolor=COLORS["card"],
                    command=lambda value=option: self._select_option(
                        variable, value, on_change
                    ),
                ).pack(anchor="w")
            return

        swatches: list[tuple[str, tk.Button]] = []
        swatch_row = tk.Frame(section, bg=COLORS["card"])
        swatch_row.pack(anchor="w")
        selected_label = tk.Label(
            swatch_row.master,
            text=variable.get(),
            font=FONTS["text_small"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
        )
        selected_label.pack(anchor="w", pady=(4, 0))

        def select_colour(value: str) -> None:
            '''Selects a swatch, highlights it and shows its name.'''
            self._select_option(variable, value, on_change)
            for swatch_value, button in swatches:
                button.configure(
                    relief="sunken" if swatch_value == value else "flat",
                    bd=2 if swatch_value == value else 0,
                )
            selected_label.configure(text=value)

        for option in options:
            swatch = tk.Button(
                swatch_row,
                text="",
                width=2,
                height=1,
                bg=colour_value(option),
                activebackground=colour_value(option),
                relief="sunken" if option == variable.get() else "flat",
                bd=2 if option == variable.get() else 0,
                highlightthickness=1,
                highlightbackground=COLORS["line"],
                cursor="hand2",
                command=lambda value=option: select_colour(value),
            )
            swatch.pack(side="left", padx=(0, 5), pady=2)
            swatch.bind(
                "<Enter>",
                lambda _event, value=option: self._show_status(value),
            )
            swatches.append((option, swatch))

    def _select_option(
        self,
        variable: tk.StringVar,
        value: str,
        on_change: Callable[[str], None] | None,
    ) -> None:
        '''Stores the chosen value and calls the change handler if given.'''
        variable.set(value)
        if on_change:
            on_change(value)

    def _change_car_colour(self, colour: str) -> None:
        '''Saves the new car colour and swaps the picture to match it.'''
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
        '''Saves the chosen seat colour.'''
        self.selected_seat_colour = colour

    def _change_tyre_size(self, size: str) -> None:
        '''Saves the chosen tyre size.'''
        self.selected_tyre_size = size

    def _current_configuration(self) -> dict[str, Any]:
        '''Returns the car with the colours and tyre size picked so far.'''
        return {
            "car": self.car,
            "carColour": self.selected_colour,
            "seatColour": self.selected_seat_colour,
            "tyreSize": self.selected_tyre_size,
        }

    def _render_specs(self, parent: tk.Frame) -> None:
        '''Draws the car description, spec rows and highlights in the panel.'''
        tk.Label(
            parent,
            text="VEHICLE OVERVIEW",
            font=FONTS["text_large_bold"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            parent,
            text=str(
                self.car.get("description") or "Description not available."
            ),
            font=FONTS["text"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
            wraplength=220,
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
            section = tk.Frame(parent, bg=COLORS["card"])
            section.grid(row=index, column=0, sticky="ew", pady=(0, 12))
            section.grid_columnconfigure(0, weight=1)
            tk.Label(
                section,
                text=label,
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).grid(row=0, column=0, sticky="w")
            tk.Label(
                section,
                text=str(value),
                font=FONTS["text"],
                fg=COLORS["ink"],
                bg=COLORS["card"],
                wraplength=220,
                justify="left",
                anchor="w",
            ).grid(row=1, column=0, sticky="w", pady=(3, 0))
            tk.Frame(section, bg=COLORS["line"], height=1).grid(
                row=2, column=0, sticky="ew", pady=(10, 0)
            )

        features = self.car.get("features", [])
        if features:
            feature_panel = tk.Frame(parent, bg=COLORS["card"])
            feature_panel.grid(row=6, column=0, sticky="new", pady=(2, 0))
            tk.Label(
                feature_panel,
                text="HIGHLIGHTS",
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(anchor="w", pady=(0, 5))
            tk.Label(
                feature_panel,
                text="  ·  ".join(str(feature) for feature in features),
                font=FONTS["text_small"],
                fg=COLORS["ink"],
                bg=COLORS["card"],
                wraplength=220,
                justify="left",
            ).pack(anchor="w")

    def _set_detail_image(self, photo: ImageTk.PhotoImage) -> None:
        '''Replaces whatever is in the image box with the given photo.'''
        for child in self.detail_image_box.winfo_children():
            child.destroy()
        label = tk.Label(
            self.detail_image_box,
            image=photo,
            bg=COLORS["image_background"],
        )
        setattr(label, "image", photo)
        label.pack(fill="both", expand=True)

    def _show_status(self, _value: str) -> None:
        '''Sets the mouse pointer to a normal arrow when hovering a swatch.'''
        self.configure(cursor="arrow")