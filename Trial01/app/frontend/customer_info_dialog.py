import tkinter as tk
from tkinter import messagebox
from typing import Callable

import mysql.connector

from app.backend.backend_service import backendservice

class CustomerInfoDialog(tk.Toplevel):
    """Collect and save customer contact information."""

    def __init__(
        self,
        parent: tk.Misc,
        initial_values: dict[str, str | int] | None = None,
        on_save: Callable[[tuple[dict[str, str | int], bool]], bool] | None = None,
    ):
        super().__init__(parent)
        self.on_save = on_save
        self.initial_values = initial_values

        self.title("Customer Info")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        form = tk.Frame(self, padx=22, pady=18)
        form.pack(fill="both", expand=True)
        self.entries: dict[str, tk.Entry] = {}

        tk.Label(form, text="First name", anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
        self.entries["first_name"] = tk.Entry(form, width=34)
        self.entries["first_name"].grid(row=0, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Last name", anchor="w").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
        self.entries["last_name"] = tk.Entry(form, width=34)
        self.entries["last_name"].grid(row=1, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Email ID", anchor="w").grid(row=2, column=0, sticky="w", padx=(0, 12), pady=6)
        self.entries["email_id"] = tk.Entry(form, width=34)
        self.entries["email_id"].grid(row=2, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Phone number", anchor="w").grid(row=3, column=0, sticky="w", padx=(0, 12), pady=6)
        self.entries["phone_number"] = tk.Entry(form, width=34)
        self.entries["phone_number"].grid(row=3, column=1, sticky="ew", pady=6)

        if initial_values is not None:
            self.entries["first_name"].insert(0, str(initial_values.get("first_name", "")))
            self.entries["last_name"].insert(0, str(initial_values.get("last_name", "")))
            self.entries["email_id"].insert(0, str(initial_values.get("email_id", "")))
            self.entries["phone_number"].insert(0, str(initial_values.get("phone_number", "")))

        buttons = tk.Frame(form)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(16, 0))
        tk.Button(buttons, text="OK", width=10, command=self._submit).pack(side="left",padx=(0, 8),)
        tk.Button(buttons, text="Cancel", width=10, command=self._cancel).pack(side="left")

        form.grid_columnconfigure(1, weight=1)
        self.bind("<Return>", self._submit)
        self.update_idletasks()

        width = self.winfo_width()
        height = self.winfo_height()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        self.geometry(f"+{x}+{y}")

        self.grab_set()
        self.entries["first_name"].focus_set()

    def _cancel(self) -> None:
        self.destroy()

    def _submit(self, _event: tk.Event | None = None) -> None:
        values = (
            self.entries["first_name"].get().strip(),
            self.entries["last_name"].get().strip(),
            self.entries["email_id"].get().strip(),
            self.entries["phone_number"].get().strip(),
        )
        if not all(values):
            messagebox.showwarning(
                "Customer Info",
                "Fill in all fields before saving.",
                parent=self,
            )
            return

        on_save = self.on_save
        if on_save is None:
            raise RuntimeError("Customer info save handler is not configured.")

        try:
            saved_customer_info = self._persist_customer_info(values)
        except (mysql.connector.Error, LookupError, RuntimeError) as error:
            messagebox.showerror(
                "Customer Info",
                f"Could not save customer information:\n{error}",
                parent=self,
            )
            return

        if on_save(saved_customer_info):
            self.destroy()

    def _persist_customer_info(self, values: tuple[str, str, str, str]) -> tuple[dict[str, str | int], bool]:
        if self.initial_values is None:
            return backendservice.add_customer_info(*values)

        customer_info_id = self.initial_values.get("id")
        if not isinstance(customer_info_id, int):
            raise RuntimeError("Customer info is missing a valid record ID.")
        return backendservice.update_customer_info(customer_info_id, *values)