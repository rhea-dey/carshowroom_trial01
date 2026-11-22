import tkinter as tk
from typing import Any, Callable

from PIL import ImageTk

from app.frontend.catalog_assets import ACCENT, format_price, load_car_image

class CatalogPage(tk.Frame):
    """Searchable catalog page with car cards."""

    def __init__(
        self,
        parent: tk.Misc,
        cars: list[dict[str, Any]],
        selections: list[dict[str, Any]],
        on_car_selected: Callable[[dict[str, Any]], None],
        on_compare: Callable[[], None],
        on_add_selection: Callable[[dict[str, Any]], None],
        on_remove_selection: Callable[[dict[str, Any]], None],
    ):
        super().__init__(parent, bg="white")
        self.image_references: list[ImageTk.PhotoImage] = []
        self.selection_image_references: list[ImageTk.PhotoImage] = []

        self.catalog = cars
        self.selections = selections
        self.on_car_selected = on_car_selected
        self.on_compare = on_compare
        self.on_add_selection = on_add_selection
        self.on_remove_selection = on_remove_selection

        view = tk.Frame(self, bg="white")
        view.pack(fill="both", expand=True)

        self.search_frame = tk.Frame(view, bg="white")
        self.search_frame.pack(fill="x", padx=24, pady=(28, 16))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(self.search_frame, textvariable=self.search_var, font=("Arial", 16), relief="solid",bd=2,)
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.search_entry.bind("<KeyRelease>", lambda _event: self._filter_catalog())
        tk.Button(self.search_frame, text="Search", font=("Arial", 13), bg=ACCENT, relief="flat", padx=18, command=self._filter_catalog,).pack(side="left", padx=(8, 0), ipady=7)

        self.compare_frame = tk.Frame(view, bg="#f1f8fb")
        self.selection_icons_frame = tk.Frame(self.compare_frame, bg="#f1f8fb")
        self.selection_icons_frame.pack(fill="x", expand=True, pady=6)
        self.selection_button = tk.Button(self.selection_icons_frame, text="Compare selection (0/3)", font=("Arial", 13, "bold"), bg="#66d9e8", relief="flat", padx=14, pady=6, command=self.on_compare, )
        self.selection_button.pack(side="right", padx=12, pady=2)

        self.canvas_frame = tk.Frame(view, bg="white")
        self.canvas_frame.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        canvas = tk.Canvas(self.canvas_frame, bg="white", highlightthickness=0)
        scrollbar = tk.Scrollbar(self.canvas_frame, orient="vertical", command=canvas.yview)
        self.cards_frame = tk.Frame(canvas, bg="white")
        window_id = canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.catalog_canvas = canvas

        def resize_cards(_event: tk.Event) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(window_id, width=canvas.winfo_width())

        self.cards_frame.bind("<Configure>", resize_cards)
        canvas.bind("<Configure>", resize_cards)
        canvas.bind("<MouseWheel>", self._scroll_catalog)
        self.cards_frame.bind("<MouseWheel>", self._scroll_catalog)

        self._update_selection_button()
        self._render_cards(self.catalog)

    def _filter_catalog(self) -> None:
        query = self.search_var.get().strip().lower()
        visible_cars = [
            car for car in self.catalog if query in self._car_text(car).lower()
        ]
        self._render_cards(visible_cars)

    def _render_cards(self, cars: list[dict[str, Any]]) -> None:
        for child in self.cards_frame.winfo_children():
            child.destroy()
        self.image_references.clear()
        for index, car in enumerate(cars):
            row, column = divmod(index, 3)
            self._create_card(car, row, column)
        for column in range(3):
            self.cards_frame.grid_columnconfigure(column, weight=1)

    def _create_card(self, car: dict[str, Any], row: int, column: int) -> None:
        card = tk.Frame(self.cards_frame, bg="white", bd=2, relief="solid", cursor="hand2")
        card.grid(
            row=row,
            column=column,
            padx=(0 if column == 0 else 20, 0 if column == 2 else 20),
            pady=20,
            sticky="nsew",
        )
        card.configure(width=310, height=350)
        image_box = tk.Frame(card, bg="#e9f7fc", width=300, height=190)
        image_box.pack(fill="x", padx=10, pady=(10, 6))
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
                bg="#e9f7fc",
                activebackground="#e9f7fc",
                relief="flat",
                bd=0,
                cursor="hand2",
                command=lambda selected=car: self.on_car_selected(selected),
            )
            image_label.image = photo
            image_label.pack(fill="both", expand=True)

        values = [
            (car.get("model", "Unknown model"), 14, "bold"),
            (car.get("displayPrice", format_price(car.get("price", ""))), 12, "bold"),
            (car.get("category", "Car"), 11, "normal"),
        ]
        for text, size, weight in values:
            tk.Label(
                card,
                text=text,
                anchor="w",
                bg="white",
                font=("Arial", size, weight),
            ).pack(fill="x", padx=10, pady=3)
        self._bind_click(card, lambda selected=car: self.on_car_selected(selected))
        selected = self._find_selection(car)
        selection_var = tk.BooleanVar(value=selected is not None)
        selection_checkbox = tk.Checkbutton(
            card,
            variable=selection_var,
            bg="white",
            activebackground="white",
            command=lambda: self._toggle_selection(car, selection_var),
        )
        selection_checkbox.place(relx=1.0, x=-8, y=8, anchor="ne")
        selection_checkbox.bind("<MouseWheel>", self._scroll_catalog)

    def _toggle_selection(
        self, car: dict[str, Any], selection_var: tk.BooleanVar
    ) -> None:
        selection = self._find_selection(car)
        if selection_var.get() and selection is None:
            self.on_add_selection(
                {
                    "car": car,
                    "carColour": str(car.get("specs", {}).get("color", "Black")),
                    "seatColour": "Black",
                    "tyreSize": "16 Inch",
                }
            )
        elif not selection_var.get() and selection is not None:
            self.on_remove_selection(selection)

        selection_var.set(self._find_selection(car) is not None)
        self._update_selection_button()

    def _find_selection(self, car: dict[str, Any]) -> dict[str, Any] | None:
        car_id = car.get("carId")
        return next(
            (
                selection
                for selection in self.selections
                if selection["car"].get("carId") == car_id
            ),
            None,
        )

    def _bind_click(self, widget: tk.Widget, callback: Callable[[], None]) -> None:
        widget.bind("<Button-1>", lambda _event: callback())
        widget.bind("<MouseWheel>", self._scroll_catalog)
        for child in widget.winfo_children():
            self._bind_click(child, callback)

    def _scroll_catalog(self, event: tk.Event) -> None:
        self.catalog_canvas.yview_scroll(-int(event.delta / 120), "units")

    @staticmethod
    def _car_text(car: dict[str, Any]) -> str:
        return " ".join(str(value) for value in car.values())

    def _update_selection_button(self) -> None:
        selection_count = len(self.selections)
        self.selection_button.configure(
            text=f"Compare selection ({selection_count}/3)",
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
            icon = tk.Frame(self.selection_icons_frame, bg="#f1f8fb")
            icon.pack(side="left", padx=8)
            photo = load_car_image(
                car,
                size=(72, 48),
                master=self.winfo_toplevel(),
                image_references=self.selection_image_references,
                colour=selection.get("carColour"),
            )
            if photo is not None:
                image_label = tk.Label(icon, image=photo, bg="#f1f8fb")
                image_label.image = photo
                image_label.pack()
            else:
                tk.Label(
                    icon,
                    text="CAR",
                    width=9,
                    height=2,
                    bg="#e9f7fc",
                    font=("Arial", 10, "bold"),
                ).pack()
            tk.Label(
                icon,
                text=str(car.get("model", "Car")),
                bg="#f1f8fb",
                font=("Arial", 9),
            ).pack()
        self.compare_frame.pack(fill="x", padx=24, pady=(0, 14))