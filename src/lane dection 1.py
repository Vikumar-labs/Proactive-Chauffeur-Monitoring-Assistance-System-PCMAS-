import numpy as np
import cv2

# Function to apply lane detection processing
def process(image):
    image_g = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

    # Edge detection using Canny
    threshold_low = 50
    threshold_high = 200
    image_canny = cv2.Canny(image_g, threshold_low, threshold_high)

    # Define ROI (Region of Interest)
    vertices = np.array([[(205, 1005), (400, 570), (800, 570), (1016, 707)]], dtype=np.int32)
    cropped_image = region_of_interest(image_canny, np.array([vertices], np.int32))

    # Hough Line Detection
    rho = 2
    theta = np.pi / 180
    threshold = 10
    min_line_len = 20
    max_line_gap = 20
    lines = cv2.HoughLinesP(cropped_image, rho, theta, threshold, np.array([]), 
                            minLineLength=min_line_len, maxLineGap=max_line_gap)
    
    line_image = draw_the_lines(image, lines)
    return line_image

# Function to define region of interest
def region_of_interest(img, vertices):
    mask = np.zeros_like(img)   
    cv2.fillPoly(mask, vertices, 255)
    masked_image = cv2.bitwise_and(img, mask)
    return masked_image

# Function to draw lines on the image
def draw_the_lines(img, lines):
    if lines is not None:
        img = np.copy(img)
        line_image = np.zeros((img.shape[0], img.shape[1], 3), dtype=np.uint8)

        for line in lines:
            for x1, y1, x2, y2 in line:
                cv2.line(line_image, (x1, y1), (x2, y2), (255, 0, 0), 5)

        img = cv2.addWeighted(img, 1, line_image, 1, 0)
    return img

# Open video file
video_path = "./video.m4v"
cap = cv2.VideoCapture(video_path)

# Check if the video file is opened
if not cap.isOpened():
    print(f"Error: Unable to open video file '{video_path}'")
    exit()

frame_width = int(cap.get(3))
frame_height = int(cap.get(4))
size = (frame_width, frame_height)

# Output video writer
result = cv2.VideoWriter('./lines.avi', 
                         cv2.VideoWriter_fourcc(*'MPEG'),
                         20, size)

print("Processing video... Press 'q' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("No more frames or error reading frame.")
        break

    print("Processing a new frame...")
    processed_frame = process(frame)

    # Write the processed frame to output
    result.write(processed_frame)

    # Display the frame
    cv2.imshow("Lane Detection", processed_frame)

    # Quit when 'q' is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
result.release()
cv2.destroyAllWindows()
print("Processing complete. Output saved as 'lines.avi'.")
