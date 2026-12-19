import cv2
import dlib
import Jetson.GPIO as GPIO
import time
from scipy.spatial import distance as dist
from imutils import face_utils

# ----------------- GPIO Setup -----------------
BUZZER_PIN = 15         # Physical pin 15 (Buzzer)
ALERT_PIN = 13          # Physical pin 13 (Alert LED)

GPIO.setmode(GPIO.BOARD)  
GPIO.setup(BUZZER_PIN, GPIO.OUT)
GPIO.setup(ALERT_PIN, GPIO.OUT)
GPIO.output(BUZZER_PIN, GPIO.LOW)
GPIO.output(ALERT_PIN, GPIO.LOW)

EYE_AR_THRESH = 0.28
CLOSED_EYE_DURATION = 1  # seconds

detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor("/home/vignesh08/Desktop/Projects/PCMAS/shape_predictor_68_face_landmarks.dat")

(lStart, lEnd) = face_utils.FACIAL_LANDMARKS_IDXS["left_eye"]
(rStart, rEnd) = face_utils.FACIAL_LANDMARKS_IDXS["right_eye"]

start_time = None
closure_count = 0

# ----------------- EAR Calculation -----------------
def eye_aspect_ratio(eye):
    A = dist.euclidean(eye[1], eye[5])
    B = dist.euclidean(eye[2], eye[4])
    C = dist.euclidean(eye[0], eye[3])
    return (A + B) / (2.0 * C)


def draw_data_overlay(frame, ear, closure_count):
    driver_status = "Alert" if ear >= EYE_AR_THRESH else "Drowsy"
    cv2.putText(frame, f"EAR: {ear:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(frame, f"Eye Closures: {closure_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(frame, f"Driver Status: {driver_status}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (0, 255, 0) if driver_status == "Alert" else (0, 0, 255), 2)


try:
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to capture frame.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector(gray, 0)

        for face in faces:
            (x, y, w, h) = (face.left(), face.top(), face.width(), face.height())
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Driver", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

            shape = predictor(gray, face)
            shape = face_utils.shape_to_np(shape)
            leftEye = shape[lStart:lEnd]
            rightEye = shape[rStart:rEnd]
            leftEAR = eye_aspect_ratio(leftEye)
            rightEAR = eye_aspect_ratio(rightEye)
            ear = (leftEAR + rightEAR) / 2.0

            left_eye_rect = cv2.boundingRect(leftEye)
            right_eye_rect = cv2.boundingRect(rightEye)
            cv2.rectangle(frame, (left_eye_rect[0], left_eye_rect[1]),
                          (left_eye_rect[0] + left_eye_rect[2], left_eye_rect[1] + left_eye_rect[3]),
                          (0, 255, 0), 2)
            cv2.rectangle(frame, (right_eye_rect[0], right_eye_rect[1]),
                          (right_eye_rect[0] + right_eye_rect[2], right_eye_rect[1] + right_eye_rect[3]),
                          (0, 255, 0), 2)

            if ear < EYE_AR_THRESH:
                if start_time is None:
                    start_time = time.time()
                elif time.time() - start_time >= CLOSED_EYE_DURATION:
                    closure_count += 1
                    print(f"Eye closure detected! Count: {closure_count}")
                    if closure_count == 1:
                        GPIO.output(BUZZER_PIN, GPIO.HIGH)
                        time.sleep(2)
                        GPIO.output(BUZZER_PIN, GPIO.LOW)
                    elif closure_count == 2:
                        GPIO.output(ALERT_PIN, GPIO.HIGH)
                        time.sleep(2)
                        GPIO.output(ALERT_PIN, GPIO.LOW)
                    elif closure_count == 3:
                        print("Third eye closure detected. Stopping the program.")
                        cap.release()
                        GPIO.cleanup()
                        cv2.destroyAllWindows()
                        exit()
                    start_time = None
            else:
                start_time = None

            draw_data_overlay(frame, ear, closure_count)

        cv2.imshow("Driver Monitoring", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    GPIO.cleanup()
    cap.release()
    cv2.destroyAllWindows()

