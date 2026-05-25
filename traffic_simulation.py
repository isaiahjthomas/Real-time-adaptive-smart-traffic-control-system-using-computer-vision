import pygame
import random
import time

# Initialize pygame
pygame.init()

# Display Configuration
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Smart Traffic Intersection Simulation (Density-Based)")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (80, 80, 80)
DARK_GRAY = (40, 40, 40)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
RED = (255, 0, 0)
ROAD_COLOR = (60, 60, 60)
LINE_COLOR = (200, 200, 200)

CAR_COLORS = [
    (200, 50, 50), (50, 200, 50), (50, 50, 200),
    (200, 200, 50), (200, 50, 200), (50, 200, 200),
    (255, 165, 0), (255, 105, 180)
]

# Fonts
font = pygame.font.SysFont("segoeui", 20, bold=True)
large_font = pygame.font.SysFont("segoeui", 28, bold=True)

# Lane Configurations
# 0: North (moving down)
# 1: East (moving left)
# 2: South (moving up)
# 3: West (moving right)
LANE_WIDTH = 80
CENTER_X, CENTER_Y = WIDTH // 2, HEIGHT // 2

lanes = {
    0: {
        "start": (CENTER_X - LANE_WIDTH//2, -50),
        "dir": (0, 1),
        "stop_line_y": CENTER_Y - 100,
        "cars": [], "density": 0, "signal": "RED"
    },
    1: {
        "start": (WIDTH + 50, CENTER_Y - LANE_WIDTH//2),
        "dir": (-1, 0),
        "stop_line_x": CENTER_X + 100,
        "cars": [], "density": 0, "signal": "RED"
    },
    2: {
        "start": (CENTER_X + 10, HEIGHT + 50),
        "dir": (0, -1),
        "stop_line_y": CENTER_Y + 100,
        "cars": [], "density": 0, "signal": "RED"
    },
    3: {
        "start": (-50, CENTER_Y + 10),
        "dir": (1, 0),
        "stop_line_x": CENTER_X - 100,
        "cars": [], "density": 0, "signal": "RED"
    }
}

class Car:
    def __init__(self, lane_id):
        self.lane_id = lane_id
        self.x, self.y = lanes[lane_id]["start"]
        self.dir = lanes[lane_id]["dir"]
        self.color = random.choice(CAR_COLORS)
        self.speed = random.uniform(2.0, 3.5)
        self.stopped = False
        self.width = 30
        self.height = 50
        
        # Adjust car dimensions based on direction
        if lane_id in [1, 3]:
            self.width, self.height = 50, 30

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, (self.x, self.y, self.width, self.height), border_radius=5)
        # Draw a small windshield
        if self.lane_id == 0:
            pygame.draw.rect(surface, (150, 200, 255), (self.x + 5, self.y + 35, self.width - 10, 10))
        elif self.lane_id == 2:
            pygame.draw.rect(surface, (150, 200, 255), (self.x + 5, self.y + 5, self.width - 10, 10))
        elif self.lane_id == 1:
            pygame.draw.rect(surface, (150, 200, 255), (self.x + 5, self.y + 5, 10, self.height - 10))
        elif self.lane_id == 3:
            pygame.draw.rect(surface, (150, 200, 255), (self.x + 35, self.y + 5, 10, self.height - 10))

# Traffic Controller State
active_lane = 0
lanes[active_lane]["signal"] = "GREEN"
phase = "GREEN"
signal_timer = 8.0  # Initial green time
last_switch_time = time.time()

# Main Loop
clock = pygame.time.Clock()
running = True

def draw_background():
    screen.fill(DARK_GRAY)
    
    # Draw Roads
    pygame.draw.rect(screen, ROAD_COLOR, (CENTER_X - 100, 0, 200, HEIGHT))
    pygame.draw.rect(screen, ROAD_COLOR, (0, CENTER_Y - 100, WIDTH, 200))
    pygame.draw.rect(screen, ROAD_COLOR, (CENTER_X - 100, CENTER_Y - 100, 200, 200))

    # Road Lines (Dashed)
    for y in range(0, HEIGHT, 40):
        if y < CENTER_Y - 100 or y > CENTER_Y + 100:
            pygame.draw.rect(screen, LINE_COLOR, (CENTER_X - 2, y, 4, 20))
            
    for x in range(0, WIDTH, 40):
        if x < CENTER_X - 100 or x > CENTER_X + 100:
            pygame.draw.rect(screen, LINE_COLOR, (x, CENTER_Y - 2, 20, 4))

    # Stop Lines
    pygame.draw.rect(screen, WHITE, (CENTER_X - 100, CENTER_Y - 100, 100, 8)) # North
    pygame.draw.rect(screen, WHITE, (CENTER_X + 100, CENTER_Y - 100, 8, 100)) # East
    pygame.draw.rect(screen, WHITE, (CENTER_X, CENTER_Y + 100, 100, 8))       # South
    pygame.draw.rect(screen, WHITE, (CENTER_X - 100, CENTER_Y, 8, 100))       # West

def draw_signals_and_ui(elapsed):
    # Signal positions
    signal_coords = {
        0: (CENTER_X - 130, CENTER_Y - 130),
        1: (CENTER_X + 130, CENTER_Y - 130),
        2: (CENTER_X + 130, CENTER_Y + 130),
        3: (CENTER_X - 130, CENTER_Y + 130)
    }
    
    for i in range(4):
        # Draw traffic light box
        pygame.draw.rect(screen, BLACK, (signal_coords[i][0]-20, signal_coords[i][1]-20, 40, 40), border_radius=10)
        
        color = RED
        if lanes[i]["signal"] == "GREEN": color = GREEN
        if lanes[i]["signal"] == "YELLOW": color = YELLOW
        
        pygame.draw.circle(screen, color, signal_coords[i], 12)
        
        # Density texts
        txt = font.render(f"Lane {i} Density: {lanes[i]['density']}", True, WHITE)
        if i == 0: screen.blit(txt, (CENTER_X - 180, 20))
        if i == 1: screen.blit(txt, (WIDTH - 180, CENTER_Y - 150))
        if i == 2: screen.blit(txt, (CENTER_X + 60, HEIGHT - 40))
        if i == 3: screen.blit(txt, (20, CENTER_Y + 130))

    # Header Panel
    pygame.draw.rect(screen, (30, 30, 30), (0, 0, WIDTH, 60))
    
    time_left = max(0, signal_timer - elapsed)
    info_txt = large_font.render(f"Active Phase: {phase} | Time Left: {time_left:.1f}s | Active Lane: {active_lane}", True, GREEN if phase == "GREEN" else YELLOW if phase == "YELLOW" else RED)
    screen.blit(info_txt, (20, 10))

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 1. Spawn Cars
    for i in range(4):
        # Variable spawn rates to create density differences
        spawn_rates = {0: 0.02, 1: 0.005, 2: 0.015, 3: 0.008}
        
        if random.random() < spawn_rates[i]:
            can_spawn = True
            for c in lanes[i]["cars"]:
                # Prevent overlapping at spawn
                if i == 0 and c.y < 20: can_spawn = False
                elif i == 1 and c.x > WIDTH - 80: can_spawn = False
                elif i == 2 and c.y > HEIGHT - 80: can_spawn = False
                elif i == 3 and c.x < 20: can_spawn = False
            
            if can_spawn:
                lanes[i]["cars"].append(Car(i))

    # 2. Update Densities
    for i in range(4):
        count = 0
        for c in lanes[i]["cars"]:
            # Count cars behind the stop line
            if i == 0 and c.y < lanes[i]["stop_line_y"]: count += 1
            if i == 1 and c.x > lanes[i]["stop_line_x"]: count += 1
            if i == 2 and c.y > lanes[i]["stop_line_y"]: count += 1
            if i == 3 and c.x < lanes[i]["stop_line_x"]: count += 1
        lanes[i]["density"] = count

    # 3. Traffic Light Controller Logic
    current_time = time.time()
    elapsed = current_time - last_switch_time
    
    if phase == "GREEN" and elapsed > signal_timer:
        lanes[active_lane]["signal"] = "YELLOW"
        phase = "YELLOW"
        signal_timer = 3.0 # Yellow time
        last_switch_time = current_time
        
    elif phase == "YELLOW" and elapsed > signal_timer:
        lanes[active_lane]["signal"] = "RED"
        phase = "RED"
        signal_timer = 2.0 # All-red clearance time
        last_switch_time = current_time
        
    elif phase == "RED" and elapsed > signal_timer:
        # Dynamic switching based on highest density
        max_density = -1
        next_lane = (active_lane + 1) % 4
        
        for i in range(4):
            if i == active_lane: continue
            if lanes[i]["density"] > max_density:
                max_density = lanes[i]["density"]
                next_lane = i
                
        # Fallback to round robin if all are empty
        if max_density <= 0:
            next_lane = (active_lane + 1) % 4
            
        active_lane = next_lane
        lanes[active_lane]["signal"] = "GREEN"
        phase = "GREEN"
        
        # Calculate dynamic green time based on density
        # Base 5 seconds + 2 seconds per vehicle waiting
        signal_timer = min(25.0, max(5.0, max_density * 2.0))
        last_switch_time = current_time

    # 4. Update Car Positions
    for i in range(4):
        for idx, c in enumerate(lanes[i]["cars"]):
            c.stopped = False
            
            # Check Stop line logic
            if lanes[i]["signal"] in ["RED", "YELLOW"]:
                dist_to_stop = 999
                if i == 0: dist_to_stop = lanes[i]["stop_line_y"] - (c.y + c.height)
                if i == 1: dist_to_stop = c.x - lanes[i]["stop_line_x"]
                if i == 2: dist_to_stop = c.y - lanes[i]["stop_line_y"]
                if i == 3: dist_to_stop = lanes[i]["stop_line_x"] - (c.x + c.width)
                
                # Stop if approaching the stop line and signal is not green
                if 0 <= dist_to_stop <= 15:
                    c.stopped = True

            # Collision Avoidance (Stop if car in front is too close)
            if idx > 0:
                front_car = lanes[i]["cars"][idx-1]
                dist_to_front = 999
                if i == 0: dist_to_front = front_car.y - (c.y + c.height)
                if i == 1: dist_to_front = c.x - (front_car.x + front_car.width)
                if i == 2: dist_to_front = c.y - (front_car.y + front_car.height)
                if i == 3: dist_to_front = front_car.x - (c.x + c.width)
                
                if dist_to_front < 15:
                    c.stopped = True

            if not c.stopped:
                c.x += c.dir[0] * c.speed
                c.y += c.dir[1] * c.speed
                
        # Remove cars that exited the map
        lanes[i]["cars"] = [c for c in lanes[i]["cars"] if -100 <= c.x <= WIDTH + 100 and -100 <= c.y <= HEIGHT + 100]

    # 5. Render
    draw_background()
    
    for i in range(4):
        for c in lanes[i]["cars"]:
            c.draw(screen)
            
    draw_signals_and_ui(elapsed)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
