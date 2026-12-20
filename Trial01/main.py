'''main.py starts the car showroom app. It opens the login window, and the
main window follows once the user logs in successfully.'''

import tkinter as tk

from app.frontend.login_window import LoginWindow

if __name__ == "__main__":
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()