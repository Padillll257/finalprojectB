import cv2
import os
 
"""
Collect images for camera calibration using a chessboard pattern
This script captures images from the webcam and saves them for calibration.
"""
SAVE_DIR = "/home/dzaki/workros/final/dataset/img"
NUM_IMAGES = 40
CHESSBOARD_SIZE = (8, 5)   # inner corners (columns, rows)

os.makedirs(SAVE_DIR, exist_ok=True)

cap = cv2.VideoCapture(2)

# Set resolution to 1280x720
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Optional: set MJPG for better resolution support (recommended for USB cam)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))

# Check actual resolution
actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"Camera resolution: {actual_width} x {actual_height}")

count = 0

while True:
    ret, frame = cap.read()
    if not ret:
        print("Failed to grab frame")
        break

    display = frame.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    found, corners = cv2.findChessboardCorners(gray, CHESSBOARD_SIZE, None)

    if found:
        cv2.drawChessboardCorners(display, CHESSBOARD_SIZE, corners, found)
        cv2.putText(display, "Press SPACE to save", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.imshow("Webcam", display)
    key = cv2.waitKey(1)

    if key == 32 and found:
        filename = os.path.join(SAVE_DIR, f"img_{count:02d}.jpg")
        cv2.imwrite(filename, frame)
        print(f"Saved {filename}")
        count += 1

        if count >= NUM_IMAGES:
            break

    elif key == 27:
        break

cap.release()
cv2.destroyAllWindows()