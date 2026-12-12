import cv2
import csv
import os
import glob

IMG_DIR = "/home/didanboy51/yolo26bos/hasil_foto"
OUT_CSV = "labels.csv"

# ambil semua gambar di folder
files = sorted(
    glob.glob(os.path.join(IMG_DIR, "*.jpg"))
    + glob.glob(os.path.join(IMG_DIR, "*.jpeg"))
    + glob.glob(os.path.join(IMG_DIR, "*.png"))
)
if not files:
    raise SystemExit(f"Tidak ada gambar di {IMG_DIR}")

names = [os.path.basename(f) for f in files]
annotations = {n: [] for n in names}   # {nama_file: [(x, y, meters), ...]}

# lanjutkan dari CSV lama jika ada
if os.path.exists(OUT_CSV):
    with open(OUT_CSV, newline="") as f:
        for row in csv.DictReader(f):
            if row["image"] in annotations:
                annotations[row["image"]].append(
                    (int(row["x"]), int(row["y"]), float(row["meters"]))
                )


def save_csv():
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["image", "x", "y", "meters"])
        for n in names:
            for x, y, m in annotations[n]:
                w.writerow([n, x, y, m])
    print(f"[tersimpan] {OUT_CSV}")


pending = None  # titik yang baru diklik, menunggu input jarak


def on_click(event, x, y, flags, param):
    global pending
    if event == cv2.EVENT_LBUTTONDOWN:
        pending = (x, y)


def draw(img, name, idx):
    vis = img.copy()
    for x, y, m in annotations[name]:
        cv2.circle(vis, (x, y), 5, (0, 0, 255), -1)
        cv2.putText(vis, f"{m} m", (x + 8, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    if pending:
        cv2.circle(vis, pending, 6, (0, 255, 0), 2)
    info = f"[{idx + 1}/{len(names)}] {name} | klik=titik  n=next  b=back  u=undo  ESC=simpan&keluar"
    cv2.putText(vis, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return vis


WIN = "klik titik"
cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
cv2.setMouseCallback(WIN, on_click)

idx = 0
while 0 <= idx < len(files):
    name = names[idx]
    img = cv2.imread(files[idx])
    print(f"\n=== {name} ({idx + 1}/{len(files)}) ===")
    pending = None
    go_next = False

    while True:
        cv2.imshow(WIN, draw(img, name, idx))
        key = cv2.waitKey(20) & 0xFF

        # ada titik baru -> minta jarak lewat terminal
        if pending is not None:
            x, y = pending
            cv2.imshow(WIN, draw(img, name, idx))
            cv2.waitKey(1)
            s = input(f"Titik x={x}, y={y} -> jarak (meter, kosong=batal): ").strip()
            if s:
                try:
                    m = float(s.replace(",", "."))
                    annotations[name].append((x, y, m))
                    save_csv()
                except ValueError:
                    print("Input bukan angka, titik dibatalkan.")
            pending = None

        if key == ord("n") or key == 13 or key == 32:   # n / Enter / Space
            idx += 1
            break
        elif key == ord("b"):
            idx = max(0, idx - 1)
            break
        elif key == ord("u") and annotations[name]:
            annotations[name].pop()
            save_csv()
        elif key == 27:                                  # ESC
            save_csv()
            cv2.destroyAllWindows()
            raise SystemExit

save_csv()
cv2.destroyAllWindows()
print("Selesai semua gambar.")