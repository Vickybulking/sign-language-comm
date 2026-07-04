# Sign Language Communication System Backend

This backend is built using FastAPI and serves as the signaling server for the real-time bidirectional sign language communication system. It integrates with WebRTC for peer-to-peer communication and utilizes TensorFlow.js for sign language recognition.

## Setup Instructions

1. **Clone the repository:**
   ```
   git clone <repository-url>
   cd sign-language-comm/backend
   ```

2. **Create a virtual environment:**
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

4. **Run the FastAPI application:**
   ```
   uvicorn app.main:app --reload
   ```

5. **Access the API documentation:**
   Open your browser and navigate to `http://localhost:8000/docs` to view the interactive API documentation.

## Features

- Real-time video communication using WebRTC.
- Sign language recognition using TensorFlow.js.
- User management and signaling through FastAPI.

## Usage

Once the backend is running, connect the frontend application to the backend server to enable real-time communication and sign language recognition features. Follow the instructions in the frontend README for setup and usage.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any improvements or features you would like to add.