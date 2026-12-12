import cv2

img = cv2.imread("frame_hasil_frame_terang50018.jpg")

def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        print(f"x={x}, y={y}")
        cv2.circle(img, (x, y), 5, (0, 0, 255), -1)

cv2.namedWindow("klik titik", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("klik titik", on_click)

while True:
    cv2.imshow("klik titik", img)
    if cv2.waitKey(20) & 0xFF == 27:  # tekan ESC untuk keluar
        break
cv2.destroyAllWindows()