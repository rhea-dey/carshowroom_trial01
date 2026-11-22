import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from typing import Any

import mysql.connector
from PIL import Image, ImageOps, ImageTk

from app.backend.backend_service import backendservice
from app.frontend.catalog_page import CatalogPage
from app.frontend.car_details_page import CarDetailsPage
from app.frontend.comparison_page import ComparisonPage
from app.frontend.booking_page import BookingPage
from app.frontend.customer_info_dialog import CustomerInfoDialog

BACKGROUND_IMAGE = Path(__file__).resolve().parent.parent / "images" / "background.jpg"

class MainWindow:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.customer_info_dialog: CustomerInfoDialog | None = None
        self.current_customer_info: dict[str, str | int] | None = None
        self.customer_info_button: tk.Button | None = None
        self.pending_booking_selection: dict[str, Any] | None = None
        self.selections: list[dict[str, Any]] = []
        self.current_page: tk.Frame | None = None
        self.cars = backendservice.fetch_catalog()["cars"]

        self._load_window()
        self._build_header()
        self._build_workarea()
        self._show_catalog()

    def _load_window(self) -> None:
        self.root.withdraw()
        self.window = tk.Toplevel(self.root)

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width = screen_width - 100
        height = screen_height - 100
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2 - 40
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        self.window.resizable(False, False)

        self.window.title("RheaLasya Cars")
        self.window.configure(bg="#101827")
        self.window.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.background = tk.Label(self.window, bg="#101827")
        self.background.place(x=0, y=0, relwidth=1, relheight=1)

        with Image.open(BACKGROUND_IMAGE) as image:
            fitted = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(fitted)
        self.background.configure(image=self.photo)

    def _build_header(self) -> None:
        header = tk.Frame(self.window, bg="#35b4ef", height=58)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="RheaLaysa", bg="#35b4ef", fg="white", font=("Georgia", 20, "italic"),).pack(side="left", padx=18)
        tk.Button(header, text="Help", font=("Arial", 14), bg="#66d9e8", relief="flat", padx=18, command=self._show_help,).pack(side="right", padx=8, pady=7)
        self.customer_info_button = tk.Button(header, text="Customer Info", font=("Arial", 14), bg="#66d9e8", relief="flat", padx=18, command=self._show_customer_info,)
        self.customer_info_button.pack(side="right", padx=8, pady=7)

    def _build_workarea(self) -> None:
        self.workarea = tk.Frame(self.window, bg="white")
        self.workarea.pack(fill="both", expand=True)

    def _show_catalog(self) -> None:
        self._display_page(
            CatalogPage(
                self.workarea,
                self.cars,
                self.selections,
                on_car_selected=self._show_car_details,
                on_compare=self._show_comparison,
                on_add_selection=lambda selection: self._add_selection(
                    selection, show_comparison=False
                ),
                on_remove_selection=lambda selection: self._remove_selection(
                    selection, show_comparison=False
                ),
            )
        )

    def _show_car_details(self, car: dict[str, Any]) -> None:
        self._display_page(
            CarDetailsPage(
                self.workarea,
                car,
                on_back=self._show_catalog,
                on_add_selection=self._add_selection,
                on_book=self._book_selection,
            )
        )

    def _show_comparison(self) -> None:
        self._display_page(
            ComparisonPage(
                self.workarea,
                self.selections,
                on_back=self._show_catalog,
                on_book=self._book_selection,
                on_remove=self._remove_selection,
            )
        )

    def _add_selection(
        self, selection: dict[str, Any], show_comparison: bool = True
    ) -> None:
        car_id = selection["car"].get("carId")
        if any(item["car"].get("carId") == car_id for item in self.selections):
            messagebox.showinfo(
                "Already selected",
                "This car is already in your comparison selection.",
                parent=self.window,
            )
            return
        if len(self.selections) >= 3:
            messagebox.showinfo(
                "Selection full",
                "You can compare up to 3 cars. Remove one before adding another.",
                parent=self.window,
            )
            return
        self.selections.append(selection)
        if show_comparison:
            self._show_comparison()

    def _remove_selection(
        self, selection: dict[str, Any], show_comparison: bool = True
    ) -> None:
        self.selections.remove(selection)
        if show_comparison:
            self._show_comparison()

    def _book_selection(self, selection: dict[str, Any]) -> None:
        if self.current_customer_info is None:
            self.pending_booking_selection = selection
            self._show_customer_info()
            return
        self._create_booking(selection)

    def _create_booking(self, selection: dict[str, Any]) -> None:
        car = selection["car"]
        if self.current_customer_info is None:
            messagebox.showerror(
                "Booking failed",
                "Add customer information before booking.",
                parent=self.window,
            )
            return
        customer_info_id = self.current_customer_info["id"]
        if not isinstance(customer_info_id, int):
            messagebox.showerror(
                "Booking failed",
                "Customer information is missing a valid record ID.",
                parent=self.window,
            )
            return
        try:
            result = backendservice.trigger_booking(
                str(customer_info_id),
                str(car["carId"]),
                {
                    "carColour": str(selection["carColour"]),
                    "seatColour": str(selection["seatColour"]),
                    "tyreSize": str(selection["tyreSize"]),
                },
            )
        except ValueError as error:
            messagebox.showerror("Booking failed", str(error), parent=self.window)
            return
        self._display_page(
            BookingPage(
                self.workarea,
                selection,
                result["bookingId"],
                on_back_to_comparison=self._show_comparison,
                on_back_to_catalog=self._show_catalog,
            )
        )

    def _display_page(self, page: tk.Frame) -> None:
        if self.current_page is not None:
            self.current_page.destroy()
        self.current_page = page
        page.pack(fill="both", expand=True)

    def _show_help(self) -> None:
        messagebox.showinfo(
            "Help",
            "Search for a car, then select a card to view its specifications and customize it.",
            parent=self.window,
        )

    def _show_customer_info(self) -> None:
        if (
            self.customer_info_dialog is not None
            and self.customer_info_dialog.winfo_exists()
        ):
            self.customer_info_dialog.lift()
            self.customer_info_dialog.focus_force()
            return
        self.customer_info_dialog = CustomerInfoDialog(
            self.window,
            self._save_customer_info,
            initial_values=self.current_customer_info,
            on_cancel=self._cancel_pending_booking,
        )

    def _cancel_pending_booking(self) -> None:
        self.pending_booking_selection = None

    def _save_customer_info(
        self,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> bool:
        try:
            if self.current_customer_info is None:
                customer_info, already_exists = backendservice.add_customer_info(
                    first_name,
                    last_name,
                    email_id,
                    phone_number,
                )
            else:
                customer_info_id = self.current_customer_info["id"]
                if not isinstance(customer_info_id, int):
                    raise RuntimeError("Customer info is missing a valid record ID.")
                customer_info, already_exists = backendservice.update_customer_info(
                    customer_info_id,
                    first_name,
                    last_name,
                    email_id,
                    phone_number,
                )
        except (mysql.connector.Error, LookupError, RuntimeError) as error:
            messagebox.showerror(
                "Customer Info",
                f"Could not save customer information:\n{error}",
                parent=self.customer_info_dialog or self.window,
            )
            return False

        self.current_customer_info = customer_info
        if self.customer_info_button is not None:
            self.customer_info_button.configure(
                text=f"Customer: {customer_info['first_name']}"
            )
        if already_exists:
            messagebox.showinfo(
                "Customer Info",
                "This customer record already exists. The existing record will be used for this session.",
                parent=self.customer_info_dialog or self.window,
            )
        pending_selection = self.pending_booking_selection
        self.pending_booking_selection = None
        if pending_selection is not None:
            self.window.after_idle(
                lambda: self._create_booking(pending_selection)
            )
        return True