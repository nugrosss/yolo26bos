
import cv2
import os

# =================================
# KONFIGURASI
# =================================

video_path = "/home/didanboy51/Downloads/terang4.mp4"

# Folder untuk menyimpan hasil foto
output_folder = "hasil_foto"

# Ambil 1 foto setiap berapa frame
interval = 30

# =================================
# MEMBUAT FOLDER
# =================================

os.makedirs(output_folder, exist_ok=True)

# Membuka video
cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("Video tidak ditemukan!")
    exit()

# Mengambil informasi video
fps = cap.get(cv2.CAP_PROP_FPS)
total_frame = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

print(f"FPS Video       : {fps}")
print(f"Total Frame     : {total_frame}")

# =================================
# PROSES EKSTRAK FRAME
# =================================

frame_count = 0
foto_count = 0

while True:
    ret, frame = cap.read()

    if not ret:
        break

    # Mengambil frame berdasarkan interval
    if frame_count % interval == 0:

        filename = os.path.join(
            output_folder,
            f"foto_{foto_count:05d}.jpg"
        )

        cv2.imwrite(filename, frame)

        foto_count += 1

    frame_count += 1

# =================================
# SELESAI
# =================================

cap.release()

print("================================")
print("EKSTRAKSI SELESAI")
print(f"Total frame diproses : {frame_count}")
print(f"Total foto disimpan  : {foto_count}")
print(f"Folder hasil         : {output_folder}")