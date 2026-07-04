import cv2
import mediapipe as mp
import numpy as np
import os
import requests
from collections import deque
import random
import time
import threading

# ACTIONS may be words or single-letter class names; pressing a letter key
# will select that letter as the current action.
DATA_PATH = "data"


def discover_actions(data_path):
    if not os.path.exists(data_path):
        return []
    return [d for d in sorted(os.listdir(data_path)) if os.path.isdir(os.path.join(data_path, d))]


# populate ACTIONS from data folders if present
ACTIONS = discover_actions(DATA_PATH)

current_action = None
sequence_count = 0

# 🔧 SETTINGS
SEQUENCE_LENGTH = 30

# ✅ Sliding window buffer
sequence = deque(maxlen=SEQUENCE_LENGTH)

# 🔥 Reduced face landmarks (important points only)
FACE_INDICES = [1, 152, 33, 263, 61, 291]

# API URL (moved to top)
API_URL = "http://127.0.0.1:8000/predict"

# MediaPipe setup
mp_holistic = mp.solutions.holistic

# drawing helpers
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose
mp_hands = mp.solutions.hands
mp_face = mp.solutions.face_mesh

holistic = mp_holistic.Holistic(
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

for action in ACTIONS:
    os.makedirs(os.path.join(DATA_PATH, action), exist_ok=True)

cap = cv2.VideoCapture(0)

recording = False
api_available = True
frames_captured_session = 0
last_prediction = None
last_confidence = 0.0
last_speech_time = 0.0
SPEECH_COOLDOWN = 2.0
ENABLE_SPEECH = True

# try to import a local TTS engine; optional
try:
    import pyttsx3
    tts_engine = pyttsx3.init()
except Exception:
    tts_engine = None


# 🔥 Keypoint extraction
def extract_keypoints(results):

    # Pose (33 points)
    pose = np.array(
        [(lm.x, lm.y, lm.z) for lm in results.pose_landmarks.landmark]
    ).flatten() if results.pose_landmarks else np.zeros(33 * 3)

    # Left hand (21 points)
    lh = np.array(
        [(lm.x, lm.y, lm.z) for lm in results.left_hand_landmarks.landmark]
    ).flatten() if results.left_hand_landmarks else np.zeros(21 * 3)

    # Right hand (21 points)
    rh = np.array(
        [(lm.x, lm.y, lm.z) for lm in results.right_hand_landmarks.landmark]
    ).flatten() if results.right_hand_landmarks else np.zeros(21 * 3)

    # 🔥 Reduced face mesh
    if results.face_landmarks:
        face = np.array([
            (results.face_landmarks.landmark[i].x,
             results.face_landmarks.landmark[i].y,
             results.face_landmarks.landmark[i].z)
            for i in FACE_INDICES
        ]).flatten()
    else:
        face = np.zeros(len(FACE_INDICES) * 3)

    return np.concatenate([pose, lh, rh, face])


def local_predict(sequence_array):
    """Fallback predictor used when API is unreachable."""
    # prefer a known action if user selected one
    if current_action:
        return current_action, 0.0

    # otherwise pick a random discovered class if available
    if len(ACTIONS) > 0:
        idx = random.randrange(len(ACTIONS))
        return ACTIONS[idx], 0.0

    return 'unknown', 0.0


def speak(text: str):
    if not ENABLE_SPEECH or tts_engine is None:
        return

    def _s():
        try:
            engine = tts_engine
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass

    threading.Thread(target=_s, daemon=True).start()


# 🎥 MAIN LOOP
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = holistic.process(image)

    # draw landmarks to help "connect the dots" visually
    try:
        if results.pose_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(80,110,10), thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(color=(80,256,121), thickness=2, circle_radius=2)
            )

        if results.left_hand_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                results.left_hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(121,22,76), thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(color=(121,44,250), thickness=2, circle_radius=2)
            )

        if results.right_hand_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                results.right_hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(245,117,66), thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(color=(245,66,230), thickness=2, circle_radius=2)
            )

        if results.face_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                results.face_landmarks,
                mp_face.FACEMESH_TESSELATION,
                mp_drawing.DrawingSpec(color=(10,10,10), thickness=1, circle_radius=1),
                mp_drawing.DrawingSpec(color=(80,110,10), thickness=1, circle_radius=1)
            )
    except Exception:
        # drawing is non-critical; ignore any drawing errors
        pass

    key = cv2.waitKey(1) & 0xFF

    # support selecting an action by pressing a letter key (a-z, A-Z)
    if key != 255:
        try:
            ch = chr(key)
        except Exception:
            ch = ''

        if ch.isalpha():
            current_action = ch.lower()
            os.makedirs(os.path.join(DATA_PATH, current_action), exist_ok=True)
            print(f"Selected action: {current_action}")

    if key == ord('1'):
        current_action = 'hello'
        sequence_count = 0
        print("Selected: HELLO")

    elif key == ord('2'):
        current_action = 'thanks'
        sequence_count = 0
        print("Selected: THANKS")

    elif key == ord('3'):
        current_action = 'yes'
        sequence_count = 0
        print("Selected: YES")

    elif key == ord('4'):
        current_action = 'no'
        sequence_count = 0
        print("Selected: NO")

    # 🔁 Toggle recording
    if key == ord('t'):
        recording = not recording
        print("Recording:", recording)

        if recording:
            frames_captured_session = 0
            print("Started capturing...")
        else:
            print(f"Stopped. Captured {frames_captured_session} frames")

            if len(sequence) > 0:
                buffer_array = np.array(sequence)

                print("\n=== BUFFER INSPECTION ===")
                print("Buffer length:", len(sequence))
                print("Buffer shape:", buffer_array.shape)

                print("\nLast 5 frames:")
                print(buffer_array[-5:])

                print("\nFirst frame (first 10 values):")
                print(buffer_array[0][:10])

                print("\nLast frame (first 10 values):")
                print(buffer_array[-1][:10])

                print("\nNon-zero values (last frame):", np.count_nonzero(buffer_array[-1]))

                # Save captured sequence if an action is selected
                if current_action:
                    out_dir = os.path.join(DATA_PATH, current_action)
                    os.makedirs(out_dir, exist_ok=True)
                    # choose a new filename
                    existing = sorted([os.path.basename(p) for p in os.listdir(out_dir) if p.endswith('.npy')])
                    next_idx = 0
                    if existing:
                        try:
                            next_idx = int(os.path.splitext(existing[-1])[0]) + 1
                        except Exception:
                            next_idx = len(existing)

                    out_path = os.path.join(out_dir, f"{next_idx}.npy")
                    np.save(out_path, buffer_array)
                    print(f"Saved sequence to {out_path}")

            sequence.clear()

    # 🔴 Continuous capture (sliding window)
    if recording:
        keypoints = extract_keypoints(results)
        sequence.append(keypoints)
        frames_captured_session += 1

        if len(sequence) == SEQUENCE_LENGTH:
            seq_array = np.array(sequence)

            try:
                response = requests.post(API_URL, json={"sequence": seq_array.tolist()}, timeout=2.0)
                result = response.json()

                pred = result.get("prediction")
                conf = float(result.get("confidence") or 0.0)

                print("\n=== PREDICTION ===")
                print("Prediction:", pred)
                print("Confidence:", conf)

                last_prediction = pred
                last_confidence = conf

                # speak when prediction changes (cooldown)
                if last_prediction and (time.time() - last_speech_time) > SPEECH_COOLDOWN:
                    speak(str(last_prediction))
                    last_speech_time = time.time()

            except Exception as e:
                print("API error:", e)
                api_available = False
                # fallback to local predictor
                pred, conf = local_predict(seq_array)
                print("Fallback prediction:", pred, "confidence:", conf)

                last_prediction = pred
                last_confidence = conf

                if last_prediction and (time.time() - last_speech_time) > SPEECH_COOLDOWN:
                    speak(str(last_prediction))
                    last_speech_time = time.time()

            sequence.clear()

    # Overlay status and last prediction on frame
    status_text = f"Action: {current_action if current_action else 'None'} | Recording: {recording}"
    cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    pred_text = f"Pred: {last_prediction if last_prediction else '-'} ({last_confidence:.2f})"
    cv2.putText(frame, pred_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)

    # Show camera
    cv2.imshow("Camera Feed", frame)

    # Exit key
    if key == ord('q'):
        break


cap.release()
cv2.destroyAllWindows()