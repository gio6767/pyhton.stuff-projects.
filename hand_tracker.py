import cv2
import mediapipe as mp

mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mphands = mp.solutions.hands

# Landmark indices for fingertips (index, middle, ring, pinky) and their PIP joints below them
FINGER_TIPS = [8, 12, 16, 20]
FINGER_PIPS = [6, 10, 14, 18]


def count_fingers(hand_landmarks):
    lm = hand_landmarks.landmark
    fingers_up = 0

    # Four fingers (index to pinky): tip is higher (smaller y) than PIP joint when extended
    for tip, pip in zip(FINGER_TIPS, FINGER_PIPS):
        if lm[tip].y < lm[pip].y:
            fingers_up += 1

    # Thumb: compare x distance relative to index knuckle (landmark 5) and thumb IP joint (3)
    # Works for mirrored webcam view across left/right hands
    if abs(lm[4].x - lm[5].x) > abs(lm[3].x - lm[5].x):
        fingers_up += 1

    return fingers_up


cap = cv2.VideoCapture(0)

with mphands.Hands(
    model_complexity=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
) as handss:
    while cap.isOpened():
        data, image = cap.read()
        if not data or image is None:
            print("Failed to grab frame from camera.")
            break

        # Flip horizontally for mirror/selfie view and convert BGR -> RGB
        image = cv2.flip(image, 1)
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        rgb_image.flags.writeable = False

        results = handss.process(rgb_image)

        rgb_image.flags.writeable = True
        image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

        total_fingers = 0

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    image,
                    hand_landmarks,
                    mphands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style(),
                )
                total_fingers += count_fingers(hand_landmarks)

        # Draw finger count on screen
        cv2.putText(
            image,
            f"Fingers: {total_fingers}",
            (20, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.4,
            (0, 255, 0),
            3,
        )

        cv2.imshow("Handtracker", image)

        # Click the window and press 'q' to quit
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
