"""Hand sign -> fighter card + sound. Run: py -3.12 ufc_signs.py  (Q quits)"""
import os
import time
import winsound

import cv2
import mediapipe as mp
import numpy as np

W, H, CARD_W = 640, 480, 380
HOLD = 4            # detections in a row before it triggers
SHOW_SECONDS = 5.0
HERE = os.path.dirname(os.path.abspath(__file__))

# sign: (file name without extension, title, accent color BGR)
FIGHTERS = {
    "fist": ("ilia_topuria", "ILIA TOPURIA", (40, 40, 220)),
    "up": ("charles_oliveira", "CHARLES OLIVEIRA", (30, 190, 240)),
    "down": ("max_holloway", "MAX HOLLOWAY", (220, 140, 40)),
}


def make_card(file_name, title, color):
    """Fit the whole photo into the side panel and add the name."""
    card = np.full((H, CARD_W, 3), 18, np.uint8)
    img = cv2.imread(os.path.join(HERE, file_name + ".jpg"))
    if img is None:
        print("Missing picture:", file_name + ".jpg")
    else:
        scale = min(CARD_W / img.shape[1], (H - 60) / img.shape[0])
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        h, w = img.shape[:2]
        y, x = (H - 60 - h) // 2, (CARD_W - w) // 2
        card[y:y + h, x:x + w] = img
    cv2.rectangle(card, (0, H - 60), (CARD_W, H), color, -1)
    font = cv2.FONT_HERSHEY_DUPLEX
    tw = cv2.getTextSize(title, font, 0.9, 2)[0][0]
    cv2.putText(card, title, ((CARD_W - tw) // 2, H - 20), font, 0.9,
                (255, 255, 255), 2, cv2.LINE_AA)
    return card


def read_sign(hand):
    p = np.array([(l.x * W, l.y * H) for l in hand.landmark])

    def reach(tip, pip):
        return np.linalg.norm(p[tip] - p[0]) / (np.linalg.norm(p[pip] - p[0]) + 1e-6)

    index = reach(8, 6)
    others_closed = all(reach(t, t - 2) < 1.05 for t in (12, 16, 20))
    if not others_closed:
        return None
    size = np.linalg.norm(p[9] - p[0])
    dx, dy = p[8] - p[5]
    if np.hypot(dx, dy) > 0.55 * size and abs(dy) > abs(dx):
        if dy < 0 and index > 1.15:
            return "up"
        if dy > 0:
            return "down"
    return "fist" if index < 1.0 else None


def main():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
    if not cap.isOpened():
        print("Could not open the webcam. Close other apps that use it.")
        return
    hands = mp.solutions.hands.Hands(max_num_hands=1, model_complexity=0,
                                     min_detection_confidence=0.6,
                                     min_tracking_confidence=0.5)
    cards = {sign: make_card(*info) for sign, info in FIGHTERS.items()}

    seen, hits, armed = None, 0, True
    active, started, count, fails = None, 0.0, 0, 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None or frame.size == 0:
                fails += 1
                if fails > 100 or cv2.waitKey(10) & 0xFF == ord("q"):
                    break
                continue
            fails = 0
            frame = cv2.flip(cv2.resize(frame, (W, H)), 1)
            count += 1

            if count % 2 == 0:
                found = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).multi_hand_landmarks
                sign = read_sign(found[0]) if found else None
                hits = hits + 1 if sign and sign == seen else 1
                if sign != seen:
                    armed = True
                seen = sign
                if sign and armed and hits >= HOLD:
                    active, started, armed = sign, time.time(), False
                    sound = os.path.join(HERE, FIGHTERS[sign][0] + ".wav")
                    if os.path.isfile(sound):
                        winsound.PlaySound(sound, winsound.SND_FILENAME | winsound.SND_ASYNC)

            panel = np.full((H, CARD_W, 3), 18, np.uint8)
            age = time.time() - started
            if active and age < SHOW_SECONDS:
                slide = int(CARD_W * max(0.0, 1 - age / 0.25) ** 2)
                panel[:, slide:] = cards[active][:, :CARD_W - slide]
                if age < 0.15:
                    frame = cv2.addWeighted(frame, 0.5, np.full_like(frame, FIGHTERS[active][2]), 0.5, 0)
            else:
                for i, line in enumerate(("Fist: Topuria", "Point up: Oliveira",
                                          "Point down: Holloway")):
                    cv2.putText(panel, line, (30, 180 + i * 50), cv2.FONT_HERSHEY_SIMPLEX,
                                0.8, (220, 220, 220), 2, cv2.LINE_AA)

            cv2.imshow("UFC Signs", np.hstack([frame, panel]))
            if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
                break
    finally:
        cap.release()
        hands.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
