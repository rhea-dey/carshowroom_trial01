import tkinter as tk
from tkinter import messagebox

from pathlib import Path
from PIL import Image, ImageOps, ImageTk

from app.frontend.catalog_page import CatalogPage

BACKGROUND_IMAGE = Path(__file__).resolve().parent.parent / "images" / "background.jpg"

class MainWindow:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self._load_window()
        self._build_header()
        self._build_catalog()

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
        tk.Label(header, text="RheaLaysa", bg="#35b4ef", fg="white", font=("Georgia", 20, "italic"), ).pack(side="left", padx=18)
        tk.Button(header, text="Help", font=("Arial", 14), bg="#66d9e8", relief="flat",padx=18,command=self._show_help,).pack(side="right", padx=8, pady=7)

    def _build_catalog(self) -> None:
        self.catalog_frame = tk.Frame(self.window, bg="white")
        self.catalog_frame.pack(fill="both", expand=True)
        self.catalog = CatalogPage(self.catalog_frame)
        self.catalog.pack(fill="both", expand=True)

    def _show_help(self) -> None:
        messagebox.showinfo(
            "Help",
            "Search for a car, then select a card to view its specifications and customize it.",
            parent=self.window,
        )