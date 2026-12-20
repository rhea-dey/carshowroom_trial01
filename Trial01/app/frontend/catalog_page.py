import tkinter as tk
from typing import Any, Callable
from PIL import ImageTk

from app.backend.backend_service import backendservice
from app.frontend.assets.catalog_assets import (
    default_car_colour,
    format_price,
    load_car_image,
)
from app.frontend.assets.theme import COLORS, COMPONENT_SIZES, FONTS

class CatalogPage(tk.Frame):
    '''CatalogPage shows all cars as clickable cards with a search box. It
    loads the cars from the backend service and keeps track of the cars
    ticked for comparison.'''

    def __init__(
        self,
        parent: tk.Misc,
        selections: list[dict[str, Any]],
        on_car_selected: Callable[[dict[str, Any]], None],
        on_add_selection: Callable[[dict[str, Any]], None],
        on_remove_selection: Callable[[dict[str, Any]], None],
        on_compare_selections: Callable[[], None],
    ):
        '''Saves the callbacks, builds the page and loads the car cards.'''
        super().__init__(parent, bg=COLORS["background"])
        self.image_references: list[ImageTk.PhotoImage] = []
        self.selection_image_references: list[ImageTk.PhotoImage] = []

        self.selections = selections
        self.on_car_selected = on_car_selected
        self.on_add_selection = on_add_selection
        self.on_remove_selection = on_remove_selection
        self.on_compare_selections = on_compare_selections

        view = tk.Frame(self, bg=COLORS["background"])
        view.pack(fill="both", expand=True)

        heading = tk.Frame(view, bg=COLORS["background"])
        heading.pack(fill="x", padx=28, pady=(22, 14))
        heading.grid_columnconfigure(0, weight=1)
        tk.Label(
            heading,
            text="THE COLLECTION",
            font=FONTS["text_medium_bold"],
            fg=COLORS["accent"],
            bg=COLORS["background"],
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            heading,
            text="Find your next drive",
            font=FONTS["page_title"],
            fg=COLORS["ink"],
            bg=COLORS["background"],
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

        self.search_frame = tk.Frame(heading, bg=COLORS["card"], padx=8, pady=6)
        self.search_frame.grid(row=0, column=1, rowspan=2, sticky="e")
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            self.search_frame,
            textvariable=self.search_var,
            font=FONTS["text_medium"],
            relief="flat",
            bd=0,
            fg=COLORS["ink"],
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            highlightcolor=COLORS["accent"],
            width=COMPONENT_SIZES["catalog_search_entry_width"],
        )
        self.search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=8,
            padx=(0, 8),
        )
        self.search_entry.bind(
            "<KeyRelease>",
            lambda _event: self._filter_catalog(),
        )
        tk.Button(
            self.search_frame,
            text="SEARCH",
            font=FONTS["text_small_bold"],
            fg=COLORS["white"],
            bg=COLORS["ink"],
            activebackground=COLORS["button_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=14,
            command=self._filter_catalog,
        ).pack(side="left", ipady=8)

        self.canvas_frame = tk.Frame(view, bg=COLORS["background"])
        self.canvas_frame.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        canvas = tk.Canvas(
            self.canvas_frame,
            bg=COLORS["background"],
            highlightthickness=0,
        )
        scrollbar = tk.Scrollbar(
            self.canvas_frame,
            orient="vertical",
            command=canvas.yview,
        )
        self.cards_frame = tk.Frame(canvas, bg=COLORS["background"])
        window_id = canvas.create_window(
            (0, 0),
            window=self.cards_frame,
            anchor="nw",
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.catalog_canvas = canvas

        def resize_cards(_event: tk.Event) -> None:
            '''Updates the scroll area and card width to fit the canvas.'''
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(window_id, width=canvas.winfo_width())

        self.cards_frame.bind("<Configure>", resize_cards)
        canvas.bind("<Configure>", resize_cards)
        canvas.bind("<MouseWheel>", self._scroll_catalog)
        self.cards_frame.bind("<MouseWheel>", self._scroll_catalog)

        self.compare_frame = tk.Frame(view, bg=COLORS["soft"], padx=14, pady=8)
        self.selection_icons_frame = tk.Frame(
            self.compare_frame,
            bg=COLORS["soft"],
        )
        self.selection_icons_frame.pack(fill="x", expand=True, pady=2)
        self.selection_button = tk.Button(
            self.selection_icons_frame,
            text="COMPARE SELECTION (0/3)",
            font=FONTS["text_small_bold"],
            fg=COLORS["white"],
            bg=COLORS["ink"],
            activebackground=COLORS["button_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=16,
            pady=9,
            command=self.on_compare_selections,
        )
        self.selection_button.pack(side="right", padx=8, pady=2)
        self._update_selection_button()

        self.catalog = backendservice.fetch_catalog()["cars"]
        self._render_cards(self.catalog)

    def _filter_catalog(self) -> None:
        '''Shows only the cars whose details contain the search text.'''
        query = self.search_var.get().strip().lower()
        visible_cars = [
            car for car in self.catalog if query in self._car_text(car).lower()
        ]
        self._render_cards(visible_cars)

    def _render_cards(self, cars: list[dict[str, Any]]) -> None:
        '''Clears the old cards and lays out the given cars in a grid of 3.'''
        for child in self.cards_frame.winfo_children():
            child.destroy()
        self.image_references.clear()
        self.selection_image_references.clear()

        for index, car in enumerate(cars):
            row, column = divmod(index, 3)
            self._create_card(car, row, column)
        for column in range(3):
            self.cards_frame.grid_columnconfigure(column, weight=1)

    def _create_card(self, car: dict[str, Any], row: int, column: int) -> None:
        '''Builds one car card with its image, details and compare checkbox.'''
        card = tk.Frame(
            self.cards_frame,
            bg=COLORS["card"],
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            cursor="hand2",
        )
        card.grid(
            row=row,
            column=column,
            padx=(0 if column == 0 else 14, 0 if column == 2 else 14),
            pady=14,
            sticky="nsew",
        )
        card.configure(width=310, height=350)

        image_box = tk.Frame(
            card,
            bg=COLORS["image_background"],
            width=300,
            height=190,
        )
        image_box.pack(fill="x", padx=10, pady=(10, 8))
        image_box.pack_propagate(False)
        photo = load_car_image(
            car,
            size=(300, 190),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
        )
        if photo:
            image_label = tk.Button(
                image_box,
                image=photo,
                bg=COLORS["image_background"],
                activebackground=COLORS["image_background"],
                relief="flat",
                bd=0,
                cursor="hand2",
                command=lambda selected=car: self.on_car_selected(selected),
            )
            image_label.pack(fill="both", expand=True)

        tk.Label(
            card,
            text=car.get("model", "Unknown model"),
            anchor="w",
            bg=COLORS["card"],
            fg=COLORS["ink"],
            font=FONTS["card_title"],
        ).pack(fill="x", padx=14, pady=(4, 3))
        tk.Label(
            card,
            text=car.get("displayPrice", format_price(car.get("price", ""))),
            anchor="w",
            bg=COLORS["card"],
            fg=COLORS["ink"],
            font=FONTS["text_large_bold"],
        ).pack(fill="x", padx=14, pady=3)
        tk.Label(
            card,
            text=str(car.get("category", "Car")).upper(),
            anchor="w",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONTS["label_small"],
        ).pack(fill="x", padx=14, pady=(2, 12))

        self._bind_click(
            card,
            lambda selected=car: self.on_car_selected(selected),
        )
        selected = self._find_selection(car)
        selection_var = tk.BooleanVar(value=selected is not None)
        selection_checkbox = tk.Checkbutton(
            card,
            variable=selection_var,
            bg=COLORS["card"],
            activebackground=COLORS["card"],
            selectcolor=COLORS["card"],
            fg=COLORS["ink"],
            command=lambda: self._toggle_selection(car, selection_var),
        )
        selection_checkbox.place(relx=1.0, x=-12, y=12, anchor="ne")
        selection_checkbox.bind("<MouseWheel>", self._scroll_catalog)

    def _toggle_selection(
        self,
        car: dict[str, Any],
        selection_var: tk.BooleanVar,
    ) -> None:
        '''Adds or removes the car from the comparison when ticked.'''
        selection = self._find_selection(car)
        if selection_var.get() and selection is None:
            self.on_add_selection(
                {
                    "car": car,
                    "carColour": default_car_colour(car),
                    "seatColour": "Black",
                    "tyreSize": "16 Inch",
                }
            )
        elif not selection_var.get() and selection is not None:
            self.on_remove_selection(selection)

        selection_var.set(self._find_selection(car) is not None)
        self._update_selection_button()

    def _find_selection(self, car: dict[str, Any]) -> dict[str, Any] | None:
        '''Returns the saved selection for this car, or None if missing.'''
        car_id = car.get("carId")
        return next(
            (
                selection
                for selection in self.selections
                if selection["car"].get("carId") == car_id
            ),
            None,
        )

    def _bind_click(
        self,
        widget: tk.Misc,
        callback: Callable[[], None],
    ) -> None:
        '''Makes a widget and its children run the callback when clicked.'''
        if isinstance(widget, (tk.Button, tk.Checkbutton)):
            widget.bind("<MouseWheel>", self._scroll_catalog)
            return
        widget.bind("<Button-1>", lambda _event: callback())
        widget.bind("<MouseWheel>", self._scroll_catalog)
        for child in widget.winfo_children():
            self._bind_click(child, callback)

    def _scroll_catalog(self, event: tk.Event) -> None:
        '''Scrolls the catalog up or down when the mouse wheel moves.'''
        self.catalog_canvas.yview_scroll(-int(event.delta / 120), "units")

    @staticmethod
    def _car_text(car: dict[str, Any]) -> str:
        '''Returns all the values of a car joined into one search text.'''
        return " ".join(str(value) for value in car.values())

    def _update_selection_button(self) -> None:
        '''Refreshes the compare button and the icons of selected cars.'''
        selection_count = len(self.selections)
        self.selection_button.configure(
            text=f"COMPARE SELECTION ({selection_count}/3)",
            state="normal",
        )
        for child in self.selection_icons_frame.winfo_children():
            if child is not self.selection_button:
                child.destroy()
        self.selection_image_references.clear()

        if not selection_count:
            self.compare_frame.pack_forget()
            return

        for selection in self.selections:
            car = selection["car"]
            icon = tk.Frame(self.selection_icons_frame, bg=COLORS["soft"])
            icon.pack(side="left", padx=8)
            photo = load_car_image(
                car,
                size=(72, 48),
                master=self.winfo_toplevel(),
                image_references=self.selection_image_references,
                colour=selection.get("carColour"),
            )
            if photo is not None:
                image_label = tk.Label(icon, image=photo, bg=COLORS["soft"])
                setattr(image_label, "image", photo)
                image_label.pack()
            else:
                tk.Label(
                    icon,
                    text="CAR",
                    width=9,
                    height=2,
                    bg=COLORS["image_background"],
                    font=FONTS["text_bold"],
                ).pack()
            tk.Label(
                icon,
                text=str(car.get("model", "Car")),
                bg=COLORS["soft"],
                fg=COLORS["ink"],
                font=FONTS["text_small"],
            ).pack()
        self.compare_frame.pack(fill="x", padx=28, pady=(0, 14))