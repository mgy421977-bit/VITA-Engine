import hashlib
import json
import os
import queue
import re
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox

import numpy as np
import soundcard as sc

from speaker_id import SpeakerIdentifier

APP_TITLE = "VITA Live Translate — Offline"
SAMPLE_RATE = 16000
CHANNELS = 1
CAPTURE_CHUNK_SECONDS = 0.8
TRANSCRIBE_WINDOW_SECONDS = 2.4
SPEAKER_WINDOW_SECONDS = 1.6
MIN_RMS = 0.004
MODEL_NAME = os.getenv("VITA_WHISPER_MODEL", "base")
DATA_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VITA" / "LiveTranslate"
MEMORY_FILE = DATA_DIR / "learned_glossary.json"
ZOOM_ROOTS = [
    Path.home() / "Documents" / "Zoom",
    Path.home() / "Downloads",
    Path.home() / "Desktop",
    Path.home() / "Videos" / "Zoom",
]
ZOOM_LINKS_FILE = DATA_DIR / "zoom_participant_links.json"


class LocalBrain:
    """Offline speech recognition, translation, memory and speaker ID."""

    def __init__(self, status_cb):
        self.status_cb = status_cb
        self.transcriber = None
        self.translator_cache = {}
        self.memory = {}
        self.ready = False
        self.speakers = SpeakerIdentifier(threshold=0.70)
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
        self._status(f"Yerel Whisper modeli hazırlanıyor: {MODEL_NAME} …")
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
            raise RuntimeError("Whisper modeli yüklenemedi. İlk çalıştırmada internet bağlantısını açıp tekrar deneyin.") from exc
        self.ready = True
        self._status("Offline konuşma motoru hazır.")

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
            try:
                package.update_package_index()
                candidates = [p for p in package.get_available_packages() if p.from_code == src_code and p.to_code == dst_code]
                if not candidates:
                    raise RuntimeError(f"Yerel çeviri paketi bulunamadı: {src_code}->{dst_code}")
                package.install_from_path(candidates[0].download())
            except Exception as exc:
                raise RuntimeError(f"İlk çeviri modeli kurulamadı ({src_code}->{dst_code}).") from exc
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
            return "", "", None
        src_code = info.language or requested_src
        if src_code not in ("tr", "en"):
            return source, source, None
        if src_code == dst_code:
            translated = source
        else:
            key = f"{src_code}->{dst_code}:{' '.join(source.lower().split())}"
            translated = self.memory.get(key)
            if translated is None:
                translated = self._translation_model(src_code, dst_code).translate(source)
                self.learn(source, translated, src_code, dst_code)
        return source, translated, src_code

    def enroll_speaker(self, name, audio):
        return self.speakers.enroll(name, audio)

    def identify_speaker(self, audio):
        return self.speakers.identify(audio)

    def translate_text(self, text, source_hint, target):
        text = " ".join(str(text).split()).strip()
        if not text:
            return ""
        dst_code = "tr" if target == "Türkçe" else "en"
        src_code = {"Türkçe": "tr", "English": "en"}.get(source_hint)
        if not src_code:
            src_code = "en" if dst_code == "tr" else "tr"
        if src_code == dst_code:
            translated = text
        else:
            key = f"{src_code}->{dst_code}:{text.lower()}"
            translated = self.memory.get(key)
            if translated is None:
                translated = self._translation_model(src_code, dst_code).translate(text)
                self.learn(text, translated, src_code, dst_code)
        return translated


class TranslatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1060x760")
        self.root.minsize(900, 650)
        self.running = False
        self.enrolling = False
        self.zoom_running = False
        self.zoom_offsets = {}
        self.zoom_links = self._load_zoom_links()
        self.audio_q = queue.Queue(maxsize=8)
        self.audio_buffer = np.empty((0,), dtype=np.float32)
        self.buffer_lock = threading.Lock()
        self.brain = LocalBrain(self._set_status)
        self.source_lang = tk.StringVar(value="Auto")
        self.target_lang = tk.StringVar(value="Türkçe")
        self.status = tk.StringVar(value="Hazır — tamamen yerel çalışma modu.")
        self.speaker = tk.StringVar()
        self.person_name = tk.StringVar()
        self.threshold = tk.DoubleVar(value=0.70)
        self._build_ui()
        self._refresh_speakers()
        self._refresh_profiles()
        self.root.protocol("WM_DELETE_WINDOW", self.stop)
        self.root.after(450, self._ask_zoom_consent)

    def _set_status(self, text):
        self.root.after(0, lambda: self.status.set(text))

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="VITA Live Translate", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Zoom / toplantı sesini yakalar → yerel konuşma tanıma → konuşmacı adı → yerel çeviri → altyazı. OpenRouter/API yok.").pack(anchor="w", pady=(2, 12))
        settings = ttk.LabelFrame(outer, text="Ayarlar", padding=10)
        settings.pack(fill="x")
        ttk.Label(settings, text="Kaynak dil").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Combobox(settings, textvariable=self.source_lang, values=["Auto", "Türkçe", "English"], state="readonly", width=18).grid(row=0, column=1, sticky="w")
        ttk.Label(settings, text="Hedef dil").grid(row=0, column=2, sticky="e", padx=8)
        ttk.Combobox(settings, textvariable=self.target_lang, values=["Türkçe", "English"], state="readonly", width=18).grid(row=0, column=3, sticky="w")
        ttk.Label(settings, text="Ses kaynağı").grid(row=1, column=0, sticky="w", pady=5)
        self.speaker_box = ttk.Combobox(settings, textvariable=self.speaker, state="readonly", width=60)
        self.speaker_box.grid(row=1, column=1, columnspan=2, sticky="ew")
        ttk.Button(settings, text="Yenile", command=self._refresh_speakers).grid(row=1, column=3, padx=8)
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text=f"Whisper: {MODEL_NAME}").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Label(settings, text="Live chunk: 0,8 sn · STT pencere: 2,4 sn · Speaker pencere: 1,6 sn").grid(row=2, column=1, columnspan=3, sticky="w")
        people = ttk.LabelFrame(outer, text="Katılımcı / Konuşmacı Hafızası", padding=10)
        people.pack(fill="x", pady=(10, 0))
        ttk.Label(people, text="İsim").grid(row=0, column=0, sticky="w")
        ttk.Entry(people, textvariable=self.person_name, width=28).grid(row=0, column=1, sticky="w", padx=6)
        self.enroll_btn = ttk.Button(people, text="🎙 Sesi Tanıt (3 sn)", command=self.enroll)
        self.enroll_btn.grid(row=0, column=2, padx=6)
        ttk.Button(people, text="Profilleri Yenile", command=self._refresh_profiles).grid(row=0, column=3, padx=6)
        ttk.Label(people, text="Kayıtlı kişiler:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.profile_label = ttk.Label(people, text="Henüz kayıt yok")
        self.profile_label.grid(row=1, column=1, columnspan=3, sticky="w", pady=(8, 0))
        ttk.Label(people, text="Eşik").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Scale(people, from_=0.55, to=0.90, variable=self.threshold, orient="horizontal", length=220).grid(row=2, column=1, sticky="w", pady=(8, 0))
        ttk.Label(people, text="0,70 = dengeli eşik").grid(row=2, column=2, columnspan=2, sticky="w", pady=(8, 0))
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
        ttk.Label(outer, text=("Gizlilik: Ham ses kalıcı olarak kaydedilmez. Konuşmacı profillerinde yalnızca yerel embedding + verilen isim tutulur. Zoom dosyaları yalnızca kullanıcı onayıyla izlenir; internet yalnızca eksik modelleri ilk kez indirmek için kullanılır."), wraplength=980).pack(anchor="w", pady=(10, 0))

    def _ask_zoom_consent(self):
        use_zoom = messagebox.askyesno(
            "VITA Live Translate",
            "Zoom / toplantı için canlı tercümeyi etkinleştirmek ister misiniz?\n\n"
            "Onay verirseniz erişilebilen yerel Zoom transkript dosyaları izlenir. "
            "Konuşmacı isimleri kişi bazlı yerel hafızaya bağlanır ve çeviri yerel yapılır.\n\n"
            "Ham ses buluta gönderilmez.",
            parent=self.root,
        )
        if use_zoom:
            self.zoom_running = True
            self._set_status("Zoom yerel transcript bağlantısı aktif — dosyalar bekleniyor…")
            threading.Thread(target=self._zoom_file_loop, daemon=True).start()
        else:
            self._set_status("Zoom otomatik tercümesi kapalı.")

    def _load_zoom_links(self):
        try:
            if ZOOM_LINKS_FILE.exists():
                data = json.loads(ZOOM_LINKS_FILE.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _save_zoom_links(self):
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = ZOOM_LINKS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.zoom_links, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(ZOOM_LINKS_FILE)
        except OSError:
            pass

    @staticmethod
    def _person_id(name):
        value = " ".join(name.strip().lower().split())
        return "local-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _speaker_line(line):
        match = re.match(r"^\s*([^:]{1,80})\s*:\s*(.+)$", line)
        if match:
            return match.group(1).strip(), match.group(2).strip()
        return "Transcript", line.strip()

    def _zoom_text_files(self):
        found = []
        for root in ZOOM_ROOTS:
            if not root.exists():
                continue
            try:
                for p in root.rglob("*"):
                    if p.is_file() and p.suffix.lower() in {".vtt", ".txt", ".srt"}:
                        found.append(p)
            except (OSError, PermissionError):
                continue
        found.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return found[:80]

    def _record_zoom_link(self, file_path, name):
        pid = self._person_id(name)
        item = self.zoom_links.setdefault(pid, {
            "person_id": pid,
            "display_name": name,
            "zoom_user_id": None,
            "files": [],
            "messages": 0,
        })
        item["display_name"] = name
        item["messages"] += 1
        if file_path not in item["files"]:
            item["files"].append(file_path)
        self._save_zoom_links()
        return pid

    def _zoom_file_loop(self):
        while self.zoom_running:
            for path in self._zoom_text_files():
                key = str(path)
                try:
                    size = path.stat().st_size
                    offset = self.zoom_offsets.get(key, 0)
                    if size < offset:
                        offset = 0
                    if size == offset:
                        continue
                    with path.open("r", encoding="utf-8", errors="ignore") as f:
                        f.seek(offset)
                        data = f.read()
                        self.zoom_offsets[key] = f.tell()
                except (OSError, UnicodeError):
                    continue
                for raw in data.splitlines():
                    line = raw.strip()
                    if not line or line.startswith("WEBVTT") or "-->" in line or re.fullmatch(r"\d+", line):
                        continue
                    name, text = self._speaker_line(line)
                    if not text:
                        continue
                    pid = self._record_zoom_link(key, name)
                    try:
                        translated = self.brain.translate_text(text, self.source_lang.get(), self.target_lang.get())
                    except Exception as exc:
                        self._set_status(f"Yerel Zoom çeviri hatası: {exc}")
                        continue
                    self.root.after(0, lambda n=name, p=pid, t=text: self._append(self.source_text, f"[{n} · {p}] {t}"))
                    self.root.after(0, lambda n=name, t=translated: self._append(self.target_text, f"[{n}] {t}"))
                    self._set_status(f"● CANLI — {name}")
            time.sleep(1.5)

    def _refresh_speakers(self):
        try:
            names = [s.name for s in sc.all_speakers()]
            self.speaker_box["values"] = names
            if names and self.speaker.get() not in names:
                self.speaker.set(names[0])
            self.status.set(f"{len(names)} ses kaynağı bulundu.")
        except Exception as exc:
            self.status.set(f"Ses aygıtları okunamadı: {exc}")

    def _refresh_profiles(self):
        names = self.brain.speakers.known_names()
        self.profile_label.configure(text=", ".join(names) if names else "Henüz kayıt yok — ilk konuşmacıyı tanıtın.")

    def _append(self, widget, text):
        widget.configure(state="normal")
        widget.insert("end", text + "\n\n")
        widget.see("end")
        widget.configure(state="disabled")

    def _capture_one(self, seconds):
        speaker = next((s for s in sc.all_speakers() if s.name == self.speaker.get()), None)
        if speaker is None:
            raise RuntimeError("Seçili ses kaynağı bulunamadı.")
        frames = int(SAMPLE_RATE * seconds)
        with speaker.recorder(samplerate=SAMPLE_RATE, channels=CHANNELS, blocksize=0) as recorder:
            audio = recorder.record(numframes=frames)
        mono = np.asarray(audio, dtype=np.float32)
        if mono.ndim > 1:
            mono = mono.mean(axis=1)
        return mono

    def enroll(self):
        if self.running:
            messagebox.showwarning("Önce durdurun", "Konuşmacı tanıtımı yapılırken canlı çeviri çalışmamalı.")
            return
        name = self.person_name.get().strip()
        if not name:
            messagebox.showwarning("İsim gerekli", "Önce katılımcının adını yazın.")
            return
        if not self.speaker.get():
            messagebox.showwarning("Ses kaynağı yok", "Zoom sesinin çıktığı hoparlörü seçin.")
            return
        self.enrolling = True
        self.enroll_btn.configure(state="disabled")
        self.status.set(f"{name} için 3 saniyelik ses örneği dinleniyor…")

        def worker():
            try:
                time.sleep(0.4)
                audio = self._capture_one(3.0)
                rms = float(np.sqrt(np.mean(np.square(audio)))) if audio.size else 0.0
                if rms < MIN_RMS:
                    raise RuntimeError("Ses çok düşük. Katılımcının konuştuğundan emin olun.")
                self.brain.enroll_speaker(name, audio)
                self.root.after(0, self._refresh_profiles)
                self._set_status(f"{name} kaydedildi. Artık sesi tanınabilir.")
            except Exception as exc:
                self._set_status(f"Konuşmacı tanıtma hatası: {exc}")
            finally:
                self.root.after(0, lambda: self.enroll_btn.configure(state="normal"))
                self.enrolling = False

        threading.Thread(target=worker, daemon=True).start()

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
        self.zoom_running = False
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
                    if float(np.sqrt(np.mean(np.square(mono)))) < MIN_RMS:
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
        speaker_frames = int(SAMPLE_RATE * SPEAKER_WINDOW_SECONDS)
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
                speaker_audio = window[-speaker_frames:].copy()
                self.audio_buffer = self.audio_buffer[-int(SAMPLE_RATE * 1.2):].copy()
            try:
                self._set_status("● CANLI — konuşma çözülüyor ve konuşmacı belirleniyor…")
                source, translated, _ = self.brain.process(window, self.source_lang.get(), self.target_lang.get())
                if source and translated:
                    name, score = self.brain.identify_speaker(speaker_audio)
                    who = name if name else "Bilinmeyen konuşmacı"
                    confidence = f" · {score:.2f}" if name else ""
                    source_line = f"[{who}{confidence}] {source}"
                    target_line = f"[{who}] {translated}"
                    self.root.after(0, lambda s=source_line: self._append(self.source_text, s))
                    self.root.after(0, lambda t=target_line: self._append(self.target_text, t))
                    self._set_status("● CANLI — yerel çeviri + konuşmacı hafızası aktif")
            except Exception as exc:
                self._set_status(f"Yerel motor hatası: {exc}")
                time.sleep(0.5)


def main():
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.12)
    except Exception:
        pass
    TranslatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
