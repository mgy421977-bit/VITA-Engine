"""VITA Live Translate launcher with automatic Zoom detection.

Starts the normal offline translator UI and a consent-gated Zoom bridge.
When Zoom is detected, the user is asked whether live translation should be
activated. With consent, the bridge watches local Zoom transcript/recording
files, creates a session manifest, and forwards attributed captions into the
local VITA translator memory.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from app import TranslatorApp
from zoom_bridge import ZoomBridge


def main() -> None:
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.15)
    except Exception:
        pass

    app = TranslatorApp(root)

    def ask_zoom(message: str) -> bool:
        return messagebox.askyesno(
            "VITA Live Translate",
            message
            + "\n\nOnay verirseniz VITA, erişebildiği Zoom yerel transkript/kayıt dosyalarını izler ve konuşmacı isimlerini yerel kişi hafızasına bağlar. Ham ses buluta gönderilmez.",
            parent=root,
        )

    def translate_caption(local_id: str, display_name: str, text: str) -> None:
        # Zoom transcript files may not carry language codes in local formats.
        # Use the selected target to pick the opposite source for the first MVP.
        target = app.target_lang.get()
        source_hint = app.source_lang.get()
        if source_hint == "Auto":
            source_hint = "English" if target == "Türkçe" else "Türkçe"
        src_code = "tr" if source_hint == "Türkçe" else "en"
        dst_code = "tr" if target == "Türkçe" else "en"
        try:
            if src_code == dst_code:
                translated = text
            else:
                model = app.brain._translation_model(src_code, dst_code)
                translated = model.translate(text)
            app.brain.learn(text, translated, src_code, dst_code)
            app.root.after(0, lambda: app._append(app.source_text, f"[{display_name}] {text}"))
            app.root.after(0, lambda: app._append(app.target_text, f"[{display_name}] {translated}"))
            app._set_status(f"● CANLI — {display_name} ({local_id})")
        except Exception as exc:
            app._set_status(f"Zoom yerel transkript hatası: {exc}")

    bridge = ZoomBridge(
        on_zoom_detected=ask_zoom,
        on_caption=translate_caption,
        on_status=app._set_status,
    )
    bridge.start()

    def close() -> None:
        bridge.stop()
        app.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
