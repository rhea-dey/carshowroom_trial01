import tkinter as tk
from tkinter import messagebox, ttk
from PIL import ImageTk
from pathlib import Path
from typing import Any
from PIL import Image, ImageTk

from app.backend.backend_service import backendservice
from app.frontend.main_window import MainWindow
from app.frontend.assets.theme import COLORS, FONTS, WINDOW_SIZES

ICON_PATH = Path(__file__).resolve().parent / "assets" / "rl.ico"

class LoginWindow:
    '''LoginWindow shows the sign-in screen and opens the main window after a
    successful login. It uses the backend service to check the username and
    password.'''

    def __init__(self, root: tk.Tk) -> None:
        '''Builds the login screen with username and password boxes and buttons.'''
        self.root = root
        
        WIDTH, HEIGHT = WINDOW_SIZES["login"]
        x = (root.winfo_screenwidth() - WIDTH) // 2
        y = (root.winfo_screenheight() - HEIGHT) // 2
        root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")
        root.resizable(False, False)

        icon_image: Any = ImageTk.PhotoImage(Image.open(ICON_PATH))
        root.iconphoto(True, icon_image)
        root.title("Login")
        root.configure(bg=COLORS["window_background"])

        frame_width, frame_height = WINDOW_SIZES["login_card"]
        frame = tk.Frame(root, bg=COLORS["card"], padx=34, pady=30)
        frame.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            width=frame_width,
            height=frame_height,
        )

        tk.Label(
            frame,
            text="RheaLasya Cars",
            bg=COLORS["card"],
            fg=COLORS["login_title_text"],
            font=FONTS["login_brand"],
        ).pack(anchor="w")

        tk.Label(
            frame,
            text="Sign in to continue",
            bg=COLORS["card"],
            fg=COLORS["login_support_text"],
            font=FONTS["login_support"],
        ).pack(anchor="w", pady=(5, 24))

        username_row = tk.Frame(frame, bg=COLORS["card"])
        username_row.pack(fill="x", pady=(0, 16))
        tk.Label(
            username_row,
            text="Username",
            bg=COLORS["card"],
            fg=COLORS["login_label_text"],
        ).pack(side="left", padx=(0, 12))
        self.username = ttk.Entry(username_row)
        self.username.pack(side="left", fill="x", expand=True, ipady=7)

        password_row = tk.Frame(frame, bg=COLORS["card"])
        password_row.pack(fill="x", pady=(0, 16))
        tk.Label(
            password_row,
            text="Password",
            bg=COLORS["card"],
            fg=COLORS["login_label_text"],
        ).pack(side="left", padx=(0, 12))
        self.password = ttk.Entry(password_row, show="•")
        self.password.pack(side="left", fill="x", expand=True, ipady=7)

        buttons = tk.Frame(frame, bg=COLORS["card"])
        buttons.pack(fill="x")
        ttk.Button(
            buttons,
            text="Sign in",
            command=self._open_mainwindow,
        ).pack(side="left", fill="x", expand=True, ipady=5)
        ttk.Button(
            buttons,
            text="Cancel",
            command=root.destroy,
        ).pack(side="left", fill="x", expand=True, ipady=5, padx=(8, 0))

        self.username.focus_set()

    def _open_mainwindow(self) -> None:
        '''Checks the typed login and opens the main window, or shows an error.'''
        if not self.username.get().strip() or not self.password.get().strip():
            messagebox.showwarning(
                "Sign in",
                "Enter a username and password to continue",
                parent=self.root,
            )
            return
        
        try:
            backendservice.login(
                self.username.get().strip(),
                self.password.get().strip(),
            )
        except ValueError:
            messagebox.showerror(
                "Login failed",
                "Invalid username or password.",
                parent=self.root,
            )
            return

        self.main_window = MainWindow(self.root)