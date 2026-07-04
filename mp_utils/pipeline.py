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

def load_training_data(data_path, seq_length=30):
    X = []
    y = []
    if not os.path.exists(data_path):
        return np.array(X), np.array(y)
    for action_name in os.listdir(data_path):
        action_dir = os.path.join(data_path, action_name)
        if not os.path.isdir(action_dir):
            continue
        for npy_file in os.listdir(action_dir):
            if npy_file.endswith(".npy"):
                filepath = os.path.join(action_dir, npy_file)
                try:
                    data = np.load(filepath)
                    if data.shape == (seq_length, 258):
                        X.append(data.flatten())
                        y.append(action_name)
                except Exception as e:
                    print(f"Error loading {filepath}: {e}")
    return np.array(X), np.array(y)

class SimpleKNN:
    def __init__(self):
        self.X = np.array([])
        self.y = np.array([])

    def fit(self, X, y):
        self.X = np.array(X)
        self.y = np.array(y)

    def add_sample(self, x, label):
        if len(self.X) == 0:
            self.X = np.array([x])
            self.y = np.array([label])
        else:
            self.X = np.vstack([self.X, x])
            self.y = np.append(self.y, label)

    def predict(self, x_flat):
        if len(self.X) == 0:
            return "unknown", 0.0
        dists = np.linalg.norm(self.X - x_flat, axis=1)
        best_idx = np.argmin(dists)
        best_class = self.y[best_idx]
        confidence = 1.0 / (1.0 + (dists[best_idx] / 10.0))  # Scale distance to nice confidence
        return best_class, confidence

knn = SimpleKNN()
X_train, y_train = load_training_data(DATA_PATH, 30)
if len(X_train) > 0:
    knn.fit(X_train, y_train)
    print(f"Loaded {len(X_train)} saved samples for {len(set(y_train))} signs.")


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

# "predict" or "record"
app_mode = "predict"
last_prediction = None
last_confidence = 0.0
frames_captured_session = 0
last_prediction = None
last_confidence = 0.0
last_speech_time = 0.0
SPEECH_COOLDOWN = 2.0
ENABLE_SPEECH = False
DISPLAY_CONF_THRESHOLD = 0.3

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
    """Fallback predictor used when API is unreachable, or uses Local KNN."""
    global knn
    pred, conf = knn.predict(sequence_array.flatten())
    if pred == "unknown" and current_action:
        return current_action, 0.0
    return pred, conf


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

    # Change app mode and handle actions
    if key == ord('q'):
        break
    elif key == ord('n'):
        name = input('\nEnter the name for the new gesture: ').strip()
        if name:
            current_action = name
            os.makedirs(os.path.join(DATA_PATH, current_action), exist_ok=True)
            print(f"Selected action: '{current_action}'. Press 'r' to record.")
    elif key == ord('r'):
        if current_action:
            print(f"Started RECORDING 30 frames for '{current_action}'! Please do the gesture.")
            app_mode = "record"
            sequence.clear()
        else:
            print("Please press 'n' first to name your gesture!")
    elif key == ord('p'):
        print("Switched to PREDICT mode.")
        app_mode = "predict"
        sequence.clear()

    # Extract Keypoints 
    keypoints = extract_keypoints(results)

    if app_mode == "predict":
        # Continuous capture (sliding window)
        sequence.append(keypoints)

        if len(sequence) == SEQUENCE_LENGTH:
            seq_array = np.array(sequence)
            try:
                response = requests.post(API_URL, json={"sequence": seq_array.tolist()}, timeout=0.1)
                result = response.json()
                pred = result.get("prediction")
                conf = float(result.get("confidence") or 0.0)
            except Exception:
                pred, conf = local_predict(seq_array)

            last_prediction = pred
            last_confidence = conf

            if last_prediction and (time.time() - last_speech_time) > SPEECH_COOLDOWN:
                speak(str(last_prediction))
                last_speech_time = time.time()

    elif app_mode == "record":
        sequence.append(keypoints)
        if len(sequence) == SEQUENCE_LENGTH:
            seq_array = np.array(sequence)
            out_dir = os.path.join(DATA_PATH, current_action)
            existing = sorted([os.path.basename(p) for p in os.listdir(out_dir) if p.endswith('.npy')])
            next_idx = 0
            if existing:
                try:
                    next_idx = int(os.path.splitext(existing[-1])[0]) + 1
                except Exception:
                    next_idx = len(existing)

            out_path = os.path.join(out_dir, f"{next_idx}.npy")
            np.save(out_path, seq_array)
            print(f"✅ Saved gesture sequence to {out_path}")
            
            # Immediately learn the new gesture
            knn.add_sample(seq_array.flatten(), current_action)
            print(f"🧠 Local Model updated with '{current_action}'")
            
            # Auto switch back to Predict mode
            app_mode = "predict"
            sequence.clear()
            print("Switched back to PREDICT mode.")

    # Overlay status and last prediction on frame
    status_text = f"Mode: {app_mode.upper()} | Action: {current_action if current_action else 'None'}"
    cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    pred_text = f"Pred: {last_prediction if last_prediction else '-'} ({last_confidence:.2f})"
    cv2.putText(frame, pred_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)

    # show large overlay when confident
    if last_prediction and last_confidence >= DISPLAY_CONF_THRESHOLD:
        label = str(last_prediction)
        (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 2.0, 3)
        h_frame, w_frame = frame.shape[:2]
        x = (w_frame - w) // 2
        y = (h_frame + h) // 2
        cv2.putText(frame, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 255), 3)

    # Show camera
    cv2.imshow("Camera Feed", frame)

    # Exit key
    if key == ord('q'):
        break


cap.release()
cv2.destroyAllWindows()