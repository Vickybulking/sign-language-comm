import tensorflow as tf
import numpy as np

ACTIONS = ['hello', 'thanks', 'yes', 'no']

def load_model():
    return tf.keras.models.load_model("model/model.h5")

def predict_sequence(model, sequence):
    res = model.predict(sequence)[0]

    idx = np.argmax(res)
    return ACTIONS[idx], res[idx]