import { GameClient } from '/aigf/framework.js';

const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
const playBtn = document.getElementById('play-btn');
const agentSelect = document.getElementById('agent-select');
const resetBtn = document.getElementById('reset-btn');
const messageEl = document.getElementById('manual-status');
const resultEl = document.getElementById('result');
const historyBody = document.getElementById('history-body');
const historyEmpty = document.getElementById('history-empty');
const heldKeys = new Set();
const recordedRuns = new Set();
const history = []; // Page-session only: no local storage or server persistence.
const TILE_SIZE = 40;
let width = 11;
let height = 11;
let latestState = null;
let manualSocket = null;
let manualPlayerId = null;
let manualTimeout = null;
let pendingAutomatic = false;
let lastMoveAt = -Infinity;
let lastShotAt = -Infinity;
let agentOptions = '';
const agentMenu = document.getElementById('agent-options');
const COLORS = {
    background: '#181818', grid: '#282828', text: '#F5F5F5',
    alien: '#ABABAB', diving: '#FF626B', laser: '#65FF9B', player: '#FFD166',
};

canvas.width = width * TILE_SIZE;
canvas.height = height * TILE_SIZE;
const client = new GameClient();

function recordRun(outcome) {
    const data = latestState;
    if (!data?.run_id || recordedRuns.has(data.run_id)) return;
    recordedRuns.add(data.run_id);
    history.unshift({
        mode: data.agent_name || 'External agent', score: data.score,
        wave: data.wave, outcome, seed: data.run_seed ?? 'Random',
    });
    historyEmpty.hidden = true;
    historyBody.replaceChildren();
    document.getElementById('history-count').textContent = `${history.length} ${history.length === 1 ? 'run' : 'runs'}`;
    history.forEach((run) => {
        const item = document.createElement('li');
        item.className = 'history-run';
        const heading = document.createElement('div');
        heading.className = 'run-heading';
        const mode = document.createElement('span');
        mode.className = 'run-mode';
        mode.textContent = run.mode;
        const score = document.createElement('strong');
        score.className = 'run-score';
        score.textContent = run.score;
        const detail = document.createElement('span');
        detail.className = 'run-detail';
        detail.textContent = `Wave ${run.wave} · ${run.outcome} · Seed ${run.seed}`;
        heading.append(mode, score);
        item.append(heading, detail);
        historyBody.append(item);
    });
}

function releaseKeyboard() {
    const socket = manualSocket;
    manualSocket = null;
    manualPlayerId = null;
    heldKeys.clear();
    clearTimeout(manualTimeout);
    if (socket) socket.close();
}

function renderControls() {
    const connected = client.ws?.readyState === WebSocket.OPEN;
    const busy = latestState?.player_id != null;
    const enabled = latestState?.ui_controls === true;
    const starting = latestState?.automatic_pending === true;
    const owned = !!manualSocket || (busy && latestState.control_mode === 'automatic');
    const label = owned ? (latestState?.paused ? 'Resume game' : 'Pause game') : 'Play';
    if (playBtn.textContent !== label) playBtn.textContent = label;
    playBtn.disabled = !enabled || !connected || !latestState || pendingAutomatic || starting ||
        (busy && !owned) || (!!manualSocket && manualPlayerId === null) || !agentSelect.value;
    playBtn.dataset.active = String(owned);
    playBtn.dataset.paused = String(owned && !!latestState?.paused);
    playBtn.dataset.mode = agentSelect.value;
    agentSelect.disabled = !enabled || !connected || busy || !!manualSocket || pendingAutomatic || starting;
    if (agentSelect.disabled) closeAgentMenu();
    document.getElementById('keyboard-hint').hidden = agentSelect.value !== 'manual';
    resetBtn.disabled = !enabled || !connected || !latestState || pendingAutomatic ||
        (!busy && !manualSocket && !latestState.game_over && latestState.control_mode === null);
}

function closeAgentMenu() {
    agentMenu.hidden = true;
    agentSelect.setAttribute('aria-expanded', 'false');
}

function navigateAgentMenu(event) {
    const items = Array.from(agentMenu.children);
    const index = items.indexOf(document.activeElement);
    if (event.key === 'Escape') {
        event.preventDefault();
        closeAgentMenu();
        agentSelect.focus();
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        const direction = event.key === 'ArrowDown' ? 1 : -1;
        items[(index + direction + items.length) % items.length]?.focus();
    } else if (event.key === 'Tab') closeAgentMenu();
}

agentSelect.onclick = () => {
    const open = agentMenu.hidden;
    agentMenu.hidden = !open;
    agentSelect.setAttribute('aria-expanded', String(open));
};
agentSelect.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        agentMenu.hidden = false;
        agentSelect.setAttribute('aria-expanded', 'true');
        const items = Array.from(agentMenu.children);
        (event.key === 'ArrowUp' ? items.at(-1) : items[0])?.focus();
    } else if (event.key === 'Escape') closeAgentMenu();
});
document.addEventListener('pointerdown', (event) => {
    if (!agentSelect.contains(event.target) && !agentMenu.contains(event.target)) closeAgentMenu();
});

client.onSetup = (data) => {
    width = data.width;
    height = data.height;
    canvas.width = width * TILE_SIZE;
    canvas.height = height * TILE_SIZE;
};

client.onUpdate = (data) => {
    const previous = latestState;
    latestState = data;
    pendingAutomatic = false;
    const options = JSON.stringify(data.available_agents || []);
    if (options !== agentOptions) {
        agentOptions = options;
        agentMenu.replaceChildren();
        const agents = [{ id: 'manual', name: 'Manual' }, ...(data.available_agents || [])];
        if (!agents.some((agent) => agent.id === agentSelect.value)) {
            agentSelect.value = agents[0]?.id || '';
        }
        agents.forEach((agent) => {
            const option = document.createElement('button');
            option.type = 'button';
            option.className = 'agent-option';
            option.value = agent.id;
            option.textContent = agent.name;
            option.setAttribute('role', 'option');
            option.setAttribute('aria-selected', String(agent.id === agentSelect.value));
            option.onclick = (event) => {
                agentSelect.value = agent.id;
                agentSelect.textContent = agent.name;
                for (const item of agentMenu.children) {
                    item.setAttribute('aria-selected', String(item.value === agent.id));
                }
                closeAgentMenu();
                // Mouse selection leaves no lingering focused highlight.
                if (event.detail === 0) agentSelect.focus();
                else { option.blur(); agentSelect.blur(); }
                renderControls();
            };
            option.addEventListener('keydown', (event) => navigateAgentMenu(event));
            agentMenu.append(option);
        });
        agentSelect.textContent = agents.find((agent) => agent.id === agentSelect.value)?.name || 'No agents';
    }
    if (data.game_over) {
        recordRun('Game over');
        if (!previous?.game_over) releaseKeyboard();
        resultEl.hidden = false;
        resultEl.textContent = `Game over · Final score: ${data.score} · Wave reached: ${data.wave}`;
    } else {
        resultEl.hidden = true;
        // Clear input across resets and ownership changes.
        if (previous?.run_id !== data.run_id || data._framework.state !== 'RUNNING') heldKeys.clear();
        if (manualPlayerId !== null && data.player_id !== manualPlayerId) releaseKeyboard();
    }
    for (const key of ['score', 'lives', 'wave', 'high_score']) {
        document.getElementById(key).textContent = data[key];
    }
    const status = document.getElementById('status');
    status.textContent = data.game_over ? 'GAME OVER' : data.player_id != null ? 'PLAYING' : 'READY';
    status.className = 'status';
    status.dataset.state = data.game_over ? 'game-over' : data.player_id != null ? 'playing' : data.control_mode ? 'stopped' : 'ready';
    status.textContent = data.game_over ? 'Game over' : data.player_id != null ? 'Playing' : data.control_mode ? 'Stopped' : 'Ready';
    if (data.paused) {
        status.dataset.state = 'paused';
        status.textContent = 'Paused';
    }
    if (data.automatic_pending) {
        status.dataset.state = 'connecting';
        status.textContent = 'Starting';
    }
    messageEl.textContent = !data.ui_controls ? 'Evaluation server · viewer only.'
        : data.control_error ? data.control_error
        : data.automatic_pending ? 'Starting the selected agent…'
        : data.paused ? 'Game paused. Resume to continue, or Reset to start over.'
        : data.game_over ? 'Press Play to start a new game.'
        : manualSocket ? 'A/D or ←/→ to move · Space to shoot. Click the game to focus.'
        : data.control_mode === 'automatic' && data.player_id != null ? `${data.agent_name} is playing.`
        : data.player_id != null ? 'An external agent is playing. Stop it to choose another mode.'
        : 'Choose an agent, then press Play.';
    if (previous?.paused && !data.paused && manualSocket && data.player_id === manualPlayerId) canvas.focus();
    renderControls();
    draw(data);
};

function playManually() {
    if (manualSocket) {
        heldKeys.clear();
        if (manualPlayerId !== null) {
            client.sendAction({ action: latestState?.paused ? 'resume_play' : 'pause_play', run_id: latestState?.run_id });
        }
        return;
    }
    if (!latestState || latestState.player_id != null) return;
    const socket = new WebSocket(GameClient.wsUrl());
    manualSocket = socket;
    lastMoveAt = -Infinity;
    lastShotAt = -Infinity;
    messageEl.textContent = 'Connecting keyboard controls…';
    renderControls();
    manualTimeout = setTimeout(() => {
        if (manualSocket === socket) {
            releaseKeyboard();
            renderControls();
            messageEl.textContent = 'Connection timed out. Try again.';
        }
    }, 5000);
    socket.onopen = () => {
        if (manualSocket === socket) socket.send(JSON.stringify({ client: 'agent', name: 'Browser keyboard' }));
    };
    socket.onmessage = (event) => {
        if (manualSocket !== socket) return;
        const data = JSON.parse(event.data);
        if (data.type === 'setup') {
            manualPlayerId = data.player_id;
            clearTimeout(manualTimeout);
            canvas.focus();
        } else if (data.type === 'reset') heldKeys.clear();
    };
    const disconnected = () => {
        if (manualSocket === socket) {
            releaseKeyboard();
            renderControls();
            messageEl.textContent = 'Keyboard disconnected. Try Play manually again.';
        }
    };
    socket.onerror = disconnected;
    socket.onclose = disconnected;
};

function playAutomatically() {
    if (latestState?.control_mode === 'automatic' && latestState.player_id != null) {
        client.sendAction({ action: latestState.paused ? 'resume_play' : 'pause_play', run_id: latestState.run_id });
    } else {
        pendingAutomatic = true;
        client.sendAction({ action: 'play_automatic', agent: agentSelect.value });
        renderControls();
    }
};
playBtn.onclick = () => {
    if (manualSocket || agentSelect.value === 'manual') playManually();
    else playAutomatically();
};

resetBtn.onclick = () => {
    if (latestState?.player_id != null) recordRun('Reset');
    releaseKeyboard();
    client.sendCommand('RESET');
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
    if (!['KeyA', 'KeyD', 'ArrowLeft', 'ArrowRight', 'Space'].includes(event.code)) return;
    event.preventDefault();
    if (event.repeat) return;
    heldKeys.add(event.code);
    sendKeyboardActions(performance.now());
});
document.addEventListener('keyup', (event) => heldKeys.delete(event.code));
canvas.addEventListener('blur', () => heldKeys.clear());
window.addEventListener('blur', () => heldKeys.clear());
document.addEventListener('visibilitychange', () => heldKeys.clear());
window.addEventListener('pagehide', releaseKeyboard);
setInterval(() => {
    sendKeyboardActions(performance.now());
    if (client.ws?.readyState !== WebSocket.OPEN) {
        heldKeys.clear();
        pendingAutomatic = false;
        messageEl.textContent = 'Connection lost. Waiting for the server…';
        renderControls();
    }
}, 25);

function draw(state) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw grid background dots (sleek arcade matrix style)
    ctx.fillStyle = COLORS.grid;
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
            ctx.fillStyle = COLORS.laser;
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
                ctx.strokeStyle = COLORS.diving;
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.arc(ax, ay, TILE_SIZE / 2 - 2, 0, Math.PI * 2);
                ctx.stroke();
            }

            // Solid invader body
            ctx.fillStyle = alien.is_diving ? COLORS.diving : COLORS.alien;
            ctx.beginPath();
            ctx.arc(ax, ay, TILE_SIZE / 2 - 6, 0, Math.PI * 2);
            ctx.fill();

            // Tiny eyes for fun invader detail
            ctx.fillStyle = COLORS.text;
            ctx.fillRect(ax - 5, ay - 3, 2, 2);
            ctx.fillRect(ax + 3, ay - 3, 2, 2);
        });
    }

    // Draw Player Spaceship (North-pointing Green Triangle)
    ctx.fillStyle = COLORS.player;
    ctx.beginPath();
    const px = state.player_x * TILE_SIZE + TILE_SIZE / 2;
    const py = canvas.height - (state.player_y + 1) * TILE_SIZE + TILE_SIZE / 2;
    ctx.moveTo(px, py - 14);
    ctx.lineTo(px - 14, py + 14);
    ctx.lineTo(px + 14, py + 14);
    ctx.closePath();
    ctx.fill();

    // Subtle thruster glow
    ctx.fillStyle = COLORS.diving;
    ctx.fillRect(px - 4, py + 14, 8, 4);

    // Draw Game Over Screen
    if (state.game_over) {
        ctx.fillStyle = 'rgba(8, 8, 8, 0.88)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        ctx.fillStyle = COLORS.text;
        ctx.font = '600 22px "Source Sans 3"';
        ctx.textAlign = 'center';
        ctx.fillText("GAME OVER", canvas.width / 2, canvas.height / 2 - 40);
        
        ctx.fillStyle = COLORS.text;
        ctx.font = '400 18px "Source Sans 3"';
        ctx.fillText(`Final Score: ${state.score}`, canvas.width / 2, canvas.height / 2 + 10);
        ctx.fillText(`Max Score: ${state.high_score}`, canvas.width / 2, canvas.height / 2 + 50);
        ctx.fillText(`Wave: ${state.wave}`, canvas.width / 2, canvas.height / 2 + 90);
    }
}
