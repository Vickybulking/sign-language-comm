// Configure this to your signaling server's IP address
// For two different systems, use the IP of the machine running the backend
let SIGNALING_SERVER_URL = `ws://${window.location.hostname}:8000/ws`;

// Function to set custom signaling server URL (useful for cross-system communication)
export const setSignalingServer = (serverUrl) => {
    SIGNALING_SERVER_URL = serverUrl;
};

// WebRTC ICE servers for NAT traversal (required for cross-system communication)
const ICE_SERVERS = {
    iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
        // Add TURN servers here if needed for complex network setups
        // { urls: 'turn:your-turn-server.com', username: 'user', credential: 'pass' }
    ]
};

let signalingSocket = null;
let localStream = null;
let remoteStream = null;
let peerConnection = null;
const clientId = Math.random().toString(36).slice(2);

const sendSignal = (payload) => {
    if (!signalingSocket || signalingSocket.readyState !== WebSocket.OPEN) return;
    signalingSocket.send(JSON.stringify({ ...payload, clientId }));
};

export const createPeerConnection = (onTrackReceived) => {
    const pc = new RTCPeerConnection(ICE_SERVERS);

    pc.onicecandidate = (event) => {
        if (event.candidate) {
            sendSignal({ type: 'ice-candidate', candidate: event.candidate });
        }
    };

    pc.ontrack = (event) => {
        if (event.streams && event.streams[0]) {
            onTrackReceived(event.streams[0]);
        }
    };

    return pc;
};

export const addLocalStreamToPeer = (pc, stream) => {
    stream.getTracks().forEach((track) => {
        pc.addTrack(track, stream);
    });
};

export const createOffer = async (pc) => {
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    sendSignal({ type: 'offer', offer });
};

export const handleOffer = async (pc, offer) => {
    await pc.setRemoteDescription(new RTCSessionDescription(offer));
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    sendSignal({ type: 'answer', answer });
};

export const handleAnswer = async (pc, answer) => {
    await pc.setRemoteDescription(new RTCSessionDescription(answer));
};

export const handleIceCandidate = async (pc, candidate) => {
    try {
        await pc.addIceCandidate(new RTCIceCandidate(candidate));
    } catch (err) {
        console.warn('Failed to add ICE candidate:', err);
    }
};

export const startWebRTC = async (localVideoEl, remoteVideoEl) => {
    if (!localVideoEl || !remoteVideoEl) {
        throw new Error('Local and remote video elements are required');
    }

    localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    localVideoEl.srcObject = localStream;

    peerConnection = createPeerConnection((stream) => {
        remoteStream = stream;
        remoteVideoEl.srcObject = stream;
    });

    addLocalStreamToPeer(peerConnection, localStream);

    signalingSocket = new WebSocket(SIGNALING_SERVER_URL);

    signalingSocket.onopen = () => {
        console.log('WebRTC signaling connected');
        sendSignal({ type: 'ready' });
    };

    signalingSocket.onmessage = async (event) => {
        const message = JSON.parse(event.data);
        if (message.clientId === clientId) return;

        switch (message.type) {
            case 'ready':
                if (!peerConnection.currentRemoteDescription) {
                    await createOffer(peerConnection);
                }
                break;
            case 'offer':
                await handleOffer(peerConnection, message.offer);
                break;
            case 'answer':
                await handleAnswer(peerConnection, message.answer);
                break;
            case 'ice-candidate':
                await handleIceCandidate(peerConnection, message.candidate);
                break;
            default:
                console.warn('Unknown signaling message type:', message.type);
        }
    };

    signalingSocket.onclose = () => console.log('WebRTC signaling disconnected');
    signalingSocket.onerror = (error) => console.error('WebRTC signaling error', error);
};

export const stopWebRTC = () => {
    if (localStream) {
        localStream.getTracks().forEach((track) => track.stop());
        localStream = null;
    }

    if (peerConnection) {
        peerConnection.getSenders().forEach((sender) => {
            if (sender.track) sender.track.stop();
        });
        peerConnection.close();
        peerConnection = null;
    }

    if (signalingSocket) {
        signalingSocket.close();
        signalingSocket = null;
    }
};