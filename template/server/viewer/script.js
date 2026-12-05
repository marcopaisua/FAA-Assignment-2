import { GameClient } from '/aigf/framework.js';

const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
const scoreEl = document.getElementById('score');
const livesEl = document.getElementById('lives');
const waveEl = document.getElementById('wave');
const highScoreEl = document.getElementById('high_score');
const statusEl = document.getElementById('status');
const startBtn = document.getElementById('start-btn');
const resetBtn = document.getElementById('reset-btn');

const TILE_SIZE = 40;
let width = 11;
let height = 11;

// Nord Palette
const NORD = {
    nord0: "#2e3440",
    nord1: "#3b4252",
    nord2: "#434c5e",
    nord3: "#4c566a",
    nord4: "#d8dee9",
    nord5: "#e5e9f0",
    nord6: "#eceff4",
    nord7: "#8fbcbb",
    nord8: "#88c0d0", // player color alternative
    nord9: "#81a1c1",
    nord10: "#5e81ac",
    nord11: "#bf616a", // red (aliens)
    nord12: "#d08770", // orange (diving aliens)
    nord13: "#ebcb8b", // yellow (lasers)
    nord14: "#a3be8c", // green (player spaceship)
    nord15: "#b48ead"  // purple
};

// Initialize canvas size immediately
canvas.width = width * TILE_SIZE;
canvas.height = height * TILE_SIZE;

const client = new GameClient();

client.onSetup = (data) => {
    width = data.width;
    height = data.height;
    canvas.width = width * TILE_SIZE;
    canvas.height = height * TILE_SIZE;
};

client.onUpdate = (data) => {
    scoreEl.innerText = data.score;
    livesEl.innerText = data.lives;
    waveEl.innerText = data.wave;
    highScoreEl.innerText = data.high_score;
    
    const state = data._framework.state;
    statusEl.innerText = state;
    statusEl.className = 'badge ' + (state === 'RUNNING' ? 'badge-running' : 'badge-lobby');
    
    updateManualState(data);
    draw(data);
};

startBtn.onclick = () => client.sendCommand('START');
resetBtn.onclick = () => {
    heldKeys.clear();
    client.sendCommand('RESET');
};


// Manual play uses the same agent protocol as the Python agents.
const manualBtn = document.getElementById('manual-btn');
const manualStatus = document.getElementById('manual-status');
const heldKeys = new Set();
const movementKeys = new Map([
    ['KeyA', 'WEST'], ['ArrowLeft', 'WEST'],
    ['KeyD', 'EAST'], ['ArrowRight', 'EAST'],
]);
let manualSocket = null;
let manualPlayerId = null;
let latestState = null;
let manualTimeout = null;
let lastMoveAt = -Infinity;
let lastShotAt = -Infinity;

function stopManual(message = 'Spectator mode. Leaving manual play resets your run.') {
    const socket = manualSocket;
    manualSocket = null;
    manualPlayerId = null;
    heldKeys.clear();
    clearTimeout(manualTimeout);
    if (socket) socket.close();
    manualBtn.textContent = 'Play manually';
    manualStatus.textContent = message;
    manualBtn.disabled = !latestState || latestState.player_id !== null;
}

function updateManualState(data) {
    latestState = data;
    if (manualSocket) {
        if (manualPlayerId !== null && data.player_id !== manualPlayerId) {
            stopManual('Another agent controls the player. Stop it before playing manually.');
            return;
        }
        if (data.game_over || data._framework.state !== 'RUNNING') heldKeys.clear();
    } else {
        manualBtn.disabled = data.player_id !== null;
        manualStatus.textContent = data.player_id !== null
            ? 'An agent controls the player. Stop it before playing manually.'
            : 'Spectator mode. Choose Play manually to use the keyboard.';
    }
}

manualBtn.onclick = () => {
    if (manualSocket) {
        stopManual();
        return;
    }
    if (!latestState || latestState.player_id !== null) return;
    const socket = new WebSocket(GameClient.wsUrl());
    manualSocket = socket;
    lastMoveAt = -Infinity;
    lastShotAt = -Infinity;
    manualBtn.textContent = 'Stop playing';
    manualStatus.textContent = 'Connecting keyboard controls…';
    manualTimeout = setTimeout(() => {
        if (manualSocket === socket) stopManual('Connection timed out. Try again.');
    }, 5000);
    socket.onopen = () => {
        if (manualSocket === socket) {
            socket.send(JSON.stringify({ client: 'agent', name: 'Browser keyboard' }));
        }
    };
    socket.onmessage = (event) => {
        if (manualSocket !== socket) return;
        const data = JSON.parse(event.data);
        if (data.type === 'setup') {
            manualPlayerId = data.player_id;
            clearTimeout(manualTimeout);
            manualStatus.textContent = 'A/D or ←/→ to move · Space to shoot. Click the game to focus. Stopping resets this run.';
            canvas.focus();
        } else if (data.type === 'reset') {
            heldKeys.clear();
        }
    };
    socket.onerror = () => {
        if (manualSocket === socket) stopManual('Could not connect keyboard controls. Check the server and try again.');
    };
    socket.onclose = () => {
        if (manualSocket === socket) stopManual('Keyboard disconnected. Choose Play manually to reconnect.');
    };
};

function sendKeyboardActions(now) {
    if (!manualSocket || manualSocket.readyState !== WebSocket.OPEN ||
        manualPlayerId === null || latestState?.player_id !== manualPlayerId ||
        latestState.game_over || latestState._framework.state !== 'RUNNING' ||
        document.activeElement !== canvas || document.hidden) return;
    const west = heldKeys.has('KeyA') || heldKeys.has('ArrowLeft');
    const east = heldKeys.has('KeyD') || heldKeys.has('ArrowRight');
    if (west !== east && now - lastMoveAt >= 100) {
        manualSocket.send(JSON.stringify({ action: 'move', direction: west ? 'WEST' : 'EAST' }));
        lastMoveAt = now;
    }
    if (heldKeys.has('Space') && now - lastShotAt >= 100) {
        manualSocket.send(JSON.stringify({ action: 'shoot' }));
        lastShotAt = now;
    }
}

canvas.addEventListener('click', () => canvas.focus());
document.addEventListener('keydown', (event) => {
    if (!manualSocket || document.activeElement !== canvas || event.ctrlKey || event.metaKey || event.altKey) return;
    if (!movementKeys.has(event.code) && event.code !== 'Space') return;
    event.preventDefault();
    if (event.repeat) return;
    heldKeys.add(event.code);
    sendKeyboardActions(performance.now());
});
document.addEventListener('keyup', (event) => {
    heldKeys.delete(event.code);
    if (manualSocket && document.activeElement === canvas &&
        (movementKeys.has(event.code) || event.code === 'Space')) event.preventDefault();
});
canvas.addEventListener('blur', () => heldKeys.clear());
window.addEventListener('blur', () => heldKeys.clear());
document.addEventListener('visibilitychange', () => heldKeys.clear());
window.addEventListener('pagehide', () => stopManual());
setInterval(() => sendKeyboardActions(performance.now()), 25);

function draw(state) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw grid background dots (sleek arcade matrix style)
    ctx.fillStyle = NORD.nord2;
    for (let x = 0; x < width; x++) {
        for (let y = 0; y < height; y++) {
            ctx.beginPath();
            ctx.arc(x * TILE_SIZE + TILE_SIZE / 2, y * TILE_SIZE + TILE_SIZE / 2, 1.5, 0, Math.PI * 2);
            ctx.fill();
        }
    }

    // Draw lasers (yellow glowing vertical lines)
    if (state.lasers) {
        state.lasers.forEach(laser => {
            ctx.fillStyle = NORD.nord13;
            ctx.fillRect(
                laser.x * TILE_SIZE + TILE_SIZE / 2 - 2, 
                canvas.height - (laser.y + 1) * TILE_SIZE, 
                4, 
                15
            );
        });
    }

    // Draw Aliens (normal = red, diving = orange)
    if (state.aliens) {
        state.aliens.forEach(alien => {
            if (!alien.active) return;
            
            const ax = alien.x * TILE_SIZE + TILE_SIZE / 2;
            const ay = canvas.height - (alien.y + 1) * TILE_SIZE + TILE_SIZE / 2;
            
            // Outer warning ring for diving alien
            if (alien.is_diving) {
                ctx.strokeStyle = NORD.nord12;
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.arc(ax, ay, TILE_SIZE / 2 - 2, 0, Math.PI * 2);
                ctx.stroke();
            }

            // Solid invader body
            ctx.fillStyle = alien.is_diving ? NORD.nord12 : NORD.nord11;
            ctx.beginPath();
            ctx.arc(ax, ay, TILE_SIZE / 2 - 6, 0, Math.PI * 2);
            ctx.fill();

            // Tiny eyes for fun invader detail
            ctx.fillStyle = NORD.nord6;
            ctx.fillRect(ax - 5, ay - 3, 2, 2);
            ctx.fillRect(ax + 3, ay - 3, 2, 2);
        });
    }

    // Draw Player Spaceship (North-pointing Green Triangle)
    ctx.fillStyle = NORD.nord14;
    ctx.beginPath();
    const px = state.player_x * TILE_SIZE + TILE_SIZE / 2;
    const py = canvas.height - (state.player_y + 1) * TILE_SIZE + TILE_SIZE / 2;
    ctx.moveTo(px, py - 14);
    ctx.lineTo(px - 14, py + 14);
    ctx.lineTo(px + 14, py + 14);
    ctx.closePath();
    ctx.fill();

    // Subtle thruster glow
    ctx.fillStyle = NORD.nord12;
    ctx.fillRect(px - 4, py + 14, 8, 4);

    // Draw Game Over Screen
    if (state.game_over) {
        ctx.fillStyle = 'rgba(46, 52, 64, 0.85)'; // Nord0 with opacity
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        ctx.fillStyle = NORD.nord11;
        ctx.font = 'bold 48px Arial';
        ctx.textAlign = 'center';
        ctx.fillText("GAME OVER", canvas.width / 2, canvas.height / 2 - 40);
        
        ctx.fillStyle = NORD.nord6;
        ctx.font = 'bold 24px Arial';
        ctx.fillText(`Final Score: ${state.score}`, canvas.width / 2, canvas.height / 2 + 10);
        ctx.fillText(`Max Score: ${state.high_score}`, canvas.width / 2, canvas.height / 2 + 50);
        ctx.fillText(`Wave: ${state.wave}`, canvas.width / 2, canvas.height / 2 + 90);
    }
}
