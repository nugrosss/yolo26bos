import cv2, numpy as np, glob

pattern = (9, 6)       # jumlah sudut dalam (kolom, baris) papan catur Anda
square = 0.025         # ukuran kotak dalam meter

objp = np.zeros((pattern[0]*pattern[1], 3), np.float32)
objp[:, :2] = np.mgrid[0:pattern[0], 0:pattern[1]].T.reshape(-1, 2) * square

objpoints, imgpoints = [], []
for f in glob.glob("chessboard/*.jpg"):
    gray = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2GRAY)
    ok, corners = cv2.findChessboardCorners(gray, pattern)
    if ok:
        objpoints.append(objp)
        imgpoints.append(corners)

_, K, dist, _, _ = cv2.calibrateCamera(objpoints, imgpoints, gray.shape[::-1], None, None)
fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
print(fx, fy, cx, cy)