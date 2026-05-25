// HTML5 Canvas Traffic Simulation connected to Live Backend Data

const canvas = document.getElementById('simCanvas');
const ctx = canvas.getContext('2d');

const WIDTH = 800;
const HEIGHT = 800;
canvas.width = WIDTH;
canvas.height = HEIGHT;

const CENTER_X = WIDTH / 2;
const CENTER_Y = HEIGHT / 2;
const LANE_WIDTH = 80;

const COLORS = {
    bg: '#282828',
    road: '#3c3c3c',
    line: '#c8c8c8',
    red: '#ff0000',
    yellow: '#ffff00',
    green: '#00ff00',
    black: '#000000'
};

const CAR_COLORS = [
    '#c83232', '#32c832', '#3232c8', 
    '#c8c832', '#c832c8', '#32c8c8',
    '#ffa500', '#ff69b4'
];

// Globally accessible lane states populated by main.js websocket
window.laneStates = {
    0: { vehicle_count: 0, signal: 'RED', density: 0 },
    1: { vehicle_count: 0, signal: 'RED', density: 0 },
    2: { vehicle_count: 0, signal: 'RED', density: 0 },
    3: { vehicle_count: 0, signal: 'RED', density: 0 }
};

const lanesConfig = {
    0: { startX: CENTER_X - LANE_WIDTH/2, startY: -50, dirX: 0, dirY: 1, stopY: CENTER_Y - 100 }, // North
    1: { startX: WIDTH + 50, startY: CENTER_Y - LANE_WIDTH/2, dirX: -1, dirY: 0, stopX: CENTER_X + 100 }, // East
    2: { startX: CENTER_X + 10, startY: HEIGHT + 50, dirX: 0, dirY: -1, stopY: CENTER_Y + 100 }, // South
    3: { startX: -50, startY: CENTER_Y + 10, dirX: 1, dirY: 0, stopX: CENTER_X - 100 } // West
};

class Car {
    constructor(laneId) {
        this.laneId = laneId;
        const config = lanesConfig[laneId];
        this.x = config.startX;
        this.y = config.startY;
        this.dirX = config.dirX;
        this.dirY = config.dirY;
        this.speed = Math.random() * 1.5 + 2.0; // 2.0 to 3.5
        this.color = CAR_COLORS[Math.floor(Math.random() * CAR_COLORS.length)];
        this.stopped = false;
        
        this.width = 30;
        this.height = 50;
        if (laneId === 1 || laneId === 3) {
            this.width = 50;
            this.height = 30;
        }
    }

    draw(ctx) {
        ctx.fillStyle = this.color;
        
        // Draw body
        ctx.beginPath();
        ctx.roundRect(this.x, this.y, this.width, this.height, 5);
        ctx.fill();

        // Draw windshield
        ctx.fillStyle = '#96c8ff';
        if (this.laneId === 0) {
            ctx.fillRect(this.x + 5, this.y + 35, this.width - 10, 10);
        } else if (this.laneId === 2) {
            ctx.fillRect(this.x + 5, this.y + 5, this.width - 10, 10);
        } else if (this.laneId === 1) {
            ctx.fillRect(this.x + 5, this.y + 5, 10, this.height - 10);
        } else if (this.laneId === 3) {
            ctx.fillRect(this.x + 35, this.y + 5, 10, this.height - 10);
        }
    }
}

// Store current cars
const carsInLanes = {
    0: [], 1: [], 2: [], 3: []
};

let lastTime = 0;

function drawBackground(ctx) {
    ctx.fillStyle = COLORS.bg;
    ctx.fillRect(0, 0, WIDTH, HEIGHT);

    // Roads
    ctx.fillStyle = COLORS.road;
    ctx.fillRect(CENTER_X - 100, 0, 200, HEIGHT);
    ctx.fillRect(0, CENTER_Y - 100, WIDTH, 200);
    ctx.fillRect(CENTER_X - 100, CENTER_Y - 100, 200, 200);

    // Road Lines
    ctx.fillStyle = COLORS.line;
    for (let y = 0; y < HEIGHT; y += 40) {
        if (y < CENTER_Y - 100 || y > CENTER_Y + 100) {
            ctx.fillRect(CENTER_X - 2, y, 4, 20);
        }
    }
    for (let x = 0; x < WIDTH; x += 40) {
        if (x < CENTER_X - 100 || x > CENTER_X + 100) {
            ctx.fillRect(x, CENTER_Y - 2, 20, 4);
        }
    }

    // Stop Lines
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(CENTER_X - 100, CENTER_Y - 100, 100, 8); // North
    ctx.fillRect(CENTER_X + 100, CENTER_Y - 100, 8, 100); // East
    ctx.fillRect(CENTER_X, CENTER_Y + 100, 100, 8); // South
    ctx.fillRect(CENTER_X - 100, CENTER_Y, 8, 100); // West
}

function drawSignalsAndInfo(ctx) {
    const signalCoords = {
        0: [CENTER_X - 130, CENTER_Y - 130],
        1: [CENTER_X + 130, CENTER_Y - 130],
        2: [CENTER_X + 130, CENTER_Y + 130],
        3: [CENTER_X - 130, CENTER_Y + 130]
    };

    ctx.font = 'bold 20px "Space Grotesk", sans-serif';

    for (let i = 0; i < 4; i++) {
        // Signal Box
        ctx.fillStyle = COLORS.black;
        const [sx, sy] = signalCoords[i];
        ctx.beginPath();
        ctx.roundRect(sx - 20, sy - 20, 40, 40, 10);
        ctx.fill();

        // Light
        const signal = window.laneStates[i].signal;
        ctx.fillStyle = signal === 'GREEN' ? COLORS.green : (signal === 'YELLOW' ? COLORS.yellow : COLORS.red);
        ctx.beginPath();
        ctx.arc(sx, sy, 12, 0, Math.PI * 2);
        ctx.fill();

        // Info Text
        ctx.fillStyle = '#ffffff';
        const text = `L${i+1} Target: ${window.laneStates[i].vehicle_count}`;
        if (i === 0) ctx.fillText(text, CENTER_X - 190, 30);
        if (i === 1) ctx.fillText(text, WIDTH - 160, CENTER_Y - 150);
        if (i === 2) ctx.fillText(text, CENTER_X + 50, HEIGHT - 30);
        if (i === 3) ctx.fillText(text, 20, CENTER_Y + 140);
    }
}

function updateSimulation(dt) {
    // 1. Sync car count with live density
    for (let i = 0; i < 4; i++) {
        const targetCount = window.laneStates[i].vehicle_count;
        const currentCount = carsInLanes[i].length;
        
        // Spawn cars if we have less than target (and delay spawn slightly)
        if (currentCount < targetCount && Math.random() < 0.05) {
            let canSpawn = true;
            for (let c of carsInLanes[i]) {
                if (i === 0 && c.y < 20) canSpawn = false;
                if (i === 1 && c.x > WIDTH - 80) canSpawn = false;
                if (i === 2 && c.y > HEIGHT - 80) canSpawn = false;
                if (i === 3 && c.x < 20) canSpawn = false;
            }
            if (canSpawn) carsInLanes[i].push(new Car(i));
        }
    }

    // 2. Move Cars
    for (let i = 0; i < 4; i++) {
        const signal = window.laneStates[i].signal;
        const stopConfig = lanesConfig[i];
        
        for (let idx = 0; idx < carsInLanes[i].length; idx++) {
            const c = carsInLanes[i][idx];
            c.stopped = false;

            // Stop Line Logic
            if (signal === 'RED' || signal === 'YELLOW') {
                let distToStop = 999;
                if (i === 0) distToStop = stopConfig.stopY - (c.y + c.height);
                if (i === 1) distToStop = c.x - stopConfig.stopX;
                if (i === 2) distToStop = c.y - stopConfig.stopY;
                if (i === 3) distToStop = stopConfig.stopX - (c.x + c.width);
                
                if (distToStop >= 0 && distToStop <= 15) {
                    c.stopped = true;
                }
            }

            // Collision Avoidance
            if (idx > 0) {
                const frontCar = carsInLanes[i][idx - 1];
                let distToFront = 999;
                if (i === 0) distToFront = frontCar.y - (c.y + c.height);
                if (i === 1) distToFront = c.x - (frontCar.x + frontCar.width);
                if (i === 2) distToFront = c.y - (frontCar.y + frontCar.height);
                if (i === 3) distToFront = frontCar.x - (c.x + c.width);
                
                if (distToFront < 15) {
                    c.stopped = true;
                }
            }

            if (!c.stopped) {
                c.x += c.dirX * c.speed;
                c.y += c.dirY * c.speed;
            }
        }
        
        // 3. Remove cars that left the screen
        carsInLanes[i] = carsInLanes[i].filter(c => 
            c.x >= -100 && c.x <= WIDTH + 100 && 
            c.y >= -100 && c.y <= HEIGHT + 100
        );

        // Optional: If we have MORE cars than the target (e.g. traffic cleared but the simulation is catching up),
        // we can let them naturally drive off, or remove them aggressively if far away.
    }
}

function render(time) {
    const dt = time - lastTime;
    lastTime = time;

    updateSimulation(dt);

    drawBackground(ctx);
    
    // Draw Cars
    for (let i = 0; i < 4; i++) {
        for (let c of carsInLanes[i]) {
            c.draw(ctx);
        }
    }
    
    drawSignalsAndInfo(ctx);

    // Only render if element is visible
    if (document.getElementById('view-simulation').classList.contains('active-view')) {
        // Optional: resize canvas to parent container dynamically
        const container = canvas.parentElement;
        const targetHeight = container.clientHeight - 40; // padding
        if (targetHeight > 0) {
            canvas.style.height = `${targetHeight}px`;
            canvas.style.width = 'auto'; // keep aspect ratio
        }
    }

    requestAnimationFrame(render);
}

// Start loop
requestAnimationFrame(render);
