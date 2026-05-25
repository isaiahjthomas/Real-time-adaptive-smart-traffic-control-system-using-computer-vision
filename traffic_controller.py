import cv2
import threading
import time
from ultralytics import YOLO

class SmartTrafficController:
    def __init__(self, stream_sources):
        """
        Initializes the SmartTrafficController.
        :param stream_sources: List of 4 video source paths/indices.
        """
        if len(stream_sources) != 4:
            raise ValueError("Expected exactly 4 video streams (one per lane).")
            
        self.stream_sources = stream_sources
        
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        self.emergency_model = YOLO(os.path.join(base_dir, "emergency.pt"))
        self.accident_model = YOLO(os.path.join(base_dir, "best.pt"))
        self.inference_lock = threading.Lock()
        
        # State tracking for each lane
        self.lane_states = {
            i: {
                "density": 0.0,
                "vehicle_count": 0,
                "ambulance": False,
                "accident": False,
                "latest_frame": None,
                "stream_frame": None
            } for i in range(4)
        }
        
        self.threads = []
        self.running = False
        
        # Traffic signal cycle state
        self.active_lane = 0
        self.signal_phase = "GREEN"
        self.phase_time_remaining = 30.0
        self.cycle_thread = None
        
        # Manual Override
        self.manual_override_active = False
        self.manual_override_lane = None

    def set_manual_override(self, lane_id: int):
        if lane_id == -1:
            self.manual_override_active = False
            self.manual_override_lane = None
            self.signal_phase = "RED" # Force cycle recalculation
            self.phase_time_remaining = 2.0
        elif 0 <= lane_id <= 3:
            self.manual_override_active = True
            self.manual_override_lane = lane_id
            self.active_lane = lane_id
            self.signal_phase = "GREEN"
            self.phase_time_remaining = 99.0
        
    def _process_stream(self, lane_id, source):
        """
        Worker function for each thread to process a specific video stream.
        """
        cap = cv2.VideoCapture(source)
        
        while self.running and cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                # If stream ends, loop it (useful for testing with video files)
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
                
            frame_area = frame.shape[0] * frame.shape[1]
            
            # Thread-safe inference
            with self.inference_lock:
                em_results = self.emergency_model(frame, verbose=False, conf=0.4)
                acc_results = self.accident_model(frame, verbose=False, conf=0.4)
            
            # Draw bounding boxes
            plotted_frame = acc_results[0].plot()
            plotted_frame = em_results[0].plot(img=plotted_frame)
            
            ambulance_detected = False
            vehicle_count = 0
            
            # Emergency model classes: {0: 'Ambulance', 1: 'Fire_Truck', 2: 'Police', 3: 'Vehicle'}
            if em_results[0].boxes is not None:
                for box in em_results[0].boxes:
                    cls_id = int(box.cls.item())
                    if cls_id in [0, 1, 2]: # Treat any emergency vehicle as priority
                        ambulance_detected = True
                    # Count all detected bounding boxes as vehicles for density
                    vehicle_count += 1
                
            accident_detected = False
            # Accident model classes: {0: 'Accident'}
            if acc_results[0].boxes is not None:
                for box in acc_results[0].boxes:
                    if box.conf.item() > 0.6:
                        accident_detected = True
                    
            # Calculate density (vehicle count / frame area)
            density = vehicle_count / frame_area if frame_area > 0 else 0
            
            # Update lane state safely
            self.lane_states[lane_id]["vehicle_count"] = vehicle_count
            self.lane_states[lane_id]["density"] = density
            self.lane_states[lane_id]["ambulance"] = ambulance_detected
            self.lane_states[lane_id]["accident"] = accident_detected
            self.lane_states[lane_id]["stream_frame"] = plotted_frame
            
            # Save frame temporarily if accident is detected to trigger the alert screenshot later
            if accident_detected:
                self.lane_states[lane_id]["latest_frame"] = frame.copy()
            else:
                self.lane_states[lane_id]["latest_frame"] = None
                
            # Small sleep to yield to other threads and not max out CPU on video files
            time.sleep(0.03) 
            
        cap.release()

    def _run_signal_cycle(self):
        """Background thread managing the real-time round-robin signal phases."""
        time.sleep(2) # Initial warmup
        while self.running:
            if self.manual_override_active:
                self.active_lane = self.manual_override_lane
                self.signal_phase = "GREEN"
                self.phase_time_remaining = 99.0
                time.sleep(1)
                continue
                
            # Check for ambulance override
            ambulance_lane = None
            for i in range(4):
                if self.lane_states[i]["ambulance"]:
                    ambulance_lane = i
                    break
            
            if ambulance_lane is not None:
                # Pause the normal cycle when an ambulance is present
                time.sleep(1)
                continue
                
            # Decrease the active phase timer
            self.phase_time_remaining -= 1
            
            if self.phase_time_remaining <= 0:
                if self.signal_phase == "GREEN":
                    self.signal_phase = "YELLOW"
                    self.phase_time_remaining = 3.0 # 3 seconds of yellow
                elif self.signal_phase == "YELLOW":
                    self.signal_phase = "RED"
                    self.phase_time_remaining = 2.0 # 2 seconds of all-red clearance
                elif self.signal_phase == "RED":
                    # Transition to the lane with the highest traffic density
                    max_count = -1
                    next_lane = (self.active_lane + 1) % 4
                    
                    # Find lane with highest vehicle count (excluding current active_lane)
                    for i in range(4):
                        if i == self.active_lane: continue
                        if self.lane_states[i]["vehicle_count"] > max_count:
                            max_count = self.lane_states[i]["vehicle_count"]
                            next_lane = i
                            
                    # If all others have 0 vehicles, fallback to simple round robin
                    if max_count <= 0:
                        next_lane = (self.active_lane + 1) % 4
                        
                    self.active_lane = next_lane
                    self.signal_phase = "GREEN"
                    
                    # Calculate new dynamic green time based on density/count
                    # Higher traffic density -> higher green signal timing
                    v_count = self.lane_states[self.active_lane]["vehicle_count"]
                    self.phase_time_remaining = 10.0 + (v_count * 3.0) # Base 10s + 3s per vehicle
            
            time.sleep(1)

    def start(self):
        """Starts processing the 4 video streams in parallel threads."""
        self.running = True
        for i, source in enumerate(self.stream_sources):
            t = threading.Thread(target=self._process_stream, args=(i, source), daemon=True)
            self.threads.append(t)
            t.start()
            
        self.cycle_thread = threading.Thread(target=self._run_signal_cycle, daemon=True)
        self.cycle_thread.start()

    def stop(self):
        """Stops all stream processing threads."""
        self.running = False
        for t in self.threads:
            t.join()
        if self.cycle_thread:
            self.cycle_thread.join()

    def get_signal_states(self):
        """
        Computes the current signal states based on the real-time lane states and cycle.
        Returns a dictionary mapping lane_id to its signal state.
        """
        states = {}
        
        # 1. Check if ANY lane has an ambulance
        ambulance_lane = None
        for i in range(4):
            if self.lane_states[i]["ambulance"]:
                ambulance_lane = i
                break # Prioritize the first lane found with an ambulance
                
        # 2. Compute states for all lanes
        for i in range(4):
            state = self.lane_states[i]
            lane_result = {
                "signal": "RED",
                "time": 0,
                "alert": None,
                "vehicle_count": state["vehicle_count"],
                "density": state["density"]
            }
            
            if state["accident"]:
                # Attach the accident alert (does NOT stop the cycle as per user request)
                lane_result["alert"] = "ACCIDENT"
                
                # Trigger alert with screenshot
                if state["latest_frame"] is not None:
                    timestamp = time.strftime("%Y%m%d-%H%M%S")
                    filename = f"alert_lane_{i}_accident_{timestamp}.jpg"
                    cv2.imwrite(filename, state["latest_frame"])
                    print(f"[ALERT] Accident detected on Lane {i}! Screenshot saved to {filename}")
                    # Clear the frame so we don't save it repeatedly
                    self.lane_states[i]["latest_frame"] = None 
                    
            if ambulance_lane is not None:
                # Emergency override mode
                if i == ambulance_lane:
                    lane_result["signal"] = "GREEN"
                    lane_result["alert"] = "AMBULANCE"
                    lane_result["time"] = 99 # Show max time during override
                else:
                    lane_result["signal"] = "RED"
                    lane_result["time"] = 0
            else:
                # Normal cycle operation
                if i == self.active_lane:
                    lane_result["signal"] = self.signal_phase
                    lane_result["time"] = max(0, int(self.phase_time_remaining))
                else:
                    lane_result["signal"] = "RED"
                    lane_result["time"] = 0
                
            states[i] = lane_result
            
        return states

# =====================================================================
# Example usage:
# =====================================================================
if __name__ == "__main__":
    # Mock video sources (could be RTSP streams, webcam indices, or file paths)
    sources = ["video1.mp4", "video2.mp4", "video3.mp4", "video4.mp4"]
    
    controller = SmartTrafficController(sources)
    print("Starting Smart Traffic Controller...")
    # controller.start()
    
    # try:
    #     while True:
    #         states = controller.get_signal_states()
    #         print(states)
    #         time.sleep(1)
    # except KeyboardInterrupt:
    #     controller.stop()
    #     print("Stopped.")
