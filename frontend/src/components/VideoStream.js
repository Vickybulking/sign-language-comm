import React, { useEffect, useRef } from 'react';
import { loadMediaPipe } from '../utils/mediaPipe';
import { startWebRTC, stopWebRTC } from '../utils/webRTC';

const VideoStream = () => {
    const localVideoRef = useRef(null);
    const remoteVideoRef = useRef(null);
    const canvasRef = useRef(null);

    useEffect(() => {
        const initMediaPipe = async () => {
            // Start WebRTC first to get local video stream
            await startWebRTC(localVideoRef.current, remoteVideoRef.current);

            // Initialize MediaPipe and start sending frames
            const hands = await loadMediaPipe(canvasRef.current);

            // Frame loop: feed local video frames to MediaPipe
            let running = true;
            const frameLoop = async () => {
                if (!running) return;
                try {
                    if (localVideoRef.current && hands && hands.send) {
                        await hands.send({ image: localVideoRef.current });
                    }
                } catch (err) {
                    // ignore frame errors
                }
                requestAnimationFrame(frameLoop);
            };
            frameLoop();

            // store stop handle
            cleanupMediaPipe = () => { running = false; };
        };

        initMediaPipe();

        return () => {
            if (typeof cleanupMediaPipe === 'function') cleanupMediaPipe();
            stopWebRTC();
        };
    }, []);

    return (
        <div>
            <video ref={localVideoRef} autoPlay muted playsInline style={{ width: '320px', height: '240px' }}></video>
            <video ref={remoteVideoRef} autoPlay playsInline style={{ width: '320px', height: '240px' }}></video>
            <canvas id="output_canvas" ref={canvasRef} width={640} height={480} style={{ display: 'block', marginTop: '8px' }} />
        </div>
    );
};

export default VideoStream;