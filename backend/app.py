from fastapi import FastAPI
import numpy as np
from utils import load_model, predict_sequence

app = FastAPI()

model = load_model()

@app.get("/")
def home():
    return {"message": "MediaPipe Sign API running"}

@app.post("/predict")
def predict(data: dict):
    sequence = np.array(data["sequence"])

    # Validate shape
    if sequence.shape != (30, 243):
        return {"error": f"Invalid shape {sequence.shape}, expected (30,243)"}

    sequence = np.expand_dims(sequence, axis=0)  # (1, 30, 243)

    prediction, confidence = predict_sequence(model, sequence)

    return {
        "prediction": prediction,
        "confidence": float(confidence)
    }