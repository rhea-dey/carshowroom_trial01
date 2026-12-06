import tkinter as tk
from tkinter import messagebox
from typing import Any, Callable

from PIL import ImageTk

from app.frontend.catalog_assets import ACCENT, PANEL, format_price, load_car_image


class BookingPage(tk.Frame):
    """Booking confirmation and selected-car summary."""

    def __init__(
        self,
        parent: tk.Misc,
        selection: dict[str, Any],
        booking_id: str,
        on_back_to_comparison: Callable[[], None],
        on_back_to_catalog: Callable[[], None],
    ):
        super().__init__(parent, bg="white")
        self.image_references: list[ImageTk.PhotoImage] = []
        navigation = tk.Frame(self, bg="white")
        navigation.pack(fill="x", padx=24, pady=(12, 8))
        tk.Button(navigation, text="Back to comparison", font=("Arial", 14), command=on_back_to_comparison).pack(side="left")
        tk.Button(navigation, text="Back to catalog", font=("Arial", 14), width=16, command=on_back_to_catalog).pack(side="right")

        tk.Label(self, text="ORDER SUMMARY", font=("Arial", 36, "bold"), bg="white").pack(anchor="w", padx=24, pady=(14, 10))

        content = tk.Frame(self, bg="white")
        content.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        car = selection["car"]
        car_panel = tk.Frame(content, bg="white")
        car_panel.pack(side="left", fill="both", expand=True, padx=(0, 28))
        photo = load_car_image(car, size=(520, 350), master=self.winfo_toplevel(), image_references=self.image_references,colour=selection["carColour"])
        if photo:
            image_label = tk.Label(car_panel, image=photo, bg="white")
            image_label.image = photo
            image_label.pack(fill="both", expand=True)
        tk.Label(car_panel, text=str(car.get("model", "Car")), font=("Arial", 24), bg="white").pack(pady=8)
        tk.Label(car_panel, text=f"CONFIGURATION ID: {booking_id}", font=("Arial", 17, "bold"), bg=PANEL, padx=10, pady=8).pack(pady=8)
        tk.Label(car_panel, text="Your selection is ready for billing. Payment processing is not configured in this demo.", font=("Arial", 14), bg="white", wraplength=480, justify="center").pack(pady=8)
        tk.Button(
    car_panel,
    text="VIEW BILL",
    font=("Arial", 14, "bold"),
    bg=ACCENT,
    command=lambda: self.show_bill(selection, booking_id),
).pack(pady=12)
        specs_panel = tk.Frame(content, bg="white")
        specs_panel.pack(side="right", fill="both", expand=True)
        self._render_configuration_table(specs_panel, selection)

    @staticmethod
    def _render_configuration_table(
        parent: tk.Frame,
        selection: dict[str, Any],
    ) -> None:
        car = selection["car"]
        details = car.get("details", {})
        rows = [
            ("CRITERIAS", str(car.get("model", "Car")).upper()),
            ("CAR COLOUR", selection["carColour"]),
            ("SEAT COLOUR", selection["seatColour"]),
            ("TYRE SIZE", selection["tyreSize"]),
            ("DIMENSIONS (mm)", str(car.get("dimensions", details.get("dimensions", "Not listed")))),
            (
                "FEATURES",
                ", ".join(
                    str(feature)
                    for feature in car.get("features", details.get("features", []))
                ),
            ),
            (
                "ENGINE TYPE",
                str(car.get("specs", {}).get("engine", details.get("engine", "Not listed"))),
            ),
            ("MILEAGE", str(car.get("mileage", details.get("mileage", "Not listed")))),
            (
                "HIGHEST SPEED",
                str(car.get("highestSpeed", details.get("highestSpeed", "Not listed"))),
            ),
            ("PRICE", str(car.get("displayPrice", format_price(car.get("price", ""))))),
            ("TYPE OF CAR", str(car.get("category", details.get("category", "Not listed")))),
        ]
        for row, (label, value) in enumerate(rows):
            for column, text in enumerate((label, value)):
                tk.Label(parent, text=text,font=("Arial", 13 if label in {"FEATURES", "DIMENSIONS (mm)", "ENGINE TYPE"} else 16), bg=ACCENT if row == 0 else "white", relief="solid", bd=1, padx=12, pady=12, wraplength=340, justify="center").grid(row=row, column=column, sticky="nsew")
            parent.grid_rowconfigure(row, weight=1, uniform="summary-data")
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=2)
    def show_bill(self, selection: dict[str, Any], booking_id: str) -> None:
        """Display an itemised bill for the selected car."""

        car = selection["car"]
        customer_id = "CUST-1001"

        car_price = car.get("price", 0)

        if not isinstance(car_price, (int, float)):
            messagebox.showerror("Error", "Invalid car price.")
            return

        total = car_price

        bill_window = tk.Toplevel(self)
        bill_window.title("Car Showroom - Order Bill")
        bill_window.geometry("800x750")
        bill_window.configure(bg="white")
        bill_window.resizable(False, False)

        tk.Label(
            bill_window,
            text="ORDER BILL",
            font=("Arial", 24, "bold"),
            bg="white",
            fg="#35b4ef",
        ).pack(pady=(20, 5))

        tk.Label(
            bill_window,
            text="RheaLaysa Car Showroom",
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
            details, text=f"Customer ID: {customer_id}",
            font=("Arial", 12), bg="white",
        ).pack(anchor="w", pady=3)

        tk.Label(
            details, text=f"Car ID: {car.get('id', 'N/A')}",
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

        tk.Button(
            bill_window,
            text="Close Bill",
            font=("Arial", 12, "bold"),
            bg="#35b4ef",
            command=bill_window.destroy,
        ).pack(pady=15)