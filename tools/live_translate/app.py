import io
import os
import queue
import threading
import time
import wave
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import soundcard as sc
from openai import OpenAI

APP_TITLE = "VITA Live Translate"
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SECONDS = 2.4
MIN_RMS = 0.006


class TranslatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("920x620")
        self.root.minsize(760, 520)
        self.running = False
        self.audio_thread = None
        self.worker_thread = None
        self.audio_q = queue.Queue(maxsize=4)
        self.client = None
        self.last_source = ""

        self.source_lang = tk.StringVar(value="Auto")
        self.target_lang = tk.StringVar(value="Türkçe")
        self.status = tk.StringVar(value="Hazır — Zoom sesini sistem hoparlöründen yakalayabilir.")
        self.api_key = tk.StringVar(value=os.getenv("OPENAI_API_KEY", ""))

        self._build_ui()
        self._refresh_speakers()
        self.root.protocol("WM_DELETE_WINDOW", self.stop)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="VITA Live Translate", font=("Segoe UI", 20, "bold"))
        title.pack(anchor="w")
        ttk.Label(
            outer,
            text="Konuşmadan, gerçek zamanlı altyazı çevirisi. Zoom sesini yakalar → konuşmayı metne çevirir → hedef dile çevirir.",
        ).pack(anchor="w", pady=(2, 12))

        settings = ttk.LabelFrame(outer, text="Ayarlar", padding=10)
        settings.pack(fill="x")

        ttk.Label(settings, text="OpenAI API Key").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        ttk.Entry(settings, textvariable=self.api_key, show="•", width=52).grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(settings, text="Anahtar diske kaydedilmez.").grid(row=0, column=2, sticky="w", padx=8)

        ttk.Label(settings, text="Kaynak dil").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Combobox(settings, textvariable=self.source_lang, values=["Auto", "Türkçe", "English", "Deutsch", "Français", "Español"], state="readonly", width=18).grid(row=1, column=1, sticky="w", pady=5)
        ttk.Label(settings, text="Hedef dil").grid(row=1, column=2, sticky="e", padx=8)
        ttk.Combobox(settings, textvariable=self.target_lang, values=["Türkçe", "English", "Deutsch", "Français", "Español"], state="readonly", width=18).grid(row=1, column=3, sticky="w", pady=5)

        self.speaker = tk.StringVar()
        ttk.Label(settings, text="Ses kaynağı").grid(row=2, column=0, sticky="w", pady=5)
        self.speaker_box = ttk.Combobox(settings, textvariable=self.speaker, state="readonly", width=52)
        self.speaker_box.grid(row=2, column=1, columnspan=2, sticky="ew", pady=5)
        ttk.Button(settings, text="Yenile", command=self._refresh_speakers).grid(row=2, column=3, padx=8)
        settings.columnconfigure(1, weight=1)
        settings.columnconfigure(2, weight=0)

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=10)
        self.start_btn = ttk.Button(buttons, text="▶ Çeviriyi Başlat", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(buttons, text="■ Durdur", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=8)
        ttk.Label(buttons, textvariable=self.status).pack(side="right")

        panes = ttk.Panedwindow(outer, orient="horizontal")
        panes.pack(fill="both", expand=True)

        src_frame = ttk.Labelframe(panes, text="Duyulan", padding=8)
        dst_frame = ttk.Labelframe(panes, text="Çeviri", padding=8)
        panes.add(src_frame, weight=1)
        panes.add(dst_frame, weight=1)

        self.source_text = tk.Text(src_frame, wrap="word", font=("Segoe UI", 12), state="disabled")
        self.source_text.pack(fill="both", expand=True)
        self.target_text = tk.Text(dst_frame, wrap="word", font=("Segoe UI", 12), state="disabled")
        self.target_text.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text="Gizlilik: Ses yalnızca çeviri isteği için API'ye gönderilir; ham ses dosyası kaydedilmez. Toplantı katılımcılarının bilgilendirilmesi ve ilgili kurallara uyulması kullanıcı sorumluluğundadır.",
            wraplength=860,
        ).pack(anchor="w", pady=(10, 0))

    def _refresh_speakers(self):
        try:
            speakers = sc.all_speakers()
            names = [s.name for s in speakers]
            self.speaker_box["values"] = names
            if names and self.speaker.get() not in names:
                self.speaker.set(names[0])
            self.status.set(f"{len(names)} ses kaynağı bulundu.")
        except Exception as exc:
            self.status.set(f"Ses aygıtları okunamadı: {exc}")

    def _append(self, widget, text):
        widget.configure(state="normal")
        widget.insert("end", text + "\n\n")
        widget.see("end")
        widget.configure(state="disabled")

    @staticmethod
    def _wav_bytes(audio: np.ndarray) -> bytes:
        pcm = np.clip(audio, -1.0, 1.0)
        pcm = (pcm * 32767).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(pcm.tobytes())
        return buf.getvalue()

    def start(self):
        key = self.api_key.get().strip()
        if not key:
            messagebox.showwarning("API Key gerekli", "OpenAI API Key girin veya OPENAI_API_KEY ortam değişkenini tanımlayın.")
            return
        if not self.speaker.get():
            messagebox.showwarning("Ses kaynağı yok", "Zoom sesinin çıktığı hoparlörü seçin.")
            return
        try:
            self.client = OpenAI(api_key=key)
        except Exception as exc:
            messagebox.showerror("Başlatılamadı", str(exc))
            return

        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status.set("Dinliyor…")
        self.audio_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.worker_thread = threading.Thread(target=self._translation_loop, daemon=True)
        self.audio_thread.start()
        self.worker_thread.start()

    def stop(self):
        self.running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status.set("Durduruldu.")

    def _capture_loop(self):
        try:
            speaker = next(s for s in sc.all_speakers() if s.name == self.speaker.get())
            with speaker.recorder(samplerate=SAMPLE_RATE, channels=CHANNELS, blocksize=0) as recorder:
                while self.running:
                    frames = int(SAMPLE_RATE * CHUNK_SECONDS)
                    audio = recorder.record(numframes=frames)
                    if audio is None or len(audio) == 0:
                        continue
                    mono = np.asarray(audio, dtype=np.float32)
                    if mono.ndim > 1:
                        mono = mono.mean(axis=1)
                    rms = float(np.sqrt(np.mean(np.square(mono))))
                    if rms < MIN_RMS:
                        continue
                    try:
                        self.audio_q.put(mono.copy(), timeout=0.2)
                    except queue.Full:
                        pass
        except Exception as exc:
            self.root.after(0, lambda: self.status.set(f"Ses yakalama hatası: {exc}"))
            self.root.after(0, self.stop)

    def _translation_loop(self):
        while self.running:
            try:
                audio = self.audio_q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self.root.after(0, lambda: self.status.set("Konuşma algılanıyor…"))
                wav = self._wav_bytes(audio)
                filename = "chunk.wav"
                transcription = self.client.audio.transcriptions.create(
                    model="gpt-4o-mini-transcribe",
                    file=(filename, wav, "audio/wav"),
                    prompt=self.last_source[-1000:],
                )
                source = getattr(transcription, "text", "").strip()
                if not source:
                    continue
                self.last_source = (self.last_source + " " + source)[-4000:]
                target = self.target_lang.get()
                source_hint = self.source_lang.get()
                instruction = (
                    f"Translate the following spoken meeting segment into {target}. "
                    "Return only the translation, no explanation. Preserve names, numbers, acronyms and technical terms. "
                    f"Source language hint: {source_hint}.\n\n{source}"
                )
                response = self.client.responses.create(
                    model="gpt-5.6-luna",
                    input=instruction,
                    max_output_tokens=500,
                )
                translated = response.output_text.strip()
                self.root.after(0, lambda s=source: self._append(self.source_text, s))
                self.root.after(0, lambda t=translated: self._append(self.target_text, t))
                self.root.after(0, lambda: self.status.set("Canlı çeviri aktif."))
            except Exception as exc:
                self.root.after(0, lambda e=str(exc): self.status.set(f"API/çeviri hatası: {e}"))
                time.sleep(1.0)


def main():
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.15)
    except Exception:
        pass
    TranslatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
