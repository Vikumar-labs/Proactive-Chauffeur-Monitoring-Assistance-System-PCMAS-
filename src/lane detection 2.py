import numpy as np
import cv2

# Adjusted Canny Edge Detection thresholds
CANNY_LOW = 30   # Increased sensitivity
CANNY_HIGH = 150

def process(image):
    """Process the image to detect lane lines."""
    # Resize image for wider view
    image = cv2.resize(image, (1280, 720))
    
    # Convert to grayscale
    image_g = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

    # Apply Canny edge detection
    image_canny = cv2.Canny(image_g, CANNY_LOW, CANNY_HIGH)

    # Define Region of Interest (ROI) dynamically to capture a wider area
    height, width = image.shape[:2]
    vertices = np.array([[
        (int(0.01 * width), height),  # Start from near the bottom-left corner
        (int(0.35 * width), int(0.5 * height)), 
        (int(0.65 * width), int(0.5 * height)), 
        (int(0.99 * width), height)  # Extend to near the bottom-right corner
    ]], dtype=np.int32)

    # Crop the region of interest
    cropped_image = region_of_interest(image_canny, vertices)

    # Hough Line Detection
    rho = 2
    theta = np.pi / 180
    threshold = 15
    min_line_len = 30
    max_line_gap = 25
    lines = cv2.HoughLinesP(cropped_image, rho, theta, threshold, np.array([]), 
                            minLineLength=min_line_len, maxLineGap=max_line_gap)

    # Draw the detected lane lines
    line_image = draw_the_lines(image, lines)
    return line_image


def region_of_interest(img, vertices):
    """Apply a mask to keep only the region of interest."""
    mask = np.zeros_like(img)   
    cv2.fillPoly(mask, vertices, 255)
    masked_image = cv2.bitwise_and(img, mask)
    return masked_image


def draw_the_lines(img, lines):
    """Draw detected lines on the original image."""
    img = np.copy(img)
    line_image = np.zeros((img.shape[0], img.shape[1], 3), dtype=np.uint8)

    if lines is not None:
        for line in lines:
            for x1, y1, x2, y2 in line:
                cv2.line(line_image, (x1, y1), (x2, y2), (255, 0, 0), 5)

    return cv2.addWeighted(img, 1, line_image, 1, 0)


# Open the camera with increased resolution and wider field of view
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 30)  # Set FPS for smooth capture
cap.set(cv2.CAP_PROP_ZOOM, 0)  # Ensure zoom is set to the widest view if supported

if not cap.isOpened():
    print("Error: Unable to open the camera")
    exit()

print("Processing live video... Press 'q' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("Error reading frame.")
        break

    processed_frame = process(frame)

    # Show the processed frame
    cv2.imshow("Lane Detection", processed_frame)

    # Quit when 'q' is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()
print("Processing complete.")

