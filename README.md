# 🚦 Intelligent Traffic Incident Detection & Signal Optimization Platform

An AI-powered, real-time traffic monitoring and junction control system. This platform uses custom-trained YOLO object detection models to identify emergency vehicles (ambulances, fire trucks, police) and traffic accidents, facilitating automated high-priority lane clearance and instant SMTP email alerts.

The project features **two core components**:
1. **📊 Streamlit Video Analytics Dashboard**: A standalone desktop dashboard for video/webcam ingestion, real-time bounding box visualization, collision sirens, and manual/automatic email alerting.
2. **🌐 Metropulse AI (4-Lane Real-Time Simulator)**: An advanced, full-stack network platform composed of a **FastAPI backend** running a multi-threaded **Smart Traffic Controller** (WebSocket broadcaster, dynamic density-based signal cycle adjustments, emergency vehicle overrides) and an interactive **Vite JS/Vanilla HTML5 Frontend** junction map.

---

## ⚡ System Architecture

Below is the design flow showing how video streams from 4 lanes are processed simultaneously, routed through the deep learning detection models, and used to optimize signal timings in real time:

```mermaid
graph TD
    %% Input Sources
    subgraph Video Feeds (4 Lanes)
        L0[Lane 0 Stream]
        L1[Lane 1 Stream]
        L2[Lane 2 Stream]
        L3[Lane 3 Stream]
    end

    %% Multi-threaded Controller
    subgraph SmartTrafficController (Multi-Threaded)
        TC[Smart Traffic Controller Core]
        T0[Thread 0]
        T1[Thread 1]
        T2[Thread 2]
        T3[Thread 3]
        
        %% Model Inference Lock
        ILock[Inference Lock]
        
        %% YOLO Models
        subgraph YOLO Object Detection
            M1[Emergency Vehicle Model<br>emergency.pt]
            M2[Accident Detection Model<br>best.pt]
        end
    end

    %% Routing Feeds to Threads
    L0 --> T0
    L1 --> T1
    L2 --> T2
    L3 --> T3

    T0 & T1 & T2 & T3 --> ILock
    ILock --> M1 & M2
    
    %% Output telemetry
    M1 & M2 --> StateUpdate[Update Lane States:<br>- Vehicle Count / Density<br>- Emergency Vehicle flag<br>- Accident alert flag<br>- Bounding Box Frames]

    %% Application Outputs
    StateUpdate --> FastAPI[FastAPI Backend Server<br>:8000]
    StateUpdate --> Streamlit[Streamlit standalone App<br>:8501]
    
    %% FastAPI Broadcasts
    FastAPI -->|WebSocket Broadcast| WebUI[Vite JS Frontend Command Center]
    FastAPI -->|Streaming Responses| WebUI
    FastAPI -->|SMTP SSL/TLS| Email[Emergency Services Notification]
    
    %% Streamlit Alert
    Streamlit -->|Pygame Mixer| Speaker[Physical Siren Siren.wav]
    Streamlit -->|SMTP| Email
```

---

## ✨ Features

### 🚑 Emergency Vehicle Prioritization
* **Auto-Override Detection**: Continuous tracking of ambulances, fire trucks, and police cruisers.
* **Green Light Lock**: When an emergency vehicle is detected on a red-light lane, the system halts the current round-robin cycle, automatically switches the target lane to **GREEN**, and holds it until the emergency vehicle safely passes.

### 🚨 AI-Powered Accident & Collision Detection
* **Visual Annotations**: Precise bounding boxes marking collisions.
* **SMTP Email Notifications**: When a collision is identified, the system automatically takes a snapshot of the frame, packages it into an email with the corresponding lane ID, and sends it to emergency dispatchers (with a built-in 5-minute cooldown to prevent spam).
* **Audio Warning**: Triggers a loud physical alert siren (`alarm.wav`) on the controller's console.

### 🚦 Density-Based Dynamic Signal Timings
* **Vehicle Density Tracking**: Evaluates the ratio of vehicles to total screen area in real time across all lanes.
* **Smart Round-Robin Allocation**: Rather than switching to static timers, the system shifts green lights dynamically to lanes with higher vehicle counts.
* **Flexible Durations**: Calculates dynamic green light time: `Base 10s + 3s per detected vehicle`.

### 🖥️ Full-Stack Command Center (Metropulse AI)
* **Real-time Video Feeds**: Multiplexed MJPEG stream frames served over HTTP.
* **WebSocket Synced State**: Real-time broadcast of vehicle counts, traffic light signals, and active alerts to the frontend.
* **Manual Override Switches**: Allows traffic operators to manually force any lane to GREEN.
* **User-Side Emergency Reporting**: A secondary interface for citizens to report traffic accidents which triggers background tasks to alert supervisors.

---

## 🤖 Deep Learning Models

### 1. Emergency Vehicle Detection Model (`emergency.pt`)
* **Framework**: YOLOv12
* **Classes**: `Ambulance`, `Fire Truck`, `Police`, `Vehicle`
* **Dataset Source**: Indian Emergency Vehicles (Roboflow CC BY 4.0)
* **Accuracy Details**: Optimized to run with standard inference confidence (`>= 0.40`) to prioritize rapid response detection.

### 2. Accident Detection Model (`best.pt`)
* **Framework**: Custom YOLO Custom Classifier
* **Purpose**: Detect rear-end collisions, multi-vehicle crashes, and roadway blockages.
* **Trigger Threshold**: Filtered at `> 0.60` confidence to avoid false positives from normal bumper-to-bumper congestion.

---

## 📂 Project Structure

```
├── app.py                          # Standalone Streamlit dashboard
├── accident_detection.ipynb        # Standalone Jupyter testing notebook
├── best.pt                         # Trained accident detection weights
├── emergency.pt                    # Trained emergency vehicle weights
├── requirements.txt                # Main Python dependencies
├── alarm.wav                       # Alarm siren audio file
│
├── backend/                        # FastAPI Simulation backend
│   ├── main.py                     # API router, WebSocket connections, SMTP emails
│   ├── traffic_controller.py       # Multi-threaded SmartTrafficController class
│   └── .env.example                # Template for server environment variables
│
├── frontend/                       # Metropulse JS Visualizer
│   ├── index.html                  # Operator Login page
│   ├── user_dashboard.html         # User Emergency Reporting portal
│   ├── style.css                   # Responsive Vanilla CSS styling
│   ├── main.js                     # Live WebSockets, Streams & signal status handler
│   ├── simulation.js               # Canvas/SVG 4-Lane Junction Visualizer
│   └── package.json                # Dev dependencies (Vite)
│
├── Model Results and Details/      # Training stats, charts, matrices, configuration
│   ├── train.py                    # Training initialization scripts
│   ├── Accident model results/     # Confusion matrices, F1 curve, CSV logs for best.pt
│   └── Vehicle Classification/     # Training graphs and CSV logs for emergency.pt
│
├── Testing Videos/                 # Ingestion test clips (accidents, ambulances)
└── runs/                           # Local YOLO inference session outputs
```

---

## 🚀 Installation & Configuration

### Prerequisites
* **Python**: `3.8` - `3.11`
* **Node.js & npm**: Recommended for running the Vite dev server for the frontend.
* **CUDA Hardware**: NVIDIA GPU with CUDA Toolkit installed (strongly recommended for real-time parallel multi-stream inference).

### Step 1: Clone and Set Up Workspace
```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### Step 2: Install Python Dependencies
Create a virtual environment and install the required modules:
```bash
# Create environment
python -m venv venv

# Activate on Windows (cmd/powershell):
.\venv\Scripts\activate

# Install libraries
pip install -r requirements.txt
```

### Step 3: Configure Email SMTP Credentials
Copy the example environment file inside the `backend` folder:
```bash
cp backend/.env.example backend/.env
```
Open `backend/.env` (and set your Windows/Linux shell variables for Streamlit) and define the following details:
```env
SENDER_EMAIL=your_email@gmail.com
SENDER_PASSWORD=your_app_password
RECEIVER_EMAIL=alert_recipient@gmail.com
```
*Note: For Gmail accounts, configure an **[App Password](https://myaccount.google.com/apppasswords)** rather than your core security password.*

### Step 4: Install Frontend Dev Server
Navigate to the `frontend` folder and install Vite:
```bash
cd frontend
npm install
```

---

## 📖 Usage Guide

### Mode A: Standalone Streamlit Dashboard (Upload & Test)
Best for basic model demonstrations, analyzing custom video clips, and verifying audio sirens/SMTP alerts.

1. Ensure your terminal is in the root directory.
2. Load environment variables:
   ```powershell
   # Windows PowerShell
   $env:SENDER_EMAIL = "your_email@gmail.com"
   $env:SENDER_PASSWORD = "your_app_password"
   $env:RECEIVER_EMAIL = "alert_recipient@gmail.com"
   ```
3. Run the dashboard:
   ```bash
   streamlit run app.py
   ```
4. Access `http://localhost:8501`. Upload any MP4/WebM video from the `Testing Videos` directory, set confidence filters, and preview live detections.

---

### Mode B: Metropulse AI 4-Lane Real-time Simulator (Full-Stack)
Best for testing multi-threaded stream synchronization, real-time signal switches, dynamic green timer calculation, and operator remote controls.

#### 1. Start the FastAPI Backend
```bash
cd backend
# Make sure your venv is active
python main.py
```
The server will boot up at `http://localhost:8000`.

#### 2. Start the Vite Frontend Server
Open a new terminal window, navigate to the frontend directory, and run:
```bash
cd frontend
npm run dev
```
Open the provided Vite address (usually `http://localhost:5173`) in your browser.

#### 3. Operating the Simulation
* **Authenticate**: Login with any mock credentials (e.g., admin credentials).
* **Ingest Streams**: Click **Upload Lanes** in the control panel and select **4 MP4 files** (e.g. from `Testing Videos`).
* **Monitor**: View the live, resized 4-camera feeds. Watch the dynamic signal timers update based on vehicle density.
* **Emergency Override**: Detect an ambulance or click **Override Signal** on any lane to immediately force the junction flow.
* **Citizen Portal**: Access `user_dashboard.html` directly in the browser to manually report accidents on specific lanes and send background dispatch emails.

---

## 📊 Model Performance Evaluation

Training artifacts and detailed evaluations can be found inside the [Model Results and Details](file:///c:/Users/MERIN/Desktop/miniproject/Intellignet-Traffic-Incident-Detection-main/Intellignet-Traffic-Incident-Detection-main/Model%20Results%20and%20Details/) directory.
* **Accuracy Logs**: `results.csv` includes F1-score progression, Precision, Recall, and mAP@50 metrics.
* **Visual Proofs**: Look at confusion matrices and Precision-Recall curves indicating robust detection under Indian traffic road variables and night visibility.

---

## 🎯 Future Enhancements
* **Edge Deployment**: Integration with physical Raspberry Pi / NVIDIA Jetson camera nodes.
* **SMS Alert Gateways**: Twilio integration for automated cellular texts.
* **Congestion Forecasting**: Long-Short Term Memory (LSTM) models predicting peak junction choke times.
* **Database Logs**: Persistent SQLite/PostgreSQL ledger tracking accident history and daily vehicle counts.

## 📄 License
* Custom datasets and model weights (`emergency.pt`, `best.pt`) are distributed under educational terms.
* Project code is free for commercial and academic applications.
