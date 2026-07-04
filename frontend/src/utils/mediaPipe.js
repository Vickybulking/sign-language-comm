export const loadMediaPipe = async (canvasElement) => {
    // Load MediaPipe from CDN
    await loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/hands/hands.js');
    await loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/drawing_utils/drawing_utils.js');

    // store canvas reference used by onResults
    _canvasElement = canvasElement || document.getElementById('output_canvas');

    const hands = new window.Hands({
        locateFile: (file) => {
            return `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`;
        }
    });

    hands.setOptions({
        maxNumHands: 2,
        modelComplexity: 1,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5,
    });

    hands.onResults(onResults);

    return hands;
};

let _canvasElement = null;

const loadScript = (src) => {
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = src;
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
    });
};

const onResults = (results) => {
    const canvasElement = _canvasElement || document.getElementById('output_canvas');
    if (!canvasElement) return;

    const ctx = canvasElement.getContext('2d');
    ctx.save();
    ctx.clearRect(0, 0, canvasElement.width, canvasElement.height);
    ctx.drawImage(results.image, 0, 0, canvasElement.width, canvasElement.height);

    if (results.multiHandLandmarks && window.DrawingUtils && window.Hands) {
        for (const landmarks of results.multiHandLandmarks) {
            window.DrawingUtils.drawConnectors(ctx, landmarks, window.Hands.HAND_CONNECTIONS, { color: '#00FF00', lineWidth: 5 });
            window.DrawingUtils.drawLandmarks(ctx, landmarks, { color: '#FF0000', lineWidth: 2 });
        }
    }
    ctx.restore();
};