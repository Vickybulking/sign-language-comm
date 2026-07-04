from fastapi import FastAPI
import numpy as np

app = FastAPI()

@app.get("/")
def home():
    return {"message": "API is running"}

@app.post("/predict")
def predict(data: dict):
    sequence = np.array(data["sequence"])

    return {
        "prediction": "hello",  # temporary dummy output
        "confidence": 0.99
    }