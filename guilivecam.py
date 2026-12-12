import csv
import glob
import os
import re
import tkinter as tk
from tkinter import messagebox

import cv2

CAM_INDEX = 2                # ganti 1, 2, ... jika memakai kamera eksternal
CAM_WIDTH, CAM_HEIGHT = 1280, 720
OUT_DIR = "dataset_kamera"    # folder hasil (dibuat otomatis)
IMG_SUBDIR = os.path.join(OUT_DIR, "images")
OUT_CSV = os.path.join(OUT_DIR, "labels.csv")
MAX_W, MAX_H = 1000, 640      # ukuran maksimum tampilan di layar


class CameraLabelApp:
    def __init__(self, root):
        self.root = root
        root.title("Label Jarak - Kamera Langsung")
        os.makedirs(IMG_SUBDIR, exist_ok=True)

        self.cap = cv2.VideoCapture(CAM_INDEX)
        if not self.cap.isOpened():
            messagebox.showerror("Error", f"Kamera {CAM_INDEX} tidak bisa dibuka.")
            root.destroy()
            raise SystemExit
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)

        self.mode = "live"        # "live" atau "freeze"
        self.last_frame = None
        self.frozen = None
        self.points = []          # [(x, y, meter)] untuk foto yang sedang dibuka
        self.pending = None
        self.scale = 1.0
        self.photo = None
        self.saved_count = len(self.existing_images())

        self.build_ui()
        self.set_mode("live")
        self.update_live()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------- file ----------
    def existing_images(self):
        return glob.glob(os.path.join(IMG_SUBDIR, "img_*.jpg"))

    def next_name(self):
        nums = [0]
        for f in self.existing_images():
            m = re.search(r"img_(\d+)\.jpg$", f)
            if m:
                nums.append(int(m.group(1)))
        return f"img_{max(nums) + 1:04d}.jpg"

    # ---------- UI ----------
    def build_ui(self):
        self.canvas = tk.Canvas(self.root, bg="#222", highlightthickness=0,
                                width=MAX_W, height=MAX_H)
        self.canvas.grid(row=0, column=0, padx=8, pady=8)
        self.canvas.bind("<Button-1>", self.on_click)

        p = tk.Frame(self.root)
        p.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)

        self.lbl_mode = tk.Label(p, text="", font=("Arial", 12, "bold"))
        self.lbl_mode.pack(anchor="w")
        self.lbl_count = tk.Label(p, text="", fg="#555")
        self.lbl_count.pack(anchor="w")
        self.lbl_status = tk.Label(p, text="", fg="#555", wraplength=240,
                                   justify="left")
        self.lbl_status.pack(anchor="w", pady=(4, 10))

        self.btn_capture = tk.Button(p, text="Ambil Foto (Spasi)", width=26,
                                     height=2, command=self.capture)
        self.btn_capture.pack(anchor="w", pady=(0, 10))

        tk.Label(p, text="Jarak (meter):").pack(anchor="w")
        self.entry = tk.Entry(p, font=("Arial", 14), width=12)
        self.entry.pack(anchor="w", pady=(0, 6))
        self.entry.bind("<Return>", lambda e: self.add_point())

        self.btn_add = tk.Button(p, text="Tambah titik (Enter)", width=26,
                                 command=self.add_point)
        self.btn_add.pack(anchor="w", pady=2)

        tk.Label(p, text="Titik di foto ini:").pack(anchor="w", pady=(10, 0))
        self.listbox = tk.Listbox(p, width=30, height=8, exportselection=False)
        self.listbox.pack(anchor="w")
        self.btn_del = tk.Button(p, text="Hapus terpilih / terakhir (Del)",
                                 width=26, command=self.delete_point)
        self.btn_del.pack(anchor="w", pady=(4, 10))

        self.btn_save = tk.Button(p, text="Simpan & Lanjut (Ctrl+S)", width=26,
                                  height=2, command=self.save_current)
        self.btn_save.pack(anchor="w", pady=2)
        self.btn_cancel = tk.Button(p, text="Buang foto / Ulangi (Esc)", width=26,
                                    command=self.discard)
        self.btn_cancel.pack(anchor="w", pady=2)

        tk.Label(p, text=f"Hasil disimpan di:\n{os.path.abspath(OUT_DIR)}",
                 fg="#777", justify="left", wraplength=240).pack(anchor="w",
                                                                 pady=(12, 0))

        self.root.bind("<space>", self.on_space)
        self.root.bind("<Control-s>", lambda e: self.save_current())
        self.root.bind("<Control-z>", lambda e: self.delete_point(last=True))
        self.root.bind("<Delete>", lambda e: self.delete_point())
        self.root.bind("<Escape>", lambda e: self.on_escape())

    def set_mode(self, mode):
        self.mode = mode
        live = mode == "live"
        self.lbl_mode.config(text="LIVE - arahkan kamera" if live
                             else "FOTO - klik titik & isi jarak",
                             fg="#0a0" if live else "#c60")
        self.btn_capture.config(state="normal" if live else "disabled")
        st = "disabled" if live else "normal"
        for b in (self.btn_add, self.btn_del, self.btn_save, self.btn_cancel):
            b.config(state=st)
        self.entry.config(state=st)
        self.canvas.config(cursor="arrow" if live else "crosshair")
        self.lbl_count.config(text=f"Foto tersimpan: {self.saved_count}")
        if live:
            self.lbl_status.config(text="Tekan Ambil Foto saat objek sudah pas.",
                                   fg="#555")
            self.root.focus_set()

    # ---------- tampilan ----------
    def to_photo(self, frame):
        h, w = frame.shape[:2]
        self.scale = min(MAX_W / w, MAX_H / h, 1.0)
        if self.scale < 1.0:
            frame = cv2.resize(frame, (int(w * self.scale), int(h * self.scale)),
                               interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hh, ww = rgb.shape[:2]
        header = f"P6 {ww} {hh} 255\n".encode()
        return tk.PhotoImage(data=header + rgb.tobytes(), format="PPM")

    def update_live(self):
        if self.mode == "live":
            ok, frame = self.cap.read()
            if ok:
                self.last_frame = frame
                self.photo = self.to_photo(frame)
                self.canvas.config(width=self.photo.width(),
                                   height=self.photo.height())
                self.canvas.delete("all")
                self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.root.after(30, self.update_live)

    def redraw(self):
        c = self.canvas
        c.delete("all")
        c.create_image(0, 0, image=self.photo, anchor="nw")
        for x, y, m in self.points:
            cx, cy = x * self.scale, y * self.scale
            c.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="red", outline="white")
            c.create_text(cx + 9, cy - 9, text=f"{m} m", fill="yellow",
                          anchor="w", font=("Arial", 11, "bold"))
        if self.pending:
            cx, cy = self.pending[0] * self.scale, self.pending[1] * self.scale
            c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline="lime", width=2)
        self.listbox.delete(0, "end")
        for x, y, m in self.points:
            self.listbox.insert("end", f"x={x}, y={y}  ->  {m} m")

    # ---------- aksi ----------
    def on_space(self, event):
        if self.mode == "live":
            self.capture()

    def on_escape(self):
        if self.mode != "freeze":
            return
        if self.pending:
            self.pending = None
            self.entry.delete(0, "end")
            self.lbl_status.config(text="Titik dibatalkan.", fg="#555")
            self.redraw()
        else:
            self.discard()

    def capture(self):
        if self.last_frame is None:
            return
        self.frozen = self.last_frame.copy()
        self.photo = self.to_photo(self.frozen)
        self.points = []
        self.pending = None
        self.entry.delete(0, "end") if self.entry["state"] == "normal" else None
        self.set_mode("freeze")
        self.redraw()
        self.lbl_status.config(text="Klik titik pada foto.", fg="#555")

    def on_click(self, event):
        if self.mode != "freeze":
            return
        x = int(event.x / self.scale)
        y = int(event.y / self.scale)
        self.pending = (x, y)
        self.lbl_status.config(text=f"Titik x={x}, y={y}. Ketik jarak lalu Enter.",
                               fg="#0a0")
        self.entry.delete(0, "end")
        self.entry.focus_set()
        self.redraw()

    def add_point(self):
        if not self.pending:
            self.lbl_status.config(text="Klik titik pada foto dulu.", fg="#c00")
            return
        s = self.entry.get().strip().replace(",", ".")
        try:
            m = float(s)
        except ValueError:
            self.lbl_status.config(text="Jarak harus berupa angka.", fg="#c00")
            self.entry.focus_set()
            return
        x, y = self.pending
        self.points.append((x, y, m))
        self.pending = None
        self.entry.delete(0, "end")
        self.lbl_status.config(text=f"Ditambah: x={x}, y={y}, {m} m", fg="#555")
        self.redraw()

    def delete_point(self, last=False):
        if self.mode != "freeze" or not self.points:
            return
        sel = self.listbox.curselection()
        i = len(self.points) - 1 if (last or not sel) else sel[0]
        self.points.pop(i)
        self.redraw()

    def save_current(self):
        if self.mode != "freeze":
            return
        if not self.points:
            self.lbl_status.config(text="Belum ada titik. Klik titik dulu, "
                                        "atau buang foto dengan Esc.", fg="#c00")
            return
        name = self.next_name()
        cv2.imwrite(os.path.join(IMG_SUBDIR, name), self.frozen)
        new_file = not os.path.exists(OUT_CSV)
        with open(OUT_CSV, "a", newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(["image", "x", "y", "meters"])
            for x, y, m in self.points:
                w.writerow([name, x, y, m])
        self.saved_count += 1
        self.set_mode("live")
        self.lbl_status.config(text=f"Tersimpan: {name} ({len(self.points)} titik)",
                               fg="#0a0")

    def discard(self):
        if self.mode != "freeze":
            return
        if self.points and not messagebox.askyesno(
                "Buang foto", "Titik yang sudah dibuat akan hilang. Lanjut?"):
            return
        self.points = []
        self.pending = None
        self.set_mode("live")

    def on_close(self):
        self.cap.release()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    CameraLabelApp(root)
    root.mainloop()