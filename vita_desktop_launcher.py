"""Windows desktop launcher for the local VITA Invoice Intelligence prototype.

Starts the existing loopback HTTP application in-process, opens the default
browser, and provides a small control window for a clean shutdown.
"""
from __future__ import annotations

import threading
import webbrowser
from http.server import ThreadingHTTPServer

from vita_invoice_intelligence_app import Handler

HOST = "127.0.0.1"
PORT = 8766
URL = f"http://{HOST}:{PORT}"


def create_server(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    """Create the existing VITA handler on loopback only."""
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def main() -> None:
    # tkinter is part of the standard Windows Python distribution.
    import tkinter as tk
    from tkinter import messagebox, ttk

    try:
        server = create_server()
    except OSError as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "VITA başlatılamadı",
            "VITA yerel bağlantı noktasını (8766) açamadı.\n"
            "Başka bir VITA örneği çalışıyor olabilir.\n\n"
            f"Teknik ayrıntı: {exc}",
        )
        root.destroy()
        return

    worker = threading.Thread(
        target=server.serve_forever,
        name="VITA-local-server",
        daemon=True,
    )
    worker.start()

    root = tk.Tk()
    root.title("VITA Invoice Intelligence")
    root.geometry("420x205")
    root.resizable(False, False)
    root.configure(padx=22, pady=18)

    title = ttk.Label(root, text="VITA", font=("Segoe UI", 20, "bold"))
    title.pack(anchor="w")
    subtitle = ttk.Label(
        root,
        text="Invoice Intelligence · Yerel çalışma alanı",
        font=("Segoe UI", 10),
    )
    subtitle.pack(anchor="w", pady=(0, 12))

    status = ttk.Label(
        root,
        text=f"Çalışıyor · {URL}",
        foreground="#16834a",
    )
    status.pack(anchor="w", pady=(0, 14))

    def open_app() -> None:
        webbrowser.open(URL, new=1)

    def close_app() -> None:
        status.configure(text="VITA kapatılıyor…", foreground="#9a6700")
        close_button.configure(state="disabled")
        open_button.configure(state="disabled")
        try:
            server.shutdown()
            server.server_close()
        finally:
            root.destroy()

    buttons = ttk.Frame(root)
    buttons.pack(fill="x")
    open_button = ttk.Button(buttons, text="VITA'yı Aç", command=open_app)
    open_button.pack(side="left")
    close_button = ttk.Button(buttons, text="VITA'yı Kapat", command=close_app)
    close_button.pack(side="right")

    root.protocol("WM_DELETE_WINDOW", close_app)
    root.after(500, open_app)
    root.mainloop()


if __name__ == "__main__":
    main()
