import AutoClaim


def test_ot_settings_helpers_exist_and_save_does_not_crash():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    try:
        for child in list(app.winfo_children()):
            try:
                if child.winfo_class() == "Toplevel":
                    child.withdraw()
            except Exception:
                pass
        bad = app._ot_settings_problems()
        assert isinstance(bad, set)
        app._paint_ot_settings(bad)
        app.open_settings()
        app.update_idletasks()
        app.save_settings()
    finally:
        app.destroy()
