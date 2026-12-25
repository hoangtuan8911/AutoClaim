import tkinter as tk

import AutoClaim


def test_wait_cursor_covers_the_window_then_restores():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    button = tk.Button(app, cursor="hand2")
    button.pack()
    app.update_idletasks()
    app._set_wait_cursor(True)
    app._set_wait_cursor(True)
    assert app.cget("cursor") == "watch"
    assert button.cget("cursor") == "watch"
    app._set_wait_cursor(False)
    assert button.cget("cursor") == "watch"
    app._set_wait_cursor(False)
    assert app.cget("cursor") == ""
    assert button.cget("cursor") == "hand2"
    app._set_wait_cursor(False)
    app.destroy()
