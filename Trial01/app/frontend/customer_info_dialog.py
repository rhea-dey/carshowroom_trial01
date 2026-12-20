import re
import tkinter as tk
from tkinter import messagebox
from typing import Callable
import mysql.connector

from app.backend.backend_service import backendservice

class CustomerInfoDialog(tk.Toplevel):
    '''CustomerInfoDialog is a pop-up form for adding or editing customer
    details. It checks the email and phone number and saves them through the
    backend service.'''

    def __init__(
        self,
        parent: tk.Tk | tk.Toplevel,
        initial_values: dict[str, str | int] | None = None,
        on_save: Callable[
            [tuple[dict[str, str | int], bool]],
            bool,
        ] | None = None,
    ):
        '''Builds the form fields and buttons, then shows the dialog centered.'''
        super().__init__(parent)
        self.on_save = on_save
        self.initial_values = initial_values
        self._clear_after_error: set[str] = set()

        self.title("Customer Info")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        form = tk.Frame(self, padx=22, pady=18)
        form.pack(fill="both", expand=True)
        self.entries: dict[str, tk.Entry] = {}
        self._field_vars = {
            field: tk.StringVar(self)
            for field in ("first_name", "last_name", "email_id", "phone_number")
        }

        tk.Label(form, text="First name", anchor="w").grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=6,
        )
        self.entries["first_name"] = tk.Entry(
            form,
            width=34,
            textvariable=self._field_vars["first_name"],
        )
        self.entries["first_name"].grid(row=0, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Last name", anchor="w").grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=6,
        )
        self.entries["last_name"] = tk.Entry(
            form,
            width=34,
            textvariable=self._field_vars["last_name"],
        )
        self.entries["last_name"].grid(row=1, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Email ID", anchor="w").grid(
            row=2,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=6,
        )
        self.entries["email_id"] = tk.Entry(
            form,
            width=34,
            textvariable=self._field_vars["email_id"],
        )
        self.entries["email_id"].grid(row=2, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Phone number", anchor="w").grid(
            row=3,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=6,
        )
        self.entries["phone_number"] = tk.Entry(
            form,
            width=34,
            textvariable=self._field_vars["phone_number"],
        )
        self.entries["phone_number"].grid(row=3, column=1, sticky="ew", pady=6)

        if initial_values is not None:
            self.entries["first_name"].insert(
                0,
                str(initial_values.get("first_name", "")),
            )
            self.entries["last_name"].insert(
                0,
                str(initial_values.get("last_name", "")),
            )
            self.entries["email_id"].insert(
                0,
                str(initial_values.get("email_id", "")),
            )
            self.entries["phone_number"].insert(
                0,
                str(initial_values.get("phone_number", "")),
            )

        self.entries["phone_number"].configure(
            validate="key",
            validatecommand=(
                self.register(self._is_allowed_phone_edit),
                "%P",
            ),
        )
        self.entries["email_id"].bind("<FocusOut>", self._validate_email_id)
        self.entries["phone_number"].bind(
            "<FocusOut>",
            self._validate_phone_number,
        )
        self.entries["email_id"].bind(
            "<FocusIn>",
            lambda _event: self._clear_field_after_error("email_id"),
        )
        self.entries["phone_number"].bind(
            "<FocusIn>",
            lambda _event: self._clear_field_after_error("phone_number"),
        )

        buttons = tk.Frame(form)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(16, 0))
        self.ok_button = tk.Button(
            buttons,
            text="OK",
            width=10,
            command=self._submit,
            state="disabled",
        )
        self.ok_button.pack(side="left", padx=(0, 8))
        tk.Button(
            buttons,
            text="Cancel",
            width=10,
            command=self._cancel,
        ).pack(side="left")

        form.grid_columnconfigure(1, weight=1)
        for field_var in self._field_vars.values():
            field_var.trace_add("write", self._on_fields_changed)
        self._update_ok_button()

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
        '''Closes the dialog without saving anything.'''
        self.destroy()

    @staticmethod
    def _is_allowed_phone_edit(proposed_value: str) -> bool:
        '''Returns True if the typed phone text has only digits, up to 10.'''
        return re.fullmatch(r"[0-9]{0,10}", proposed_value) is not None

    @staticmethod
    def _is_valid_email(email_id: str) -> bool:
        '''Returns True if the email looks like XXX@XXX.XXX.'''
        return (
            re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email_id)
            is not None
        )

    @staticmethod
    def _is_valid_phone_number(phone_number: str) -> bool:
        '''Returns True if the phone number is exactly 10 digits.'''
        return re.fullmatch(r"[0-9]{10}", phone_number) is not None

    def _on_fields_changed(self, *_args: str) -> None:
        '''Refreshes the OK button whenever any field text changes.'''
        self._update_ok_button()

    def _update_ok_button(self) -> bool:
        '''Enables OK only if all fields are valid, and returns that result.'''
        values = {
            field: entry.get().strip()
            for field, entry in self.entries.items()
        }
        form_valid = (
            all(values.values())
            and self._is_valid_email(values["email_id"])
            and self._is_valid_phone_number(self.entries["phone_number"].get())
        )
        self.ok_button.configure(state="normal" if form_valid else "disabled")
        return form_valid

    def _clear_field_after_error(self, field: str) -> None:
        '''Empties a field that failed validation when the user clicks into it.'''
        if field in self._clear_after_error:
            self._clear_after_error.discard(field)
            self.entries[field].delete(0, tk.END)

    def _validate_email_id(self, _event: tk.Event | None = None) -> None:
        '''Warns the user if the typed email is not in a valid format.'''
        email_id = self.entries["email_id"].get().strip()
        if email_id and not self._is_valid_email(email_id):
            self._clear_after_error.add("email_id")
            messagebox.showwarning(
                "Customer Info",
                "Email format is incorrect. Use XXX@XXX.XXX.",
                parent=self,
            )

    def _validate_phone_number(self, _event: tk.Event | None = None) -> None:
        '''Warns the user if the phone number is not exactly 10 digits.'''
        phone_number = self.entries["phone_number"].get()
        if phone_number and not self._is_valid_phone_number(phone_number):
            self._clear_after_error.add("phone_number")
            messagebox.showwarning(
                "Customer Info",
                "Phone number should be exactly 10 digits long.",
                parent=self,
            )

    def _submit(self, _event: tk.Event | None = None) -> None:
        '''Saves the customer info if valid, and raises an error if no handler.'''
        values = (
            self.entries["first_name"].get().strip(),
            self.entries["last_name"].get().strip(),
            self.entries["email_id"].get().strip(),
            self.entries["phone_number"].get().strip(),
        )
        if not self._update_ok_button():
            if not all(values):
                messagebox.showwarning(
                    "Customer Info",
                    "Fill in all fields before saving.",
                    parent=self,
                )
            return

        if (
            not self._is_valid_email(values[2])
            or not self._is_valid_phone_number(
                self.entries["phone_number"].get()
            )
        ):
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

    def _persist_customer_info(
        self,
        values: tuple[str, str, str, str],
    ) -> tuple[dict[str, str | int], bool]:
        '''Adds a new customer or updates the saved one, and returns the result.'''
        if self.initial_values is None:
            return backendservice.add_customer_info(*values)

        customer_info_id = self.initial_values.get("id")
        if not isinstance(customer_info_id, int):
            raise RuntimeError("Customer info is missing a valid record ID.")
        return backendservice.update_customer_info(customer_info_id, *values)