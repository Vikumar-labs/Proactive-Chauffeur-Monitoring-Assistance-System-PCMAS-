import cv2
import numpy as np
import torch

from ultralytics import YOLO

model = YOLO("yolov5/yolov5su.pt")

def process_lane_detection(image):
    image_g = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    image_canny = cv2.Canny(image_g, 50, 200)
    vertices = np.array([[(205, 1005), (400, 570), (800, 570), (1016, 707)]], dtype=np.int32)
    cropped_image = region_of_interest(image_canny, np.array([vertices], np.int32))
    lines = cv2.HoughLinesP(cropped_image, 2, np.pi/180, 10, np.array([]), minLineLength=20, maxLineGap=20)
    return draw_lines(image, lines)

def region_of_interest(img, vertices):
    mask = np.zeros_like(img)
    cv2.fillPoly(mask, vertices, 255)
    return cv2.bitwise_and(img, mask)

def draw_lines(img, lines):
    if lines is not None:
        img = np.copy(img)
        line_image = np.zeros((img.shape[0], img.shape[1], 3), dtype=np.uint8)
        for line in lines:
            for x1, y1, x2, y2 in line:
                cv2.line(line_image, (x1, y1), (x2, y2), (255, 0, 0), 5)
        img = cv2.addWeighted(img, 1, line_image, 1, 0)
    return img

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Unable to open the camera")
    exit()

frame_width = int(cap.get(3))
frame_height = int(cap.get(4))
size = (frame_width, frame_height)

video_writer = cv2.VideoWriter('./output.avi', cv2.VideoWriter_fourcc(*'XVID'), 20, size)

print("Processing live video... Press 'q' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("Error reading frame.")
        break

    lane_frame = process_lane_detection(frame)
    results = model(frame)

    for result in results:
        for box in result.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            label = f"{model.names[cls]} {conf:.2f}"
            cv2.rectangle(lane_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(lane_frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    video_writer.write(lane_frame)
    cv2.imshow("Lane & YOLO Detection", lane_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
video_writer.release()
cv2.destroyAllWindows()
print("Processing complete. Output saved as 'output.avi'.")
