
import cv2
import numpy as np
import time
from ultralytics import YOLO

# ==========================================
# 1. LOAD MODEL
# ==========================================

print("[INFO] Loading YOLO Detection...")

detect_model = YOLO(
    "/home/firos/yolo26bos/Model3000Data.pt"
)

print("[INFO] Loading YOLO Depth OpenVINO...")

depth_model = YOLO(
    "/home/firos/yolo26bos/yolo26n-depth_openvino_model"
)

print("[INFO] Semua model berhasil dimuat!")

# ==========================================
# 2. VIDEO INPUT
# ==========================================

# video_path = "terang4.mp4"

cap = cv2.VideoCapture(2)

if not cap.isOpened():
    raise RuntimeError("Video tidak dapat dibuka!")

fps_video = cap.get(cv2.CAP_PROP_FPS)

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print(f"[INFO] Resolusi asli: {width}x{height}")
print(f"[INFO] FPS video: {fps_video}")

# ==========================================
# 3. DISPLAY RESOLUTION
# ==========================================

display_width = 640
display_height = 360

# ==========================================
# 4. VIDEO OUTPUT
# ==========================================

fourcc = cv2.VideoWriter_fourcc(*"mp4v")

out = cv2.VideoWriter(
    "hasil_depth_detection.mp4",
    fourcc,
    fps_video if fps_video > 0 else 30,
    (display_width * 2, display_height)
)

if not out.isOpened():
    raise RuntimeError("Video output gagal dibuat!")

# ==========================================
# 5. MAIN LOOP
# ==========================================

frame_count = 0

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        start_time = time.time()

        # ==================================
        # A. YOLO DETECTION
        # ==================================

        detect_results = detect_model(
            frame,
            verbose=False
        )

        # ==================================
        # B. YOLO DEPTH ESTIMATION
        # ==================================

        depth_results = depth_model(
            frame,
            verbose=False
        )

        depth_result = depth_results[0]

        if depth_result.depth is None:
            print("[WARNING] Depth map tidak tersedia!")
            continue

        depth_map = (
            depth_result.depth
            .data.cpu().numpy()
        )

        depth_map = np.squeeze(depth_map)

        if depth_map.ndim != 2:
            print(
                "[WARNING] Format depth tidak valid:",
                depth_map.shape
            )
            continue

        # ==================================
        # C. RESIZE DEPTH KE FRAME ASLI
        # ==================================

        depth_map = cv2.resize(
            depth_map,
            (width, height),
            interpolation=cv2.INTER_LINEAR
        )

        # ==================================
        # D. DETEKSI BOLA DAN DEPTH
        # ==================================

        for result in detect_results:

            if result.boxes is None:
                continue

            for box in result.boxes:

                # Bounding box
                x1, y1, x2, y2 = map(
                    int,
                    box.xyxy[0].cpu().numpy()
                )

                # Batasi koordinat
                x1 = max(0, min(x1, width - 1))
                x2 = max(0, min(x2, width))

                y1 = max(0, min(y1, height - 1))
                y2 = max(0, min(y2, height))

                if x2 <= x1 or y2 <= y1:
                    continue

                # Ambil ROI depth bola
                roi = depth_map[y1:y2, x1:x2]

                valid_depth = roi[
                    np.isfinite(roi) & (roi > 0)
                ]

                if valid_depth.size > 0:

                    distance = np.median(valid_depth)

                    label = f"Ball Depth: {distance:.3f}"

                    print(
                        f"Frame {frame_count} | "
                        f"Depth: {distance:.3f}"
                    )

                else:

                    label = "Depth: Invalid"

                # Bounding box
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                # Label
                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 25)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

        # ==================================
        # E. DEPTH VISUALIZATION
        # ==================================

        depth_norm = cv2.normalize(
            depth_map,
            None,
            0,
            255,
            cv2.NORM_MINMAX
        ).astype(np.uint8)

        depth_visual = cv2.applyColorMap(
            depth_norm,
            cv2.COLORMAP_INFERNO
        )

        # ==================================
        # F. HITUNG FPS
        # ==================================

        elapsed = time.time() - start_time

        fps = 1.0 / elapsed if elapsed > 0 else 0

        cv2.putText(
            frame,
            f"FPS: {fps:.2f}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        # ==================================
        # G. RESIZE KEDUA TAMPILAN
        # ==================================

        frame_small = cv2.resize(
            frame,
            (display_width, display_height)
        )

        depth_small = cv2.resize(
            depth_visual,
            (display_width, display_height)
        )

        # ==================================
        # H. GABUNGKAN VIDEO
        # ==================================

        combined = np.hstack((
            frame_small,
            depth_small
        ))

        # ==================================
        # I. TAMPILKAN VIDEO
        # ==================================

        cv2.imshow(
            "YOLO Detection + Depth Estimation",
            combined
        )

        # Simpan video
        out.write(combined)

        frame_count += 1

        # Tekan Q untuk keluar
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    # ==================================
    # 6. RELEASE RESOURCE
    # ==================================

    cap.release()
    out.release()

    cv2.destroyAllWindows()

    print("\n================================")
    print("[INFO] Video selesai diproses!")
    print("[INFO] Output: hasil_depth_detection.mp4")
    print(f"[INFO] Total frame: {frame_count}")
    print("[INFO] Resolusi output: 1280x360")
    print("================================")
