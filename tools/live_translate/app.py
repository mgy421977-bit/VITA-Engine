import json
import os
import queue
import tempfile
import threading
import time
import tkinter as tk
import wave
from pathlib import Path
from tkinter import ttk, messagebox

import numpy as np
import soundcard as sc

APP_TITLE = "VITA Live Translate — Offline"
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SECONDS = 3.0
MIN_RMS = 0.006
DATA_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VITA" / "LiveTranslate"
MEMORY_FILE = DATA_DIR / "learned_glossary.json"


class LocalBrain:
    """Local-only speech/translation brain with persistent private memory.

    Models are downloaded once when internet is available and then reused
    locally. No OpenRouter, cloud API or API key is used. Learned glossary
    entries stay on this Windows PC.
    """

    def __init__(self, status_cb):
        self.status_cb = status_cb
        self.transcriber = None
        self.translator_cache = {}
        self.memory = {}
        self.ready = False
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._load_memory()

    def _status(self, text):
        self.status_cb(text)

    def _load_memory(self):
        try:
            if MEMORY_FILE.exists():
                self.memory = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            self.memory = {}

    def _save_memory(self):
        try:
            tmp = MEMORY_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.memory, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(MEMORY_FILE)
        except OSError:
            pass

    def _translation_model(self, src_code, dst_code):
        key = f"{src_code}->{dst_code}"
        if key in self.translator_cache:
            return self.translator_cache[key]
        from argostranslate import package, translate
        installed = translate.get_installed_languages()
        src = next((x for x in installed if x.code == src_code), None)
        dst = next((x for x in installed if x.code == dst_code), None)
        if not src or not dst or not any(t.to_lang.code == dst_code for t in src.translations_from):
            self._status(f"Yerel çeviri modeli indiriliyor ({src_code} → {dst_code})…")
            package.update_package_index()
            candidates = [p for p in package.get_available_packages()
                          if p.from_code == src_code and p.to_code == dst_code]
            if not candidates:
                raise RuntimeError(f"Yerel çeviri paketi bulunamadı: {src_code}->{dst_code}")
            package.install_from_path(candidates[0].download())
            installed = translate.get_installed_languages()
            src = next(x for x in installed if x.code == src_code)
            dst = next(x for x in installed if x.code == dst_code)
        model = src.get_translation(dst)
        self.translator_cache[key] = model
        return model

    def load(self):
        if self.ready:
            return
        from faster_whisper import WhisperModel
        self._status("Yerel konuşma modeli hazırlanıyor… İlk çalıştırmada internet gerekebilir.")
        self.transcriber = WhisperModel("small", device="cpu", compute_type="int8")
        self.ready = True
        self._status("Offline konuşma motoru hazır.")

    def learn(self, source, translated, src_code, dst_code):
        key = " ".join(source.lower().split())
        if key:
            self.memory[f"{src_code}->{dst_code}:{key}"] = translated
            self._save_memory()

    def process(self, wav_path, source_hint, target):
        self.load()
        dst_code = "tr" if target == "Türkçe" else "en"
        requested_src = {"Türkçe": "tr", "English": "en"}.get(source_hint)
        segments, info = self.transcriber.transcribe(
            wav_path,
            language=requested_src,
            vad_filter=True,
            beam_size=1,
        )
        source = " ".join(s.text.strip() for s in segments if s.text.strip()).strip()
        if not source:
            return "", ""
        src_code = info.language or requested_src
        if not src_code:
            raise RuntimeError("Konuşma dili belirlenemedi.")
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
        self.root.geometry("920x620")
        self.root.minsize(760, 520)
        self.running = False
        self.audio_q = queue.Queue(maxsize=4)
        self.brain = LocalBrain(lambda text: self.root.after(0, lambda: self.status.set(text)))
        self.source_lang = tk.StringVar(value="Auto")
        self.target_lang = tk.StringVar(value="Türkçe")
        self.status = tk.StringVar(value="Hazır — tamamen yerel çalışma modu.")
        self.speaker = tk.StringVar()
        self._build_ui()
        self._refresh_speakers()
        self.root.protocol("WM_DELETE_WINDOW", self.stop)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="VITA Live Translate", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Zoom / toplantı sesini yakalar → yerel konuşma tanıma → yerel çeviri → ekranda altyazı. OpenRouter yok.").pack(anchor="w", pady=(2, 12))
        settings = ttk.LabelFrame(outer, text="Ayarlar", padding=10)
        settings.pack(fill="x")
        ttk.Label(settings, text="Kaynak dil").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Combobox(settings, textvariable=self.source_lang, values=["Auto", "Türkçe", "English"], state="readonly", width=18).grid(row=0, column=1, sticky="w")
        ttk.Label(settings, text="Hedef dil").grid(row=0, column=2, sticky="e", padx=8)
        ttk.Combobox(settings, textvariable=self.target_lang, values=["Türkçe", "English"], state="readonly", width=18).grid(row=0, column=3, sticky="w")
        ttk.Label(settings, text="Ses kaynağı").grid(row=1, column=0, sticky="w", pady=5)
        self.speaker_box = ttk.Combobox(settings, textvariable=self.speaker, state="readonly", width=52)
        self.speaker_box.grid(row=1, column=1, columnspan=2, sticky="ew")
        ttk.Button(settings, text="Yenile", command=self._refresh_speakers).grid(row=1, column=3, padx=8)
        settings.columnconfigure(1, weight=1)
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
        ttk.Label(outer, text="Gizlilik: Ham ses kaydedilmez ve çeviri buluta gönderilmez. İlk model kurulumu sırasında internet yalnızca model dosyalarını indirmek için kullanılır; model kurulduktan sonra uygulama tamamen offline çalışır. Öğrenilen çeviri eşleşmeleri yalnızca bu bilgisayardaki yerel hafızaya kaydedilir.", wraplength=860).pack(anchor="w", pady=(10, 0))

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
        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status.set("Yerel motor başlatılıyor…")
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
            with speaker.recorder(samplerate=SAMPLE_RATE, channels=CHANNELS, blocksize=0) as recorder:
                while self.running:
                    audio = recorder.record(numframes=int(SAMPLE_RATE * CHUNK_SECONDS))
                    mono = np.asarray(audio, dtype=np.float32)
                    if mono.ndim > 1:
                        mono = mono.mean(axis=1)
                    if float(np.sqrt(np.mean(np.square(mono)))) < MIN_RMS:
                        continue
                    try:
                        self.audio_q.put(mono.copy(), timeout=0.2)
                    except queue.Full:
                        pass
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.status.set(f"Ses yakalama hatası: {e}"))
            self.root.after(0, self.stop)

    def _translation_loop(self):
        while self.running:
            try:
                audio = self.audio_q.get(timeout=0.5)
            except queue.Empty:
                continue
            path = None
            try:
                self.status.set("Yerel konuşma tanınıyor…")
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    path = f.name
                pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
                with wave.open(path, "wb") as wf:
                    wf.setnchannels(CHANNELS)
                    wf.setsampwidth(2)
                    wf.setframerate(SAMPLE_RATE)
                    wf.writeframes(pcm.tobytes())
                source, translated = self.brain.process(path, self.source_lang.get(), self.target_lang.get())
                if source and translated:
                    self.root.after(0, lambda s=source: self._append(self.source_text, s))
                    self.root.after(0, lambda t=translated: self._append(self.target_text, t))
                    self.root.after(0, lambda: self.status.set("Offline canlı çeviri aktif — yerel hafıza güncelleniyor."))
            except Exception as exc:
                self.root.after(0, lambda e=str(exc): self.status.set(f"Yerel motor hatası: {e}"))
                time.sleep(1.0)
            finally:
                if path:
                    try:
                        os.remove(path)
                    except OSError:
                        pass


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
