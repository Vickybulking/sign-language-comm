import React, { useState, useEffect } from 'react';
import VideoStream from './components/VideoStream';
import ChatInterface from './components/ChatInterface';
import { setSignalingServer } from './utils/webRTC';

const App = () => {
    const [messages, setMessages] = useState([]);
    const [serverUrl, setServerUrl] = useState(`ws://${window.location.hostname}:8000/ws`);

    const handleNewMessage = (message) => {
        setMessages((prevMessages) => [...prevMessages, message]);
    };

    const handleServerUrlChange = (event) => {
        const newUrl = event.target.value;
        setServerUrl(newUrl);
        setSignalingServer(newUrl);
    };

    return (
        <div className="app">
            <h1>Sign Language Communication</h1>

            <div style={{ marginBottom: '20px', padding: '10px', border: '1px solid #ccc', borderRadius: '5px' }}>
                <label htmlFor="serverUrl">
                    <strong>Signaling Server URL:</strong>
                    <br />
                    <small>For cross-system communication, enter the IP of the machine running the backend server</small>
                </label>
                <br />
                <input
                    id="serverUrl"
                    type="text"
                    value={serverUrl}
                    onChange={handleServerUrlChange}
                    style={{ width: '100%', padding: '5px', marginTop: '5px' }}
                    placeholder="ws://192.168.1.100:8000/ws"
                />
            </div>

            <VideoStream />
            <ChatInterface messages={messages} onNewMessage={handleNewMessage} />
        </div>
    );
};

export default App;