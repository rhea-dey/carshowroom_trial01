import tkinter as tk
from typing import Any, Callable
from PIL import ImageTk

from app.frontend.assets.catalog_assets import format_price, load_car_image
from app.frontend.invoice import display_invoice
from app.frontend.assets.theme import COLORS, FONTS

class BookingPage(tk.Frame):
    '''BookingPage shows the booking summary after a car is reserved. It
    displays the car image, specs, chosen options and booking reference,
    and offers buttons to go back or view the invoice.'''

    def __init__(
        self,
        parent: tk.Misc,
        selection: dict[str, Any],
        booking_id: str,
        on_back_to_comparison: Callable[[], None],
        on_back_to_catalog: Callable[[], None],
        customer_id: str,
        customer_name: str,
        customer_phone: str,
        customer_email: str = "",
        show_back_to_comparison: bool = False,
    ):
        '''Saves the customer details and builds the whole booking page.'''
        super().__init__(parent, bg=COLORS["background"])
        self.image_references: list[ImageTk.PhotoImage] = []
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.customer_phone = customer_phone
        self.customer_email = customer_email
        car = selection["car"]

        navigation = tk.Frame(self, bg=COLORS["background"])
        navigation.pack(fill="x", padx=28, pady=(14, 4))
        if show_back_to_comparison:
            self._navigation_button(
                navigation, "<   BACK TO COMPARISON", on_back_to_comparison
            ).pack(side="left")
        self._navigation_button(
            navigation, "<   BACK TO COLLECTION", on_back_to_catalog
        ).pack(side="right")

        heading = tk.Frame(self, bg=COLORS["background"])
        heading.pack(fill="x", padx=28, pady=(14, 16))
        tk.Label(
            heading,
            text="RESERVATION",
            font=FONTS["text_bold"],
            fg=COLORS["accent"],
            bg=COLORS["background"],
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            heading,
            text="Your request is in",
            font=FONTS["page_title"],
            fg=COLORS["ink"],
            bg=COLORS["background"],
        ).pack(anchor="w")
        tk.Label(
            heading,
            text="Review your vehicle and configuration details below.",
            font=FONTS["text_medium"],
            fg=COLORS["muted"],
            bg=COLORS["background"],
        ).pack(anchor="w", pady=(4, 0))

        content = tk.Frame(self, bg=COLORS["background"])
        content.pack(fill="both", expand=True, padx=28, pady=(0, 10))
        content.grid_columnconfigure(0, weight=8, uniform="booking")
        content.grid_columnconfigure(
            1,
            weight=2,
            minsize=280,
            uniform="booking",
        )
        content.grid_rowconfigure(0, weight=1)

        vehicle_card = tk.Frame(content, bg=COLORS["card"], padx=16, pady=16)
        vehicle_card.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        vehicle_card.grid_rowconfigure(0, weight=1)
        vehicle_card.grid_columnconfigure(0, weight=1)

        image_box = tk.Frame(
            vehicle_card,
            bg=COLORS["image_background"],
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        image_box.grid(row=0, column=0, sticky="nsew")
        photo = load_car_image(
            car,
            size=(900, 520),
            master=self.winfo_toplevel(),
            image_references=self.image_references,
            colour=selection["carColour"],
        )
        if photo:
            image_label = tk.Label(
                image_box,
                image=photo,
                bg=COLORS["image_background"],
            )
            setattr(image_label, "image", photo)
            image_label.pack(fill="both", expand=True)
        else:
            tk.Label(
                image_box,
                text="IMAGE UNAVAILABLE",
                font=FONTS["text_bold"],
                fg=COLORS["muted"],
                bg=COLORS["image_background"],
            ).pack(expand=True)

        vehicle_info = tk.Frame(vehicle_card, bg=COLORS["card"])
        vehicle_info.grid(row=1, column=0, sticky="ew", pady=(16, 10))
        vehicle_info.grid_columnconfigure(0, weight=1)
        tk.Label(
            vehicle_info,
            text=str(car.get("model", "Car")),
            font=FONTS["model_title"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
        ).grid(row=0, column=0, sticky="w", pady=(3, 0))
        tk.Label(
            vehicle_info,
            text=str(car.get("category", "THE COLLECTION")).upper(),
            font=FONTS["label_small"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
        ).grid(row=1, column=0, sticky="w")
        tk.Label(
            vehicle_info,
            text=str(
                car.get(
                    "displayPrice",
                    format_price(car.get("price", "")),
                )
            ),
            font=FONTS["price_large"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
        ).grid(row=1, column=1, sticky="e", padx=(12, 0))

        summary = tk.Frame(content, bg=COLORS["card"], padx=16, pady=18)
        summary.grid(row=0, column=1, sticky="nsew")
        summary.grid_columnconfigure(0, weight=1)
        summary_details = tk.Frame(summary, bg=COLORS["card"])
        summary_details.grid(row=0, column=0, sticky="nsew")
        summary_details.grid_columnconfigure(0, weight=1)
        button_row = self._render_configuration_table(
            summary_details,
            selection,
            booking_id,
        )

        tk.Button(
            summary_details,
            text="VIEW INVOICE",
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
            padx=12,
            pady=6,
            command=lambda: display_invoice(
                self,
                selection,
                booking_id,
                self.customer_id,
                self.customer_name,
                self.customer_phone,
                self.customer_email,
            ),
        ).grid(row=button_row, column=0, sticky="e", pady=(8, 0))

        tk.Label(
            self,
            text=(
                "Booking request recorded. Payment processing is not "
                "configured in this demo."
            ),
            font=FONTS["text_small"],
            fg=COLORS["muted"],
            bg=COLORS["background"],
            wraplength=900,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=28, pady=(0, 12))

    def _navigation_button(
        self,
        parent: tk.Frame,
        text: str,
        command: Callable[[], None],
    ) -> tk.Button:
        '''Returns a styled back button with the given text and action.'''
        return tk.Button(
            parent,
            text=text,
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
            command=command,
        )

    def _render_configuration_table(
        self,
        parent: tk.Frame,
        selection: dict[str, Any],
        booking_id: str,
    ) -> int:
        '''Draws the booking details and returns the next free row number.'''
        car = selection["car"]
        tk.Label(
            parent,
            text="BOOKING SUMMARY",
            font=FONTS["text_bold"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            parent,
            text="Request details",
            font=FONTS["section_title"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
        ).grid(row=1, column=0, sticky="w", pady=(4, 14))

        id_panel = tk.Frame(
            parent,
            bg=COLORS["booking_reference_background"],
            padx=12,
            pady=10,
        )
        id_panel.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        tk.Label(
            id_panel,
            text="BOOKING REFERENCE",
            font=FONTS["label_small"],
            fg=COLORS["booking_reference_label"],
            bg=COLORS["booking_reference_background"],
        ).pack(anchor="w")
        tk.Label(
            id_panel,
            text=booking_id,
            font=FONTS["text_bold"],
            fg=COLORS["white"],
            bg=COLORS["booking_reference_background"],
            wraplength=240,
            justify="left",
        ).pack(anchor="w", pady=(3, 0))

        rows = [
            ("Powertrain", car.get("engine", "Not listed")),
            ("Efficiency", car.get("mileage", "Not listed")),
            ("Top speed", car.get("highestSpeed", "Not listed")),
            ("Dimensions", car.get("dimensions", "Not listed")),
            (
                "Highlights",
                " · ".join(str(feature) for feature in car.get("features", []))
                or "Not listed",
            ),
        ]
        specification_start_row = 3
        for index, (label, value) in enumerate(
            rows,
            start=specification_start_row,
        ):
            row = tk.Frame(parent, bg=COLORS["card"])
            row.grid(row=index, column=0, sticky="ew", pady=(0, 11))
            tk.Label(
                row,
                text=label.upper(),
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(anchor="w")
            tk.Label(
                row,
                text=str(value),
                font=FONTS["text_small"],
                fg=COLORS["ink"],
                bg=COLORS["card"],
                wraplength=240,
                justify="left",
            ).pack(anchor="w", pady=(3, 0))

        customization = [
            ("Exterior", selection.get("carColour", "Not listed")),
            ("Interior", selection.get("seatColour", "Not listed")),
            ("Wheels", selection.get("tyreSize", "Not listed")),
        ]
        customization_heading_row = specification_start_row + len(rows)
        tk.Label(
            parent,
            text="CUSTOMIZATION",
            font=FONTS["label_small"],
            fg=COLORS["accent"],
            bg=COLORS["card"],
        ).grid(row=customization_heading_row, column=0, sticky="w", pady=(0, 8))

        for index, (label, value) in enumerate(
            customization, start=customization_heading_row + 1
        ):
            row = tk.Frame(parent, bg=COLORS["card"])
            row.grid(row=index, column=0, sticky="ew", pady=(0, 11))
            tk.Label(
                row,
                text=label.upper(),
                font=FONTS["label_small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(anchor="w")
            tk.Label(
                row,
                text=str(value),
                font=FONTS["text_small"],
                fg=COLORS["ink"],
                bg=COLORS["card"],
                wraplength=240,
                justify="left",
            ).pack(anchor="w", pady=(3, 0))

        return customization_heading_row + 1 + len(customization)