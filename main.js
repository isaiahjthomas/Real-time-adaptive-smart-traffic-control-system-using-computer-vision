// --- Auth Check ---
const sessionRole = sessionStorage.getItem('metropulse_role');
const sessionUser = sessionStorage.getItem('metropulse_user');

if (!sessionRole || !sessionUser) {
    window.location.replace('./login.html');
} else {
    document.addEventListener('DOMContentLoaded', () => {
        const roleDisplay = document.getElementById('user-role-display');
        if (roleDisplay) {
            roleDisplay.textContent = `${sessionUser.toUpperCase()} | ${sessionRole.toUpperCase()}`;
        }
        
        const logoutBtn = document.getElementById('logout-btn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', (e) => {
                e.preventDefault();
                sessionStorage.removeItem('metropulse_role');
                sessionStorage.removeItem('metropulse_user');
                window.location.replace('./login.html');
            });
        }
    });
}
// --- End Auth Check ---

const API_BASE_URL = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws';

const uploadBtn = document.getElementById('upload-btn');
const statusDiv = document.getElementById('upload-status');
const alertsContainer = document.getElementById('alerts-container');

// --- Role UI Logic ---
const adminControls = document.getElementById('admin-controls');
const overrideControls = document.getElementById('manual-override-controls');

if (adminControls) adminControls.classList.remove('hidden');
if (overrideControls) overrideControls.classList.remove('hidden');
// --- End Role UI Logic ---

// --- Manual Override Logic ---
const overrideBtns = document.querySelectorAll('.override-btn');
overrideBtns.forEach(btn => {
    btn.addEventListener('click', async () => {
        const laneId = parseInt(btn.dataset.lane);
        
        // Update UI
        overrideBtns.forEach(b => {
            b.style.backgroundColor = 'var(--primary)';
            b.classList.remove('active-override');
        });
        btn.style.backgroundColor = 'var(--secondary)';
        btn.classList.add('active-override');
        
        try {
            await fetch(`${API_BASE_URL}/override_signal`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ lane_id: laneId })
            });
        } catch (e) {
            console.error("Failed to set override:", e);
        }
    });
});
// --- End Manual Override Logic ---

// Connect to WebSocket for real-time stats
function connectWebSocket() {
    const ws = new WebSocket(WS_URL);
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        const now = new Date().toLocaleTimeString('en-US', { hour12: false });
        let updateChart = false;

        // Update lanes
        for (let i = 0; i < 4; i++) {
            if (data[i]) {
                updateLane(i, data[i]);
                
                // Update global simulation state
                if (window.laneStates) {
                    window.laneStates[i] = {
                        vehicle_count: data[i].vehicle_count || 0,
                        signal: data[i].signal || 'RED',
                        density: data[i].density || 0
                    };
                }

                if (trafficChart) {
                    // Fallback to 0 if undefined
                    trafficChart.data.datasets[i].data.push(data[i].vehicle_count || 0);
                    updateChart = true;
                }
            }
        }
        
        if (updateChart && trafficChart) {
            trafficChart.data.labels.push(now);
            if (trafficChart.data.labels.length > maxDataPoints) {
                trafficChart.data.labels.shift();
                trafficChart.data.datasets.forEach(dataset => dataset.data.shift());
            }
            trafficChart.update();
        }
    };

    ws.onclose = () => {
        console.log('WebSocket disconnected. Reconnecting in 2s...');
        setTimeout(connectWebSocket, 2000);
    };
}

const recentAlerts = [];

function updateLane(laneId, state) {
    const signalDiv = document.getElementById(`signal-${laneId}`);
    const countDiv = document.getElementById(`count-${laneId}`);
    
    if (countDiv && state.vehicle_count !== undefined) {
        countDiv.textContent = `Vehicles: ${state.vehicle_count}`;
    }

    if (!signalDiv) return;

    const housing = signalDiv.querySelector('.traffic-light-housing');
    const timeSpan = signalDiv.querySelector('.time');

    // Update lights
    if (housing) {
        const redLight = housing.querySelector('.tl-red');
        const yellowLight = housing.querySelector('.tl-yellow');
        const greenLight = housing.querySelector('.tl-green');
        
        redLight.classList.remove('active');
        yellowLight.classList.remove('active');
        greenLight.classList.remove('active');
        
        if (state.signal === 'RED') redLight.classList.add('active');
        else if (state.signal === 'YELLOW') yellowLight.classList.add('active');
        else if (state.signal === 'GREEN') greenLight.classList.add('active');
    }
    
    // Update time
    if (state.signal === 'RED') {
        timeSpan.textContent = 'HOLD';
        timeSpan.className = 'time red-text';
    } else if (state.signal === 'YELLOW') {
        timeSpan.textContent = `${Math.round(state.time)}s`;
        timeSpan.className = 'time yellow-text';
    } else {
        timeSpan.textContent = `${Math.round(state.time)}s`;
        timeSpan.className = 'time green-text';
    }

    // Process alerts
    if (state.alert) {
        // Prevent spamming the same alert
        const alertMsg = `Lane ${laneId + 1}: ${state.alert}`;
        if (!recentAlerts.includes(alertMsg)) {
            recentAlerts.push(alertMsg);
            if (recentAlerts.length > 20) recentAlerts.shift(); // Keep history manageable
            
            const timeStr = new Date().toLocaleTimeString('en-US', { hour12: false });
            addAlert(alertMsg, state.alert === 'ACCIDENT' ? 'error' : 'warning', timeStr);
        }
    }
}

function addAlert(msg, type, timeStr) {
    const div = document.createElement('div');
    div.className = `alert-item ${type}`;
    div.innerHTML = `
        <span class="alert-time">${timeStr}</span>
        <span class="alert-message">${msg}</span>
    `;
    alertsContainer.prepend(div);
    
    // Keep max 10 visible
    if (alertsContainer.children.length > 10) {
        alertsContainer.removeChild(alertsContainer.lastChild);
    }
}

uploadBtn.addEventListener('click', async () => {
    const files = [];
    for (let i = 0; i < 4; i++) {
        const input = document.getElementById(`video-lane-${i}`);
        if (input.files.length > 0) {
            files.push(input.files[0]);
        }
    }

    if (files.length !== 4) {
        statusDiv.textContent = 'Please select a video file for all 4 lanes.';
        statusDiv.style.color = 'var(--error)';
        return;
    }

    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Initializing...';
    statusDiv.textContent = '';

    try {
        const response = await fetch(`${API_BASE_URL}/upload_lanes`, {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            statusDiv.textContent = 'System Active. Starting streams...';
            statusDiv.style.color = 'var(--secondary)';
            
            // Set the video stream sources
            const timestamp = new Date().getTime();
            for (let i = 0; i < 4; i++) {
                const img = document.getElementById(`stream-${i}`);
                if (img) {
                    img.src = `${API_BASE_URL}/video_feed/${i}?t=${timestamp}`;
                }
            }
        } else {
            const err = await response.json();
            statusDiv.textContent = `Error: ${err.detail || 'Upload failed.'}`;
            statusDiv.style.color = 'var(--error)';
        }
    } catch (error) {
        statusDiv.textContent = 'Error connecting to server.';
        statusDiv.style.color = 'var(--error)';
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Initialize System';
    }
});

// --- Tabs Logic ---
const tabCommandCenter = document.getElementById('tab-command-center');
const tabAnalytics = document.getElementById('tab-analytics');
const tabSimulation = document.getElementById('tab-simulation');
const viewCommandCenter = document.getElementById('view-command-center');
const viewAnalytics = document.getElementById('view-analytics');
const viewSimulation = document.getElementById('view-simulation');

function hideAllViews() {
    tabCommandCenter.classList.remove('active');
    tabAnalytics.classList.remove('active');
    tabSimulation.classList.remove('active');
    viewCommandCenter.classList.remove('active-view');
    viewAnalytics.classList.remove('active-view');
    viewSimulation.classList.remove('active-view');
}

if (tabCommandCenter && tabAnalytics && tabSimulation) {
    tabCommandCenter.addEventListener('click', (e) => {
        e.preventDefault();
        hideAllViews();
        tabCommandCenter.classList.add('active');
        viewCommandCenter.classList.add('active-view');
    });

    tabAnalytics.addEventListener('click', (e) => {
        e.preventDefault();
        hideAllViews();
        tabAnalytics.classList.add('active');
        viewAnalytics.classList.add('active-view');
        
        // Resize chart to fit container correctly when made visible
        if (trafficChart) {
            trafficChart.resize();
        }
    });

    tabSimulation.addEventListener('click', (e) => {
        e.preventDefault();
        hideAllViews();
        tabSimulation.classList.add('active');
        viewSimulation.classList.add('active-view');
    });
}

// --- Chart.js Initialization ---
let trafficChart;
const maxDataPoints = 30; // 30 seconds of history

function initChart() {
    const ctx = document.getElementById('trafficChart');
    if (!ctx) return;
    
    trafficChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                { label: 'Lane 1', data: [], borderColor: '#00f0ff', backgroundColor: 'rgba(0, 240, 255, 0.1)', fill: true, tension: 0.4 },
                { label: 'Lane 2', data: [], borderColor: '#4edea3', backgroundColor: 'rgba(78, 222, 163, 0.1)', fill: true, tension: 0.4 },
                { label: 'Lane 3', data: [], borderColor: '#ffd19c', backgroundColor: 'rgba(255, 209, 156, 0.1)', fill: true, tension: 0.4 },
                { label: 'Lane 4', data: [], borderColor: '#ffb4ab', backgroundColor: 'rgba(255, 180, 171, 0.1)', fill: true, tension: 0.4 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#849495', stepSize: 1 }
                },
                x: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#849495' }
                }
            },
            plugins: {
                legend: { labels: { color: '#dce4e5' } }
            }
        }
    });
}
document.addEventListener('DOMContentLoaded', initChart);

// Initialize WebSocket
connectWebSocket();
