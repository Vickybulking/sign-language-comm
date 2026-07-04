# Sign Language Communication System

This project is a lightweight, browser-based real-time bidirectional sign language communication system that integrates MediaPipe, TensorFlow.js, FastAPI, and WebRTC. It aims to facilitate communication for the deaf and hard-of-hearing community through sign language recognition and video communication.

## Features

- Real-time video communication using WebRTC.
- Sign language recognition powered by TensorFlow.js and MediaPipe.
- Chat interface for text communication.
- Responsive design for various devices.

## Project Structure

```
sign-language-comm
├── frontend
│   ├── public
│   │   ├── index.html
│   │   └── styles.css
│   ├── src
│   │   ├── components
│   │   │   ├── VideoStream.js
│   │   │   └── ChatInterface.js
│   │   ├── models
│   │   │   └── signLanguageModel.js
│   │   ├── utils
│   │   │   ├── mediaPipe.js
│   │   │   └── webRTC.js
│   │   ├── App.js
│   │   └── index.js
│   ├── package.json
│   └── webpack.config.js
├── backend
│   ├── app
│   │   ├── main.py
│   │   ├── routes
│   │   │   └── signaling.py
│   │   └── models
│   │       └── user.py
│   ├── requirements.txt
│   └── README.md
├── README.md
└── .gitignore
```

## 🚀 Quick Start (Same System)

1. **Start Backend:**
   ```bash
   cd backend
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

2. **Start Frontend:**
   ```bash
   cd frontend
   npm install
   npm start
   ```

3. **Test:** Open two browser tabs to `http://localhost:3000`

## 🌐 Cross-System Setup (Different Computers)

### Step 1: Find Your IP Address
On the machine that will run the backend server:
- Windows: Run `ipconfig` in Command Prompt
- Linux/Mac: Run `ifconfig` or `ip addr`
- Look for your local network IP (e.g., `192.168.1.100`)

### Step 2: Start Backend Server
```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Step 3: Configure Firewall
Ensure port 8000 is open on the backend machine's firewall.

### Step 4: Start Frontend on Both Systems
On both computers:
```bash
cd frontend
npm install
npm start
```

### Step 5: Connect to Signaling Server
On both computers, open `http://localhost:3000` and:
1. In the "Signaling Server URL" field, enter: `ws://[BACKEND_IP]:8000/ws`
   - Replace `[BACKEND_IP]` with the IP from Step 1
   - Example: `ws://192.168.1.100:8000/ws`

2. Allow camera/microphone permissions when prompted

### Step 6: Test Communication
- Both systems should now be able to see each other's video streams
- WebRTC will establish a direct P2P connection between the browsers

## 🔧 Troubleshooting

### No Video Connection
1. Check that both systems can access the signaling server IP
2. Verify firewall allows port 8000
3. Check browser console for WebRTC errors
4. Ensure both browsers allow camera/microphone access

### Network Issues
- If behind strict NAT/firewalls, you may need TURN servers
- Add TURN server configuration in `frontend/src/utils/webRTC.js`

### Signaling Server Not Reachable
- Verify the backend is running on the correct IP/port
- Test by opening `http://[BACKEND_IP]:8000` in browser

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any improvements or features.

## License

This project is licensed under the MIT License. See the LICENSE file for details.