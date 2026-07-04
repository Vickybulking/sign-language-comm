const WebSocket = require('ws');

const wss = new WebSocket.Server({ port: 8000 });

let clients = [];

wss.on('connection', (ws) => {
    clients.push(ws);

    ws.on('message', (message) => {
        clients.forEach(client => {
            if (client !== ws && client.readyState === WebSocket.OPEN) {
                client.send(message.toString());
            }
        });
    });

    ws.on('close', () => {
        clients = clients.filter(c => c !== ws);
    });
});

console.log("WebSocket server running on ws://localhost:8000");