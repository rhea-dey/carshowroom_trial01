import tkinter as tk
from tkinter import messagebox
from typing import Callable

class CustomerInfoDialog(tk.Toplevel):
    """Collect and save customer contact information."""

    def __init__(
        self,
        parent: tk.Misc,
        on_save: Callable[[str, str, str, str], bool],
        initial_values: dict[str, str | int] | None = None,
        on_cancel: Callable[[], None] | None = None,
    ):
        super().__init__(parent)
        self.on_save = on_save
        self.on_cancel = on_cancel
        self.title("Customer Info")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        form = tk.Frame(self, padx=22, pady=18)
        form.pack(fill="both", expand=True)
        self.entries: dict[str, tk.Entry] = {}
        for row, (field, label) in enumerate(
            (
                ("first_name", "First name"),
                ("last_name", "Last name"),
                ("email_id", "Email ID"),
                ("phone_number", "Phone number"),
            )
        ):
            tk.Label(form, text=label, anchor="w").grid(
                row=row,
                column=0,
                sticky="w",
                padx=(0, 12),
                pady=6,
            )
            entry = tk.Entry(form, width=34)
            entry.grid(row=row, column=1, sticky="ew", pady=6)
            if initial_values is not None:
                entry.insert(0, str(initial_values.get(field, "")))
            self.entries[field] = entry

        buttons = tk.Frame(form)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(16, 0))
        tk.Button(buttons, text="OK", width=10, command=self._submit).pack(
            side="left",
            padx=(0, 8),
        )
        tk.Button(buttons, text="Cancel", width=10, command=self._cancel).pack(
            side="left"
        )

        form.grid_columnconfigure(1, weight=1)
        self.bind("<Return>", lambda _event: self._submit())
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        self.geometry(f"+{x}+{y}")
        self.grab_set()
        self.entries["first_name"].focus_set()

    def _cancel(self) -> None:
        if self.on_cancel is not None:
            self.on_cancel()
        self.destroy()

    def _submit(self) -> None:
        values = tuple(
            self.entries[field].get().strip()
            for field in ("first_name", "last_name", "email_id", "phone_number")
        )
        if not all(values):
            messagebox.showwarning(
                "Customer Info",
                "Fill in all fields before saving.",
                parent=self,
            )
            return
        if self.on_save(*values):
            self.destroy()