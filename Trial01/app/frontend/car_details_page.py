import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from app.frontend.catalog_assets import ACCENT, PANEL, car_colours, colour_value, load_car_image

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
        super().__init__(parent, bg="white")
        self.car = car
        self.image_references: list[ImageTk.PhotoImage] = []
        self.selected_colour = str(car.get("specs", {}).get("color", "Black"))
        self.selected_seat_colour = "Black"
        self.selected_tyre_size = "16 Inch"
        self.on_back = on_back
        self.on_add_selection = on_add_selection
        self.on_book = on_book

        tk.Button(
            self,
            text="<- Back to catalog",
            font=("Arial", 12),
            command=self.on_back,
        ).pack(anchor="w", padx=18, pady=12)

        content = tk.Frame(self, bg="white")
        content.pack(fill="both", expand=True)
        main = tk.Frame(content, bg="white")
        main.pack(side="left", fill="both", expand=True)
        specs = tk.Frame(content, bg=PANEL, width=300, padx=18, pady=18)
        specs.pack(side="right", fill="y")
        specs.pack_propagate(False)

        tk.Label(
            main,
            text=str(car.get("model", "Car")).upper(),
            font=("Arial", 28, "bold"),
            bg="white",
        ).pack(anchor="w", padx=24, pady=(10, 4))
        self.detail_image_box = tk.Frame(main, bg="white", height=620)
        self.detail_image_box.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        self.detail_image_box.pack_propagate(False)
        photo = self._load_image(size=(1100, 620), colour=self.selected_colour)
        if photo:
            self._set_detail_image(photo)

        customization = tk.Frame(main, bg=PANEL, padx=24, pady=14, height=190)
        customization.pack(fill="x", side="bottom", padx=24, pady=(10, 0))
        customization.pack_propagate(False)
        tk.Label(
            customization,
            text="CUSTOMIZING PANEL",
            font=("Arial", 22, "bold"),
            bg=PANEL,
        ).pack()
        controls = tk.Frame(customization, bg=PANEL)
        controls.pack(fill="x", pady=8)
        self._add_options(
            controls,
            "CAR COLOUR",
            car_colours(car),
            0,
            on_change=self._change_car_colour,
            selected_value=self.selected_colour,
        )
        self._add_options(
            controls,
            "SEAT COLOUR",
            ["Black", "White", "Tan"],
            1,
            on_change=self._change_seat_colour,
            selected_value=self.selected_seat_colour,
        )
        self._add_options(
            controls,
            "TYRE SIZE",
            ["16 Inch", "17 Inch"],
            2,
            radio=True,
            on_change=self._change_tyre_size,
            selected_value=self.selected_tyre_size,
        )
        actions = tk.Frame(customization, bg=PANEL)
        actions.pack()
        tk.Button(
            actions,
            text="Book",
            font=("Arial", 14, "bold"),
            bg="#76d65b",
            padx=18,
            pady=6,
            command=lambda: self.on_book(self._current_configuration()),
        ).pack(side="left", padx=8)
        tk.Button(
            actions,
            text="Add to comparision",
            font=("Arial", 16, "bold"),
            bg=ACCENT,
            padx=22,
            pady=8,
            command=lambda: self.on_add_selection(self._current_configuration()),
        ).pack(side="left", padx=8)

        self._render_specs(specs)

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
        section = tk.Frame(parent, bg=PANEL)
        section.grid(row=0, column=column, padx=20, sticky="n")
        tk.Label(section, text=title, font=("Arial", 14), bg=PANEL).pack(anchor="w")
        variable = tk.StringVar(value=selected_value or options[0])
        for option in options:
            if radio:
                tk.Radiobutton(
                    section,
                    text=option,
                    variable=variable,
                    value=option,
                    bg=PANEL,
                    activebackground=PANEL,
                    command=lambda value=option: self._select_option(
                        variable, value, on_change
                    ),
                ).pack(anchor="w")
            else:
                swatch = tk.Button(
                    section,
                    text="",
                    width=4,
                    height=2,
                    bg=colour_value(option),
                    activebackground=colour_value(option),
                    relief="raised",
                    command=lambda value=option: self._select_option(
                        variable, value, on_change
                    ),
                )
                swatch.pack(side="left", padx=3, pady=8)
                swatch.bind(
                    "<Enter>",
                    lambda _event, value=option: self._show_status(value),
                )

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
        photo = self._load_image(size=(1100, 620), colour=colour)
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
        details = self.car.get("details", {})
        tk.Label(
            parent,
            text="Specifications",
            font=("Arial", 21, "bold"),
            bg=PANEL,
        ).pack(anchor="w", pady=(0, 12))
        rows = [
            ("Engine", self.car.get("specs", {}).get("engine", details.get("engine", "Not listed"))),
            ("Colour", self.car.get("specs", {}).get("color", "Not listed")),
            ("Dimensions", self.car.get("dimensions", details.get("dimensions", "Not listed"))),
            ("Mileage", self.car.get("mileage", details.get("mileage", "Not listed"))),
            ("Highest speed", self.car.get("highestSpeed", details.get("highestSpeed", "Not listed"))),
        ]
        for label, value in rows:
            tk.Label(parent, text=label, font=("Arial", 14, "bold"), bg=PANEL).pack(
                anchor="w", pady=(8, 0)
            )
            tk.Label(
                parent,
                text=str(value),
                font=("Arial", 13),
                bg=PANEL,
                wraplength=235,
                justify="left",
            ).pack(anchor="w")
        features = self.car.get("features", details.get("features", []))
        if features:
            tk.Label(
                parent,
                text="Features",
                font=("Arial", 14, "bold"),
                bg=PANEL,
            ).pack(anchor="w", pady=(10, 0))
            tk.Label(
                parent,
                text="\n".join(f"- {feature}" for feature in features),
                font=("Arial", 13),
                bg=PANEL,
                justify="left",
                wraplength=235,
            ).pack(anchor="w")

    def _load_image(
        self,
        size: tuple[int, int],
        colour: str | None = None,
    ) -> ImageTk.PhotoImage | None:
        return load_car_image(
            self.car,
            size=size,
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=colour,
        )

    def _set_detail_image(self, photo: ImageTk.PhotoImage) -> None:
        for child in self.detail_image_box.winfo_children():
            child.destroy()
        label = tk.Label(self.detail_image_box, image=photo, bg="white")
        label.image = photo
        label.pack(fill="both", expand=True)

    def _show_status(self, _value: str) -> None:
        self.configure(cursor="arrow")