import tkinter as tk
from decimal import Decimal, InvalidOperation
from typing import Any, Callable
from tkinter import messagebox

from PIL import ImageTk

from app.frontend.assets.catalog_assets import format_price, load_car_image
from app.frontend.assets.theme import (
    ACCENT,
    BACKGROUND,
    CARD,
    IMAGE_BACKGROUND,
    INK,
    LINE,
    MUTED,
    SOFT,
)


class BookingPage(tk.Frame):
    """Booking confirmation and selected-car summary."""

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
        show_back_to_comparison: bool = False,
    ):
        super().__init__(parent, bg=BACKGROUND)
        self.image_references: list[ImageTk.PhotoImage] = []
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.customer_phone = customer_phone
        car = selection["car"]

        navigation = tk.Frame(self, bg=BACKGROUND)
        navigation.pack(fill="x", padx=28, pady=(14, 4))
        if show_back_to_comparison:
            self._navigation_button(
                navigation, "<   BACK TO COMPARISON", on_back_to_comparison
            ).pack(side="left")
        self._navigation_button(
            navigation, "<   BACK TO COLLECTION", on_back_to_catalog
        ).pack(side="right")

        heading = tk.Frame(self, bg=BACKGROUND)
        heading.pack(fill="x", padx=28, pady=(14, 16))
        tk.Label(
            heading,
            text="RESERVATION",
            font=("Arial", 10, "bold"),
            fg=ACCENT,
            bg=BACKGROUND,
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            heading,
            text="Your request is in",
            font=("Georgia", 27, "bold"),
            fg=INK,
            bg=BACKGROUND,
        ).pack(anchor="w")
        tk.Label(
            heading,
            text="Review your vehicle and configuration details below.",
            font=("Arial", 11),
            fg=MUTED,
            bg=BACKGROUND,
        ).pack(anchor="w", pady=(4, 0))

        content = tk.Frame(self, bg=BACKGROUND)
        content.pack(fill="both", expand=True, padx=28, pady=(0, 10))
        content.grid_columnconfigure(0, weight=8, uniform="booking")
        content.grid_columnconfigure(1, weight=2, minsize=280, uniform="booking")
        content.grid_rowconfigure(0, weight=1)

        vehicle_card = tk.Frame(content, bg=CARD, padx=16, pady=16)
        vehicle_card.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        vehicle_card.grid_rowconfigure(0, weight=1)
        vehicle_card.grid_columnconfigure(0, weight=1)

        image_box = tk.Frame(
            vehicle_card,
            bg=IMAGE_BACKGROUND,
            highlightthickness=1,
            highlightbackground=LINE,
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
            image_label = tk.Label(image_box, image=photo, bg=IMAGE_BACKGROUND)
            image_label.image = photo
            image_label.pack(fill="both", expand=True)
        else:
            tk.Label(
                image_box,
                text="IMAGE UNAVAILABLE",
                font=("Arial", 10, "bold"),
                fg=MUTED,
                bg=IMAGE_BACKGROUND,
            ).pack(expand=True)

        vehicle_info = tk.Frame(vehicle_card, bg=CARD)
        vehicle_info.grid(row=1, column=0, sticky="ew", pady=(16, 10))
        vehicle_info.grid_columnconfigure(0, weight=1)
        tk.Label(
            vehicle_info,
            text=str(car.get("model", "Car")),
            font=("Georgia", 21, "bold"),
            fg=INK,
            bg=CARD,
        ).grid(row=0, column=0, sticky="w", pady=(3, 0))
        tk.Label(
            vehicle_info,
            text=str(car.get("category", "THE COLLECTION")).upper(),
            font=("Arial", 8, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).grid(row=1, column=0, sticky="w")
        tk.Label(
            vehicle_info,
            text=str(car.get("displayPrice", format_price(car.get("price", "")))),
            font=("Arial", 16, "bold"),
            fg=INK,
            bg=CARD,
        ).grid(row=1, column=1, sticky="e", padx=(12, 0))

        summary = tk.Frame(content, bg=CARD, padx=16, pady=18)
        summary.grid(row=0, column=1, sticky="nsew")
        summary.grid_columnconfigure(0, weight=1)
        summary_details = tk.Frame(summary, bg=CARD)
        summary_details.grid(row=0, column=0, sticky="nsew")
        summary_details.grid_columnconfigure(0, weight=1)
        button_row = self._render_configuration_table(
            summary_details, selection, booking_id
        )

        tk.Button(
            summary_details,
            text="VIEW BILL",
            font=("Arial", 10, "bold"),
            fg="white",
            bg=INK,
            activebackground="#263746",
            activeforeground="white",
            relief="flat",
            bd=0,
            anchor="center",
            justify="center",
            cursor="hand2",
            padx=12,
            pady=6,
            command=lambda: self.show_bill(selection, booking_id),
        ).grid(row=button_row, column=0, sticky="e", pady=(8, 0))

        tk.Label(
            self,
            text="Booking request recorded. Payment processing is not configured in this demo.",
            font=("Arial", 9),
            fg=MUTED,
            bg=BACKGROUND,
            wraplength=900,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=28, pady=(0, 12))

    @staticmethod
    def _navigation_button(
        parent: tk.Frame,
        text: str,
        command: Callable[[], None],
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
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
            command=command,
        )

    @staticmethod
    def _render_configuration_table(
        parent: tk.Frame,
        selection: dict[str, Any],
        booking_id: str,
    ) -> int:
        car = selection["car"]
        tk.Label(
            parent,
            text="BOOKING SUMMARY",
            font=("Arial", 10, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            parent,
            text="Request details",
            font=("Georgia", 18, "bold"),
            fg=INK,
            bg=CARD,
        ).grid(row=1, column=0, sticky="w", pady=(4, 14))

        id_panel = tk.Frame(parent, bg="#174c56", padx=12, pady=10)
        id_panel.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        tk.Label(
            id_panel,
            text="BOOKING REFERENCE",
            font=("Arial", 8, "bold"),
            fg="#b8eef2",
            bg="#174c56",
        ).pack(anchor="w")
        tk.Label(
            id_panel,
            text=booking_id,
            font=("Arial", 10, "bold"),
            fg="white",
            bg="#174c56",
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
        for index, (label, value) in enumerate(rows, start=specification_start_row):
            row = tk.Frame(parent, bg=CARD)
            row.grid(row=index, column=0, sticky="ew", pady=(0, 11))
            tk.Label(
                row,
                text=label.upper(),
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=CARD,
            ).pack(anchor="w")
            tk.Label(
                row,
                text=str(value),
                font=("Arial", 9),
                fg=INK,
                bg=CARD,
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
            font=("Arial", 8, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).grid(row=customization_heading_row, column=0, sticky="w", pady=(0, 8))

        for index, (label, value) in enumerate(
            customization, start=customization_heading_row + 1
        ):
            row = tk.Frame(parent, bg=CARD)
            row.grid(row=index, column=0, sticky="ew", pady=(0, 11))
            tk.Label(
                row,
                text=label.upper(),
                font=("Arial", 8, "bold"),
                fg=MUTED,
                bg=CARD,
            ).pack(anchor="w")
            tk.Label(
                row,
                text=str(value),
                font=("Arial", 9),
                fg=INK,
                bg=CARD,
                wraplength=240,
                justify="left",
            ).pack(anchor="w", pady=(3, 0))

        return customization_heading_row + 1 + len(customization)

    def show_bill(self, selection: dict[str, Any], booking_id: str) -> None:
        """Display an itemised bill for the selected car."""

        car = selection["car"]
        try:
            car_price = Decimal(str(car.get("price")))
        except (InvalidOperation, ValueError):
            messagebox.showerror("Error", "Invalid car price.")
            return

        if not car_price.is_finite() or car_price < 0:
            messagebox.showerror("Error", "Invalid car price.")
            return

        total = car_price

        bill_window = tk.Toplevel(self)
        bill_window.title("RheaLaysa Cars - Invoice")
        bill_window.geometry("800x750")
        bill_window.configure(bg="white")
        bill_window.resizable(False, False)

        tk.Label(
            bill_window,
            text="INVOICE",
            font=("Arial", 24, "bold"),
            bg="white",
            fg="#35b4ef",
        ).pack(pady=(20, 5))

        tk.Label(
            bill_window,
            text="RheaLaysa Cars",
            font=("Arial", 15, "bold"),
            bg="white",
        ).pack(pady=5)

        details = tk.Frame(bill_window, bg="white")
        details.pack(fill="x", padx=35, pady=15)

        tk.Label(
            details, text=f"Booking ID: {booking_id}",
            font=("Arial", 12), bg="white",
        ).pack(anchor="w", pady=3)

        tk.Label(
            details,
            text=(
                f"Customer ID: {self.customer_id} "
                f"({self.customer_name}, {self.customer_phone})"
            ),
            font=("Arial", 12), bg="white",
        ).pack(anchor="w", pady=3)

        tk.Label(
            details, text=f"Car ID: {car.get('carId', 'N/A')}",
            font=("Arial", 12), bg="white",
        ).pack(anchor="w", pady=3)

        tk.Label(
            details, text=f"Car Model: {car.get('model', 'N/A')}",
            font=("Arial", 12), bg="white",
        ).pack(anchor="w", pady=3)

        tk.Label(
            bill_window,
            text="BILLING BREAKDOWN",
            font=("Arial", 16, "bold"),
            bg="white",
        ).pack(pady=12)

        breakdown = tk.Frame(bill_window, bg="white")
        breakdown.pack(fill="x", padx=35)

        def bill_row(label: str, value: str) -> None:
            row = tk.Frame(breakdown, bg="white")
            row.pack(fill="x", pady=6)

            tk.Label(
                row, text=label, font=("Arial", 12), bg="white",
            ).pack(side="left")

            tk.Label(
                row, text=value, font=("Arial", 12), bg="white",
            ).pack(side="right")

        bill_row("Base car price", f"₹{car_price:,.2f}")
        bill_row("Car colour", str(selection.get("carColour", "As selected")))
        bill_row("Seat colour", str(selection.get("seatColour", "As selected")))
        bill_row("Tyre size", str(selection.get("tyreSize", "As selected")))
        bill_row("Customisation charges", "Included")
        bill_row("Taxes", "Not configured")

        tk.Frame(
            breakdown, bg="black", height=1,
        ).pack(fill="x", pady=12)

        tk.Label(
            breakdown,
            text=f"FINAL TOTAL: ₹{total:,.2f}",
            font=("Arial", 18, "bold"),
            bg="white",
            fg="#228b22",
        ).pack(anchor="e", pady=10)

        tk.Label(
            bill_window,
            text="Note: Customisation charges are included in the displayed price.\nTax calculation is not configured in this demo.",
            font=("Arial", 10),
            bg="white",
            fg="gray",
            justify="center",
        ).pack(pady=15)
