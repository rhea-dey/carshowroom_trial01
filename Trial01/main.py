import tkinter as tk

from app.frontend.login_window import LoginWindow

if __name__ == "__main__":
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()