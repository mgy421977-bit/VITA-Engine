from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, scrolledtext

APP_NAME = "VITA Engine"
APP_VERSION = "0.1.0"
APP_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VITAEngine"
DB_PATH = APP_DIR / "memory.db"


class LocalMemory:
    def __init__(self, path: Path = DB_PATH) -> None:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS memory (id TEXT PRIMARY KEY, question TEXT, answer TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        self.db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        self.db.commit()

    def get(self, key: str, default: str = "") -> str:
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set(self, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))
        self.db.commit()

    def remember(self, question: str, answer: str) -> None:
        self.db.execute("INSERT INTO memory(id,question,answer) VALUES(?,?,?)", (uuid.uuid4().hex, question, answer))
        self.db.commit()

    def close(self) -> None:
        self.db.close()


class PrivacyGate:
    PII_PATTERNS = [
        re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I),
        re.compile(r"\b(?:\+?90|0)?5\d{9}\b"),
        re.compile(r"\b\d{11}\b"),
    ]

    @classmethod
    def redact(cls, text: str) -> tuple[str, list[str]]:
        findings: list[str] = []
        result = text
        for pattern in cls.PII_PATTERNS:
            if pattern.search(result):
                findings.append("possible personal identifier")
                result = pattern.sub("[REDACTED]", result)
        return result, findings


class KnowledgeContribution:
    @staticmethod
    def build(text: str, topic: str = "general") -> dict:
        sanitized, findings = PrivacyGate.redact(text)
        digest = hashlib.sha256(sanitized.encode("utf-8")).hexdigest()
        return {
            "knowledge_id": f"K-{digest[:20].upper()}",
            "topic": topic,
            "content": sanitized,
            "privacy_findings": findings,
            "share_scope": "community",
            "provenance": "local-user-approved",
        }


class CognitiveEngine:
    """Small local-first cognitive shell; existing VITA calculation modules remain untouched."""

    def __init__(self, memory: LocalMemory) -> None:
        self.memory = memory

    def answer(self, question: str) -> str:
        q = question.lower().strip()
        if not q:
            return "Lütfen bir soru veya hesaplama girin."

        if any(x in q for x in ("ges", "güneş", "solar", "pv")):
            return self._pv_hint(question)
        if any(x in q for x in ("bess", "batarya", "depolama")):
            return self._bess_hint(question)
        if any(x in q for x in ("yağmur", "rainwater", "su toplama")):
            return self._water_hint(question)
        if any(x in q for x in ("karbon", "co2", "emisyon")):
            return self._carbon_hint(question)
        return (
            "VITA Cognitive Engine yerel modda çalışıyor.\n\n"
            "Problemi tanımladım. Bir sonraki aşamada ilgili VITA modülünü, "
            "MITOS araştırmasını veya harici AI sağlayıcısını çağırabilecek şekilde "
            "tasarlanmıştır. Bu prototipte özel veriler otomatik paylaşılmaz.\n\n"
            f"Soru: {question}\n\n"
            "İnsan kararı: VITA öneri ve senaryo üretir; nihai karar kullanıcıya aittir."
        )

    @staticmethod
    def _pv_hint(question: str) -> str:
        return ("GES çalışma alanı algılandı.\n\n"
                "VITA; kurulu güç, panel/inverter seçimi, üretim, BOM ve finansal "
                "senaryoları birlikte değerlendirebilir. Sayısal hesap için kWp, "
                "lokasyon, tüketim ve hedef bilgilerini girin.\n\n" + question)

    @staticmethod
    def _bess_hint(question: str) -> str:
        return ("BESS çalışma alanı algılandı.\n\n"
                "VITA; güç (kW), enerji kapasitesi (kWh), çevrim, yük profili ve "
                "ekonomik senaryoları birlikte değerlendirecek şekilde tasarlanmıştır.\n\n" + question)

    @staticmethod
    def _water_hint(question: str) -> str:
        return "Su yönetimi çalışma alanı algılandı. Yağmur suyu/geri kullanım hesabı için çatı alanı, yağış ve verim bilgilerini sağlayın.\n\n" + question

    @staticmethod
    def _carbon_hint(question: str) -> str:
        return "Karbon/emisyon çalışma alanı algılandı. Emisyon faktörü yılı ve kaynak türü açıkça belirtilmeden sessiz varsayım yapılmaz.\n\n" + question


class VITAApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_NAME} — Cognitive Engine")
        self.geometry("1050x720")
        self.minsize(900, 600)
        self.memory = LocalMemory()
        self.cognitive = CognitiveEngine(self.memory)
        self._first_run_gate()
        self._build_ui()

    def _first_run_gate(self) -> None:
        if self.memory.get("consent_version"):
            return
        dialog = tk.Toplevel(self)
        dialog.title("VITA Engine — Bilgi ve Gizlilik")
        dialog.geometry("720x480")
        dialog.transient(self)
        dialog.grab_set()
        tk.Label(dialog, text="VITA ENGINE", font=("Segoe UI", 22, "bold")).pack(pady=(25, 5))
        text = ("VITA sorularınızı cevaplamak, hesaplamalar yapmak ve ihtiyaç duyduğu "
                "bilgiyi araştırmak için tasarlanmıştır.\n\n"
                "VITA'nın gelişmesine katkıda bulunmak isterseniz, açıkça izin verdiğiniz "
                "katkılar kişisel ve kurumsal kimliklerden arındırıldıktan sonra ortak bilgi "
                "ağına Knowledge-ID olarak aktarılabilir.\n\n"
                "Özel dosyalarınız, şifreleriniz ve gizli bilgileriniz otomatik olarak paylaşılmaz. "
                "Paylaşım öncesi izin ve gizlilik kapısı uygulanır.\n\n"
                "Şahsi belgeleriniz için Şahsi Dosyalar klasörünü tercih ediniz.\n\n"
                "Bu tercih daha sonra ayarlardan değiştirilebilir.")
        tk.Label(dialog, text=text, justify="left", wraplength=630, font=("Segoe UI", 11)).pack(padx=35, pady=15)
        buttons = tk.Frame(dialog)
        buttons.pack(pady=10)
        def choose(value: str) -> None:
            self.memory.set("consent_version", "1")
            self.memory.set("knowledge_share", value)
            dialog.destroy()
        tk.Button(buttons, text="EVET — KATKI SAĞLA", width=22, command=lambda: choose("yes")).pack(side="left", padx=8)
        tk.Button(buttons, text="HAYIR — YEREL MOD", width=22, command=lambda: choose("no")).pack(side="left", padx=8)
        self.wait_window(dialog)

    def _build_ui(self) -> None:
        header = tk.Frame(self, padx=18, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="VITA ENGINE", font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Label(header, text="Cognitive + Engineering Engine", font=("Segoe UI", 10)).pack(side="left", padx=15, pady=7)
        self.status = tk.Label(header, text="● Local-first", font=("Segoe UI", 10))
        self.status.pack(side="right")

        body = tk.Frame(self, padx=18)
        body.pack(fill="both", expand=True)
        left = tk.Frame(body)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(body, width=260)
        right.pack(side="right", fill="y", padx=(15, 0))

        tk.Label(left, text="Soru / Problem", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.input = scrolledtext.ScrolledText(left, height=7, wrap="word", font=("Segoe UI", 11))
        self.input.pack(fill="x", pady=(5, 8))
        self.input.bind("<Control-Return>", lambda _e: self.run())
        tk.Button(left, text="ÇALIŞTIR", command=self.run, height=2).pack(anchor="e")
        tk.Label(left, text="VITA Sonucu", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(15, 5))
        self.output = scrolledtext.ScrolledText(left, wrap="word", font=("Segoe UI", 11), state="disabled")
        self.output.pack(fill="both", expand=True)

        tk.Label(right, text="VITA Katkı Merkezi", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        share = self.memory.get("knowledge_share", "no") == "yes"
        self.share_var = tk.BooleanVar(value=share)
        tk.Checkbutton(right, text="Anonim katkıya izin ver", variable=self.share_var, command=self.save_share).pack(anchor="w", pady=8)
        tk.Label(right, text="Özel veri otomatik paylaşılmaz.\nKatkı göndermeden önce içerik gösterilir.", justify="left", wraplength=240).pack(anchor="w")
        tk.Button(right, text="Örnek Knowledge-ID", command=self.preview_knowledge).pack(fill="x", pady=(20, 5))
        tk.Button(right, text="Belleği Aç", command=self.show_memory).pack(fill="x", pady=5)
        tk.Label(right, text=f"Sürüm {APP_VERSION}\nANNE cognitive architecture adapted\nVITA calculators remain in core modules.", justify="left", fg="gray", wraplength=240).pack(anchor="w", pady=25)

    def save_share(self) -> None:
        self.memory.set("knowledge_share", "yes" if self.share_var.get() else "no")
        self.status.config(text="● Contribution ON" if self.share_var.get() else "● Local-first")

    def run(self) -> None:
        question = self.input.get("1.0", "end").strip()
        if not question:
            return
        self._set_output("VITA çalışıyor...\n\n")
        def work() -> None:
            answer = self.cognitive.answer(question)
            self.memory.remember(question, answer)
            self.after(0, lambda: self._set_output(answer))
        threading.Thread(target=work, daemon=True).start()

    def _set_output(self, text: str) -> None:
        self.output.config(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.config(state="disabled")

    def preview_knowledge(self) -> None:
        question = self.input.get("1.0", "end").strip() or "Örnek anonim mühendislik bilgisi"
        if not self.share_var.get():
            messagebox.showinfo("Paylaşım kapalı", "Anonim katkı izni kapalı. Bilgi ağında paylaşım yapılmaz.")
            return
        package = KnowledgeContribution.build(question)
        text = json.dumps(package, ensure_ascii=False, indent=2)
        if messagebox.askyesno("Knowledge-ID Önizleme", text + "\n\nBu katkıyı paylaşılabilir bilgi olarak işaretlemek ister misiniz?"):
            messagebox.showinfo("Hazır", f"Knowledge-ID oluşturuldu:\n{package['knowledge_id']}\n\nBu prototipte ağ aktarımı kapalıdır.")

    def show_memory(self) -> None:
        count = self.memory.db.execute("SELECT COUNT(*) FROM memory").fetchone()[0]
        messagebox.showinfo("VITA Memory", f"Yerel bilişsel kayıt sayısı: {count}\n\nBellek bu prototipte cihazda tutulur.")

    def destroy(self) -> None:
        self.memory.close()
        super().destroy()


if __name__ == "__main__":
    VITAApp().mainloop()
