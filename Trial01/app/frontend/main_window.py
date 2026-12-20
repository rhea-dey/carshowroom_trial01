import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from typing import Any
from PIL import Image, ImageOps, ImageTk

from app.backend.backend_service import backendservice
from app.frontend.catalog_page import CatalogPage
from app.frontend.car_details_page import CarDetailsPage
from app.frontend.comparison_page import ComparisonPage
from app.frontend.booking_page import BookingPage
from app.frontend.customer_info_dialog import CustomerInfoDialog
from app.frontend.assets.theme import COLORS, COMPONENT_SIZES, FONTS

BACKGROUND_IMAGE = Path(__file__).resolve().parent / "assets" / "background.jpg"

class MainWindow:
    '''MainWindow is the big window shown after login, with a header and a
    changing work area. It switches between the catalog, car details,
    comparison and booking pages and keeps track of the customer and the
    selected cars.'''

    def __init__(self, root: tk.Tk) -> None:
        '''Sets up the starting values and builds the window and header.'''
        self.root = root
        self.customer_info_dialog: CustomerInfoDialog | None = None
        self.current_customer_info: dict[str, str | int] | None = None
        self.customer_info_button: tk.Button | None = None
        self.pending_booking_selection: dict[str, Any] | None = None
        self.selections: list[dict[str, Any]] = []
        self.current_page: tk.Frame | None = None

        self._load_window()
        self._build_header()
        self.window.after(3000, self._show_main_content)

    def _show_main_content(self) -> None:
        '''Builds the work area and shows the catalog page inside it.'''
        self._build_workarea()
        self._show_catalog()

    def _load_window(self) -> None:
        '''Hides the login window and opens the main window with a background.'''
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
        self.window.configure(bg=COLORS["window_background"])
        self.window.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.background = tk.Label(self.window, bg=COLORS["window_background"])
        self.background.place(x=0, y=0, relwidth=1, relheight=1)

        with Image.open(BACKGROUND_IMAGE) as image:
            fitted = ImageOps.fit(
                image,
                (width, height),
                method=Image.Resampling.LANCZOS,
            )
        self.photo = ImageTk.PhotoImage(fitted)
        self.background.configure(image=self.photo)

    def _build_header(self) -> None:
        '''Builds the top bar with the brand name and two buttons.'''
        header = tk.Frame(
            self.window,
            bg=COLORS["ink"],
            height=COMPONENT_SIZES["main_header_height"],
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="RheaLasya",
            bg=COLORS["ink"],
            fg=COLORS["white"],
            font=FONTS["wordmark"],
        ).pack(side="left", padx=18)
        tk.Button(
            header,
            text="Help",
            font=FONTS["text_medium_bold"],
            fg=COLORS["white"],
            bg=COLORS["accent"],
            activebackground=COLORS["accent_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            padx=18,
            command=self._show_help,
        ).pack(side="right", padx=8, pady=7)
        self.customer_info_button = tk.Button(
            header,
            text="Customer Info",
            font=FONTS["text_medium_bold"],
            fg=COLORS["white"],
            bg=COLORS["accent"],
            activebackground=COLORS["accent_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            padx=18,
            command=self._show_customer_info,
        )
        self.customer_info_button.pack(side="right", padx=8, pady=7)

    def _build_workarea(self) -> None:
        '''Builds the empty area below the header where pages are shown.'''
        self.workarea = tk.Frame(self.window, bg=COLORS["white"])
        self.workarea.pack(fill="both", expand=True)

    def _show_catalog(self) -> None:
        '''Shows the catalog page and links its buttons to the selection actions.'''
        self._display_page(
            CatalogPage(
                self.workarea,
                self.selections,
                on_car_selected=self._show_car_details,
                on_add_selection=lambda selection: self._add_selection(
                    selection,
                    show_comparison=False,
                ),
                on_remove_selection=lambda selection: self._remove_selection(
                    selection,
                    show_comparison=False,
                ),
                on_compare_selections=self._show_comparison,
            )
        )

    def _show_car_details(self, car: dict[str, Any]) -> None:
        '''Shows the details page for the chosen car.'''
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
        '''Shows the page that compares the cars selected so far.'''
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
        self,
        selection: dict[str, Any],
        show_comparison: bool = True,
    ) -> None:
        '''Adds a car to the selections unless it is a duplicate or 3 are chosen.'''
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
                (
                    "You can compare up to 3 cars. "
                    "Remove one before adding another."
                ),
                parent=self.window,
            )
            return
        car_detail = backendservice.fetch_car_detail(str(car_id))
        selection = {**selection, "car": {**selection["car"], **car_detail}}
        self.selections.append(selection)
        if show_comparison:
            self._show_comparison()

    def _remove_selection(
        self,
        selection: dict[str, Any],
        show_comparison: bool = True,
    ) -> None:
        '''Removes a car from the selections and can show the comparison page.'''
        self.selections.remove(selection)
        if show_comparison:
            self._show_comparison()

    def _book_selection(self, selection: dict[str, Any]) -> None:
        '''Books the car, or asks for customer info first if it is missing.'''
        if self.current_customer_info is None:
            self.pending_booking_selection = selection
            self._show_customer_info()
            return
        self._create_booking(selection)

    def _create_booking(self, selection: dict[str, Any]) -> None:
        '''Saves the booking and shows the booking page, or shows an error.'''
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
            messagebox.showerror(
                "Booking failed",
                str(error),
                parent=self.window,
            )
            return
        self._display_page(
            BookingPage(
                self.workarea,
                selection,
                result["bookingId"],
                on_back_to_comparison=self._show_comparison,
                on_back_to_catalog=self._show_catalog,
                customer_id=str(customer_info_id),
                customer_name=(
                    f"{self.current_customer_info['first_name']} "
                    f"{self.current_customer_info['last_name']}"
                ).strip(),
                customer_phone=str(self.current_customer_info["phone_number"]),
                customer_email=str(
                    self.current_customer_info.get("email_id", "")
                ),
                show_back_to_comparison=len(self.selections) > 1,
            )
        )

    def _display_page(self, page: tk.Frame) -> None:
        '''Removes the current page and shows the new page in the work area.'''
        if self.current_page is not None:
            self.current_page.destroy()
        self.current_page = page
        page.pack(fill="both", expand=True)

    def _show_help(self) -> None:
        '''Shows a message box explaining the steps to buy a car.'''
        messagebox.showinfo(
            "Help",
            "Welcome to RheaLasya Cars!\n"
            "To buy a car, do the following:\n"
            "1. From the catalog, select your car and click on it.\n"
            "2. Customize the car to your liking.\n"
            "3. Review your selection and proceed to checkout.",
            parent=self.window,
        )

    def _show_customer_info(self) -> None:
        '''Opens the customer info dialog, or brings it forward if already open.'''
        if (
            self.customer_info_dialog is not None
            and self.customer_info_dialog.winfo_exists()
        ):
            self.customer_info_dialog.lift()
            self.customer_info_dialog.focus_force()
            return
        self.customer_info_dialog = CustomerInfoDialog(
            self.window,
            initial_values=self.current_customer_info,
            on_save=self._save_customer_info,
        )

    def _save_customer_info(
        self,
        saved_customer_info: tuple[dict[str, str | int], bool],
    ) -> bool:
        '''Keeps the saved customer info and finishes any waiting booking.'''
        customer_info, already_exists = saved_customer_info
        self.current_customer_info = customer_info
        if self.customer_info_button is not None:
            self.customer_info_button.configure(
                text=f"Customer: {customer_info['first_name']}"
            )
        if already_exists:
            messagebox.showinfo(
                "Customer Info",
                (
                    "This customer record already exists. The existing "
                    "record will be used for this session."
                ),
                parent=self.customer_info_dialog or self.window,
            )
        pending_selection = self.pending_booking_selection
        self.pending_booking_selection = None
        if pending_selection is not None:
            self.window.after_idle(
                lambda: self._create_booking(pending_selection)
            )
        return True