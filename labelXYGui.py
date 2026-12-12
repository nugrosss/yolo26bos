import base64
import csv
import glob
import os
import tkinter as tk
from tkinter import messagebox

import cv2

IMG_DIR = "hasil_foto"
OUT_CSV = "labels.csv"
MAX_W, MAX_H = 1100, 700  # ukuran maksimum tampilan gambar di layar


class LabelApp:
    def __init__(self, root):
        self.root = root
        root.title("Label Jarak Gambar")

        self.files = sorted(
            glob.glob(os.path.join(IMG_DIR, "*.jpg"))
            + glob.glob(os.path.join(IMG_DIR, "*.jpeg"))
            + glob.glob(os.path.join(IMG_DIR, "*.png"))
        )
        if not self.files:
            messagebox.showerror("Error", f"Tidak ada gambar di {IMG_DIR}")
            root.destroy()
            raise SystemExit
        self.names = [os.path.basename(f) for f in self.files]
        self.ann = {n: [] for n in self.names}  # {nama: [(x, y, meter), ...]}
        self.load_csv()

        self.idx = 0
        # mulai dari gambar pertama yang belum punya titik
        for i, n in enumerate(self.names):
            if not self.ann[n]:
                self.idx = i
                break

        self.scale = 1.0
        self.photo = None
        self.pending = None  # (x, y) koordinat asli, menunggu jarak

        self.build_ui()
        self.load_image()

    # ---------- CSV ----------
    def load_csv(self):
        if not os.path.exists(OUT_CSV):
            return
        with open(OUT_CSV, newline="") as f:
            for row in csv.DictReader(f):
                if row["image"] in self.ann:
                    self.ann[row["image"]].append(
                        (int(row["x"]), int(row["y"]), float(row["meters"]))
                    )

    def save_csv(self):
        with open(OUT_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["image", "x", "y", "meters"])
            for n in self.names:
                for x, y, m in self.ann[n]:
                    w.writerow([n, x, y, m])

    # ---------- UI ----------
    def build_ui(self):
        self.canvas = tk.Canvas(self.root, bg="#222", cursor="crosshair",
                                highlightthickness=0)
        self.canvas.grid(row=0, column=0, padx=8, pady=8)
        self.canvas.bind("<Button-1>", self.on_click)

        panel = tk.Frame(self.root)
        panel.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)

        self.lbl_info = tk.Label(panel, text="", font=("Arial", 11, "bold"),
                                 wraplength=240, justify="left")
        self.lbl_info.pack(anchor="w")

        self.lbl_status = tk.Label(panel, text="Klik titik pada gambar",
                                   fg="#555", wraplength=240, justify="left")
        self.lbl_status.pack(anchor="w", pady=(4, 10))

        tk.Label(panel, text="Jarak (meter):").pack(anchor="w")
        self.entry = tk.Entry(panel, font=("Arial", 14), width=12)
        self.entry.pack(anchor="w", pady=(0, 6))
        self.entry.bind("<Return>", lambda e: self.add_point())

        tk.Button(panel, text="Tambah titik (Enter)", command=self.add_point,
                  width=22).pack(anchor="w", pady=2)

        tk.Label(panel, text="Titik di gambar ini:").pack(anchor="w", pady=(12, 0))
        self.listbox = tk.Listbox(panel, width=28, height=10,
                                  exportselection=False)
        self.listbox.pack(anchor="w")

        tk.Button(panel, text="Hapus terpilih / terakhir (Del)",
                  command=self.delete_point, width=28).pack(anchor="w", pady=(4, 12))

        nav = tk.Frame(panel)
        nav.pack(anchor="w")
        tk.Button(nav, text="< Sebelumnya", command=self.prev_image,
                  width=12).pack(side="left", padx=(0, 4))
        tk.Button(nav, text="Berikutnya >", command=self.next_image,
                  width=12).pack(side="left")

        tk.Label(panel, text="Pintasan: Ctrl+Kanan = next, Ctrl+Kiri = back,\n"
                             "Ctrl+Z = undo, Esc = batal titik",
                 fg="#777", justify="left").pack(anchor="w", pady=(12, 0))

        self.root.bind("<Control-Right>", lambda e: self.next_image())
        self.root.bind("<Control-Left>", lambda e: self.prev_image())
        self.root.bind("<Control-z>", lambda e: self.delete_point(last=True))
        self.root.bind("<Delete>", lambda e: self.delete_point())
        self.root.bind("<Escape>", lambda e: self.cancel_pending())

    # ---------- gambar ----------
    def load_image(self):
        path = self.files[self.idx]
        img = cv2.imread(path)
        if img is None:
            messagebox.showerror("Error", f"Gagal membaca {path}")
            return
        h, w = img.shape[:2]
        self.scale = min(MAX_W / w, MAX_H / h, 1.0)
        if self.scale < 1.0:
            img = cv2.resize(img, (int(w * self.scale), int(h * self.scale)),
                             interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".png", img)
        self.photo = tk.PhotoImage(data=base64.b64encode(buf.tobytes()))
        self.canvas.config(width=self.photo.width(), height=self.photo.height())
        self.pending = None
        self.entry.delete(0, "end")
        self.redraw()

    def redraw(self):
        c = self.canvas
        c.delete("all")
        c.create_image(0, 0, image=self.photo, anchor="nw")
        name = self.names[self.idx]

        for x, y, m in self.ann[name]:
            cx, cy = x * self.scale, y * self.scale
            c.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="red", outline="white")
            c.create_text(cx + 9, cy - 9, text=f"{m} m", fill="yellow",
                          anchor="w", font=("Arial", 11, "bold"))

        if self.pending:
            cx, cy = self.pending[0] * self.scale, self.pending[1] * self.scale
            c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline="lime", width=2)

        self.lbl_info.config(text=f"[{self.idx + 1}/{len(self.names)}] {name}")
        self.refresh_list()

    def refresh_list(self):
        self.listbox.delete(0, "end")
        for x, y, m in self.ann[self.names[self.idx]]:
            self.listbox.insert("end", f"x={x}, y={y}  ->  {m} m")

    # ---------- aksi ----------
    def on_click(self, event):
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
            self.lbl_status.config(text="Klik titik pada gambar dulu.", fg="#c00")
            return
        s = self.entry.get().strip().replace(",", ".")
        try:
            m = float(s)
        except ValueError:
            self.lbl_status.config(text="Jarak harus berupa angka.", fg="#c00")
            self.entry.focus_set()
            return
        x, y = self.pending
        self.ann[self.names[self.idx]].append((x, y, m))
        self.save_csv()
        self.pending = None
        self.entry.delete(0, "end")
        self.lbl_status.config(text=f"Tersimpan: x={x}, y={y}, {m} m", fg="#555")
        self.redraw()

    def cancel_pending(self):
        self.pending = None
        self.entry.delete(0, "end")
        self.lbl_status.config(text="Titik dibatalkan.", fg="#555")
        self.redraw()

    def delete_point(self, last=False):
        pts = self.ann[self.names[self.idx]]
        if not pts:
            return
        sel = self.listbox.curselection()
        i = len(pts) - 1 if (last or not sel) else sel[0]
        pts.pop(i)
        self.save_csv()
        self.lbl_status.config(text="Titik dihapus.", fg="#555")
        self.redraw()

    def next_image(self):
        if self.idx < len(self.names) - 1:
            self.idx += 1
            self.load_image()
        else:
            self.save_csv()
            messagebox.showinfo("Selesai", f"Semua gambar selesai.\nCSV: {OUT_CSV}")

    def prev_image(self):
        if self.idx > 0:
            self.idx -= 1
            self.load_image()


if __name__ == "__main__":
    root = tk.Tk()
    LabelApp(root)
    root.mainloop()
    