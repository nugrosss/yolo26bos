
import cv2
import numpy as np
from ultralytics import YOLO

# Load dua model secara terpisah
detect_model = YOLO("/home/firos/yolo26bos/Model3000Data.pt")
depth_model = YOLO("/home/firos/yolo26bos/yolo26n-depth_openvino_model")

image_path = "bus.jpg"

# Baca gambar
image = cv2.imread(image_path)

if image is None:
    raise FileNotFoundError(image_path)

# 1. Deteksi bola
detect_results = detect_model(image)

# 2. Estimasi depth
depth_results = depth_model(image)

# Ambil depth map
depth_result = depth_results[0]

if depth_result.depth is None:
    raise RuntimeError("Model tidak menghasilkan depth map!")

depth_map = depth_result.depth.data.cpu().numpy()

print("Depth map shape:", depth_map.shape)
print("Min depth:", np.min(depth_map))
print("Max depth:", np.max(depth_map))

# 3. Ambil hasil deteksi bola
for result in detect_results:

    if result.boxes is None:
        continue

    for box in result.boxes:

        # Koordinat bounding box
        x1, y1, x2, y2 = map(
            int, box.xyxy[0].cpu().numpy()
        )

        # Sesuaikan koordinat dengan ukuran depth map
        h, w = depth_map.shape

        x1 = max(0, min(x1, w - 1))
        x2 = max(0, min(x2, w))
        y1 = max(0, min(y1, h - 1))
        y2 = max(0, min(y2, h))

        # Ambil depth di area bola
        roi = depth_map[y1:y2, x1:x2]

        valid_depth = roi[
            np.isfinite(roi) & (roi > 0)
        ]

        if valid_depth.size > 0:
            distance = np.median(valid_depth)
            print(f"Jarak estimasi bola: {distance:.2f} meter")
        else:
            print("Depth bola tidak valid")

# 4. Simpan visualisasi depth
from ultralytics.utils.plotting import colorize_depth

depth_visual = colorize_depth(
    depth_map,
    cmap="inferno",
    mode="metric",
    vmin=0,
    vmax=10
)

cv2.imwrite("depth_result.jpg", depth_visual)

# Simpan hasil deteksi
detect_results[0].save("detection_result.jpg")

print("Selesai!")
