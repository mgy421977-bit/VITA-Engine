import json
import os
import queue
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox

import numpy as np
import soundcard as sc

APP_TITLE = "VITA Live Translate — Offline"
SAMPLE_RATE = 16000
CHANNELS = 1
CAPTURE_CHUNK_SECONDS = 0.8
TRANSCRIBE_WINDOW_SECONDS = 3.2
MIN_RMS = 0.004
MODEL_NAME = os.getenv("VITA_WHISPER_MODEL", "base")
DATA_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VITA" / "LiveTranslate"
MEMORY_FILE = DATA_DIR / "learned_glossary.json"


class LocalBrain:
    """Offline STT + translation with a persistent local glossary."""

    def __init__(self, status_cb):
        self.status_cb = status_cb
        self.transcriber = None
        self.translator_cache = {}
        self.memory = {}
        self.ready = False
        self._load_memory()

    def _status(self, text):
        self.status_cb(text)

    def _load_memory(self):
        try:
            if MEMORY_FILE.exists():
                data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.memory = data
        except Exception:
            self.memory = {}

    def _save_memory(self):
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = MEMORY_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.memory, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(MEMORY_FILE)
        except OSError:
            pass

    def load(self):
        if self.ready:
            return
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError("Yerel konuşma motoru yüklenemedi: faster-whisper") from exc

        self._status(f"Yerel Whisper modeli hazırlanıyor: {MODEL_NAME} … İlk çalıştırmada internet gerekebilir.")
        model_dir = DATA_DIR / "models" / MODEL_NAME
        model_dir.mkdir(parents=True, exist_ok=True)
        try:
            self.transcriber = WhisperModel(
                MODEL_NAME,
                device="cpu",
                compute_type="int8",
                download_root=str(model_dir),
            )
        except Exception as exc:
            raise RuntimeError(
                "Whisper modeli yüklenemedi. İlk çalıştırmada internet bağlantısını açık tutup tekrar deneyin."
            ) from exc
        self.ready = True
        self._status("Offline konuşma motoru hazır.")

    def _translation_model(self, src_code, dst_code):
        key = f"{src_code}->{dst_code}"
        if key in self.translator_cache:
            return self.translator_cache[key]
        try:
            from argostranslate import package, translate
        except ImportError as exc:
            raise RuntimeError("Yerel çeviri motoru yüklenemedi: argostranslate") from exc

        installed = translate.get_installed_languages()
        src = next((x for x in installed if x.code == src_code), None)
        dst = next((x for x in installed if x.code == dst_code), None)
        if not src or not dst or not any(t.to_lang.code == dst_code for t in src.translations_from):
            self._status(f"Yerel çeviri modeli indiriliyor ({src_code} → {dst_code})…")
            try:
                package.update_package_index()
                candidates = [
                    p for p in package.get_available_packages()
                    if p.from_code == src_code and p.to_code == dst_code
                ]
                if not candidates:
                    raise RuntimeError(f"Yerel çeviri paketi bulunamadı: {src_code}->{dst_code}")
                package.install_from_path(candidates[0].download())
            except Exception as exc:
                raise RuntimeError(
                    f"İlk çeviri modeli kurulamadı ({src_code}->{dst_code}). İnternet bağlantısını kontrol edin."
                ) from exc
            installed = translate.get_installed_languages()
            src = next(x for x in installed if x.code == src_code)
            dst = next(x for x in installed if x.code == dst_code)

        model = src.get_translation(dst)
        self.translator_cache[key] = model
        self._status("Offline çeviri motoru hazır.")
        return model

    def learn(self, source, translated, src_code, dst_code):
        key = f"{src_code}->{dst_code}:{' '.join(source.lower().split())}"
        if key and translated:
            self.memory[key] = translated
            self._save_memory()

    def process(self, audio, source_hint, target):
        self.load()
        dst_code = "tr" if target == "Türkçe" else "en"
        requested_src = {"Türkçe": "tr", "English": "en"}.get(source_hint)

        segments, info = self.transcriber.transcribe(
            np.asarray(audio, dtype=np.float32),
            language=requested_src,
            task="transcribe",
            beam_size=1,
            best_of=1,
            temperature=0,
            vad_filter=True,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        source = " ".join(s.text.strip() for s in segments if s.text.strip()).strip()
        if not source:
            return "", ""

        src_code = info.language or requested_src
        if src_code not in ("tr", "en"):
            raise RuntimeError(f"Algılanan dil desteklenmiyor: {src_code}")

        if src_code == dst_code:
            translated = source
        else:
            key = f"{src_code}->{dst_code}:{' '.join(source.lower().split())}"
            translated = self.memory.get(key)
            if translated is None:
                translated = self._translation_model(src_code, dst_code).translate(source)
                self.learn(source, translated, src_code, dst_code)

        return source, translated


class TranslatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("980x680")
        self.root.minsize(820, 580)
        self.running = False
        self.audio_q = queue.Queue(maxsize=6)
        self.audio_buffer = np.empty((0,), dtype=np.float32)
        self.buffer_lock = threading.Lock()
        self.brain = LocalBrain(self._set_status)
        self.source_lang = tk.StringVar(value="Auto")
        self.target_lang = tk.StringVar(value="Türkçe")
        self.status = tk.StringVar(value="Hazır — tamamen yerel çalışma modu.")
        self.speaker = tk.StringVar()
        self._build_ui()
        self._refresh_speakers()
        self.root.protocol("WM_DELETE_WINDOW", self.stop)

    def _set_status(self, text):
        self.root.after(0, lambda: self.status.set(text))

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="VITA Live Translate", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="Zoom / toplantı sesini yakalar → RAM'de canlı akış → yerel Whisper → yerel çeviri → altyazı. OpenRouter yok.",
        ).pack(anchor="w", pady=(2, 12))

        settings = ttk.LabelFrame(outer, text="Ayarlar", padding=10)
        settings.pack(fill="x")
        ttk.Label(settings, text="Kaynak dil").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Combobox(
            settings,
            textvariable=self.source_lang,
            values=["Auto", "Türkçe", "English"],
            state="readonly",
            width=18,
        ).grid(row=0, column=1, sticky="w")
        ttk.Label(settings, text="Hedef dil").grid(row=0, column=2, sticky="e", padx=8)
        ttk.Combobox(
            settings,
            textvariable=self.target_lang,
            values=["Türkçe", "English"],
            state="readonly",
            width=18,
        ).grid(row=0, column=3, sticky="w")

        ttk.Label(settings, text="Ses kaynağı").grid(row=1, column=0, sticky="w", pady=5)
        self.speaker_box = ttk.Combobox(settings, textvariable=self.speaker, state="readonly", width=58)
        self.speaker_box.grid(row=1, column=1, columnspan=2, sticky="ew")
        ttk.Button(settings, text="Yenile", command=self._refresh_speakers).grid(row=1, column=3, padx=8)
        settings.columnconfigure(1, weight=1)

        ttk.Label(settings, text=f"Whisper: {MODEL_NAME}").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Label(settings, text="Canlı pencere: 0,8 sn / çözümleme penceresi: 3,2 sn").grid(
            row=2, column=1, columnspan=3, sticky="w", pady=5
        )

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=10)
        self.start_btn = ttk.Button(buttons, text="▶ Canlı Çeviriyi Başlat", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(buttons, text="■ Durdur", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=8)
        ttk.Label(buttons, textvariable=self.status).pack(side="right")

        panes = ttk.Panedwindow(outer, orient="horizontal")
        panes.pack(fill="both", expand=True)
        src_frame = ttk.Labelframe(panes, text="Canlı duyulan", padding=8)
        dst_frame = ttk.Labelframe(panes, text="Canlı çeviri", padding=8)
        panes.add(src_frame, weight=1)
        panes.add(dst_frame, weight=1)
        self.source_text = tk.Text(src_frame, wrap="word", font=("Segoe UI", 12), state="disabled")
        self.source_text.pack(fill="both", expand=True)
        self.target_text = tk.Text(dst_frame, wrap="word", font=("Segoe UI", 12), state="disabled")
        self.target_text.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text=(
                "Gizlilik: Ham ses kalıcı olarak kaydedilmez ve buluta gönderilmez. "
                "İlk çalıştırmada gerekli yerel modeller indirilebilir; sonrasında internet olmadan çalışır."
            ),
            wraplength=920,
        ).pack(anchor="w", pady=(10, 0))

    def _refresh_speakers(self):
        try:
            names = [s.name for s in sc.all_speakers()]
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

    def start(self):
        if not self.speaker.get():
            messagebox.showwarning("Ses kaynağı yok", "Zoom sesinin çıktığı hoparlörü seçin.")
            return
        if self.running:
            return
        self.running = True
        self.audio_buffer = np.empty((0,), dtype=np.float32)
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status.set("Canlı akış başlatılıyor…")
        threading.Thread(target=self._capture_loop, daemon=True).start()
        threading.Thread(target=self._translation_loop, daemon=True).start()

    def stop(self):
        self.running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status.set("Durduruldu.")

    def _capture_loop(self):
        try:
            speaker = next(s for s in sc.all_speakers() if s.name == self.speaker.get())
            frames_per_chunk = int(SAMPLE_RATE * CAPTURE_CHUNK_SECONDS)
            with speaker.recorder(samplerate=SAMPLE_RATE, channels=CHANNELS, blocksize=0) as recorder:
                while self.running:
                    audio = recorder.record(numframes=frames_per_chunk)
                    mono = np.asarray(audio, dtype=np.float32)
                    if mono.ndim > 1:
                        mono = mono.mean(axis=1)
                    if mono.size == 0:
                        continue
                    rms = float(np.sqrt(np.mean(np.square(mono))))
                    if rms < MIN_RMS:
                        continue
                    try:
                        self.audio_q.put(mono.copy(), timeout=0.2)
                    except queue.Full:
                        try:
                            self.audio_q.get_nowait()
                        except queue.Empty:
                            pass
                        self.audio_q.put_nowait(mono.copy())
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.status.set(f"Ses yakalama hatası: {e}"))
            self.root.after(0, self.stop)

    def _translation_loop(self):
        target_frames = int(SAMPLE_RATE * TRANSCRIBE_WINDOW_SECONDS)
        while self.running:
            try:
                audio = self.audio_q.get(timeout=0.5)
            except queue.Empty:
                continue
            with self.buffer_lock:
                self.audio_buffer = np.concatenate((self.audio_buffer, audio))
                if self.audio_buffer.size < target_frames:
                    continue
                window = self.audio_buffer[-target_frames:].copy()
                self.audio_buffer = self.audio_buffer[-int(SAMPLE_RATE * 1.6):].copy()

            try:
                self._set_status("Canlı konuşma çözülüyor…")
                source, translated = self.brain.process(
                    window,
                    self.source_lang.get(),
                    self.target_lang.get(),
                )
                if source and translated:
                    self.root.after(0, lambda s=source: self._append(self.source_text, s))
                    self.root.after(0, lambda t=translated: self._append(self.target_text, t))
                    self._set_status("● CANLI — yerel çeviri aktif")
            except Exception as exc:
                self._set_status(f"Yerel motor hatası: {exc}")
                time.sleep(0.5)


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
