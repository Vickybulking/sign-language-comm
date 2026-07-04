import os
import glob
import numpy as np
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.optimizers import Adam

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data')
SEQUENCE_LENGTH = 30


def discover_actions(data_path):
    """Discover class names from subfolders under the data directory."""
    if not os.path.exists(data_path):
        return []
    entries = [d for d in sorted(os.listdir(data_path)) if os.path.isdir(os.path.join(data_path, d))]
    return entries


def load_data():
    actions = discover_actions(DATA_PATH)
    X = []
    y = []

    for idx, action in enumerate(actions):
        folder = os.path.join(DATA_PATH, action)
        files = sorted(glob.glob(os.path.join(folder, '*.npy')))
        for f in files:
            arr = np.load(f)

            # ensure arr has shape (T, features)
            if arr.ndim == 1:
                # flattened; try to infer features = 243
                arr = arr.reshape(-1, 243)

            t = arr.shape[0]

            if t == SEQUENCE_LENGTH:
                seq = arr
            elif t > SEQUENCE_LENGTH:
                # take a centered contiguous window
                start = (t - SEQUENCE_LENGTH) // 2
                seq = arr[start:start + SEQUENCE_LENGTH]
            else:
                # pad with zeros to SEQUENCE_LENGTH
                pad = np.zeros((SEQUENCE_LENGTH - t, arr.shape[1]))
                seq = np.vstack([arr, pad])

            X.append(seq)
            y.append(idx)

    X = np.array(X)
    if len(y) > 0:
        y = to_categorical(y, num_classes=len(actions))
    else:
        y = np.empty((0, len(actions)))

    return X, y, actions


def build_model(input_shape, num_classes):
    model = Sequential()
    model.add(LSTM(64, return_sequences=True, input_shape=input_shape))
    model.add(Dropout(0.3))
    model.add(LSTM(64))
    model.add(Dropout(0.3))
    model.add(Dense(64, activation='relu'))
    model.add(Dense(num_classes, activation='softmax'))
    model.compile(optimizer=Adam(learning_rate=1e-3), loss='categorical_crossentropy', metrics=['accuracy'])
    return model


def main():
    X, y, actions = load_data()

    if X.shape[0] == 0:
        print('No training data found. Place .npy sequence files in data/<action>/')
        return

    print('Discovered classes:', actions)
    print('Loaded', X.shape[0], 'samples. Shape:', X.shape)

    # input shape: (timesteps, features)
    input_shape = (X.shape[1], X.shape[2])
    model = build_model(input_shape, y.shape[1])

    model.fit(X, y, epochs=30, batch_size=8, validation_split=0.1)

    out_dir = os.path.join(os.path.dirname(__file__), 'model')
    os.makedirs(out_dir, exist_ok=True)
    model_path = os.path.join(out_dir, 'model.h5')
    model.save(model_path)
    # also save a small labels file mapping indices to class names
    labels_path = os.path.join(out_dir, 'labels.txt')
    with open(labels_path, 'w') as fh:
        for a in actions:
            fh.write(a + '\n')

    print('Saved model to', model_path)
    print('Saved labels to', labels_path)


if __name__ == '__main__':
    main()
