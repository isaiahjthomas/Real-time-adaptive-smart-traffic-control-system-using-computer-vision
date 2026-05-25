import cv2
import tempfile
import numpy as np
import smtplib, ssl, os, time, json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime as dt
import asyncio
from typing import List
from pydantic import BaseModel

from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from traffic_controller import SmartTrafficController

# Load env variables
load_dotenv()

app = FastAPI(title="Metropulse AI Backend - 4 Lanes")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Controller Instance
controller = None
active_websockets = []

@app.post("/upload_lanes")
async def upload_lanes(files: List[UploadFile] = File(...)):
    global controller
    if len(files) != 4:
        raise HTTPException(status_code=400, detail="Must upload exactly 4 video files.")
        
    temp_paths = []
    for file in files:
        tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        tfile.write(await file.read())
        tfile.close()
        temp_paths.append(tfile.name)
        
    # Stop existing controller if any
    if controller:
        controller.stop()
        
    # Initialize and start new controller
    controller = SmartTrafficController(temp_paths)
    controller.start()
    
    return {"message": "4 lanes initialized and processing started."}

class OverrideRequest(BaseModel):
    lane_id: int

@app.post("/override_signal")
async def override_signal(req: OverrideRequest):
    global controller
    if not controller:
        raise HTTPException(status_code=400, detail="System not initialized.")
    controller.set_manual_override(req.lane_id)
    return {"status": "success", "message": f"Overridden lane to {req.lane_id}"}

def send_accident_email(lane_id: str):
    try:
        sender_email = "isaiahkallirikumvilla@gmail.com" 
        sender_password = "nxrg wxke xwya pfcu"   
        receiver_email = "isaiahjthomas007@gmail.com"
        
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = receiver_email
        msg['Subject'] = f"URGENT: Accident Report at Lane {lane_id} - Metropulse AI"
        
        body = f"Hello Admin,\n\nA user has manually reported a suspected accident at Lane {lane_id}.\n\nPlease review the live camera feeds immediately to verify and take appropriate action.\n\nRegards,\nMetropulse User System"
        msg.attach(MIMEText(body, 'plain'))
        
        print(f"\n[EMAIL SYSTEM] Sending email to {receiver_email}...")
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        
        print("[EMAIL SYSTEM] Email sent successfully!\n")
    except Exception as e:
        print(f"Failed to send email: {e}")

class AccidentReport(BaseModel):
    lane_id: str

@app.post("/report_accident")
async def report_accident(req: AccidentReport, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_accident_email, req.lane_id)
    return {"status": "success", "message": f"Accident report for Lane {req.lane_id} dispatched."}

@app.get("/debug")
def debug():
    global controller
    if not controller: return "No controller"
    # Need to make it JSON serializable, so remove stream_frame and latest_frame
    res = {}
    for i in range(4):
        state = controller.lane_states[i]
        res[i] = {
            "density": state["density"],
            "vehicle_count": state["vehicle_count"],
            "ambulance": state["ambulance"],
            "accident": state["accident"]
        }
    return res

async def generate_lane_frames(lane_id: int):
    global controller
    if not controller:
        # Yield a blank frame if controller not ready
        blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        _, buffer = cv2.imencode('.jpg', blank_frame)
        frame_bytes = buffer.tobytes()
        while not controller:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            await asyncio.sleep(0.1)

    while True:
        if controller and not controller.running:
            break
            
        lane_state = controller.lane_states[lane_id]
        frame = lane_state.get("stream_frame")
        
        if frame is not None:
            # Resize for smooth streaming and consistent grid UI
            frame = cv2.resize(frame, (640, 480))
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                       
        await asyncio.sleep(0.03)  # approx 30 fps

@app.get("/video_feed/{lane_id}")
async def video_feed(lane_id: int):
    if lane_id < 0 or lane_id > 3:
        raise HTTPException(status_code=400, detail="Lane ID must be between 0 and 3")
    return StreamingResponse(generate_lane_frames(lane_id), media_type="multipart/x-mixed-replace; boundary=frame")

async def broadcast_signals():
    global controller
    while True:
        if controller and controller.running:
            states = controller.get_signal_states()
            # Send to all websockets
            for ws in active_websockets:
                try:
                    await ws.send_json(states)
                except Exception as e:
                    pass
        await asyncio.sleep(1) # Broadcast every 1 second

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(broadcast_signals())

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_websockets.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        active_websockets.remove(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
