#!/usr/bin/env python3
"""
AxiomXR - Pure Python VR/AR Runtime
Main entry point for the VR/AR system
"""

import sys
import time
from core.engine import VREngine
from core.display import DisplayManager
from core.sensors import SensorManager
from core.network import NetworkManager

class AxiomXR:
    def __init__(self):
        self.engine = VREngine()
        self.display_manager = DisplayManager()
        self.sensor_manager = SensorManager()
        self.network_manager = NetworkManager()
        self.running = False
        
    def initialize(self):
        """Initialize all VR/AR systems"""
        print("Initializing AxiomXR Runtime...")
        
        # Initialize core systems
        self.engine.initialize()
        self.display_manager.initialize()
        self.sensor_manager.initialize()
        self.network_manager.initialize()
        
        print("AxiomXR Runtime initialized successfully!")
        return True
        
    def run(self):
        """Main runtime loop"""
        if not self.initialize():
            return False
            
        self.running = True
        frame_count = 0
        start_time = time.time()
        
        try:
            while self.running:
                frame_start = time.time()
                
                # Update sensors and tracking
                self.sensor_manager.update()
                
                # Update engine state
                self.engine.update(frame_start)
                
                # Render frame
                self.engine.render()
                
                # Display to HMD
                self.display_manager.present_frame(self.engine.get_frame_data())
                
                # Network updates
                self.network_manager.update()
                
                frame_count += 1
                
                # Maintain 90Hz target
                frame_time = time.time() - frame_start
                target_frame_time = 1.0 / 90.0
                if frame_time < target_frame_time:
                    time.sleep(target_frame_time - frame_time)
                    
        except KeyboardInterrupt:
            print("\nShutting down AxiomXR...")
        finally:
            self.shutdown()
            
    def shutdown(self):
        """Clean shutdown of all systems"""
        self.running = False
        self.network_manager.shutdown()
        self.sensor_manager.shutdown()
        self.display_manager.shutdown()
        self.engine.shutdown()
        print("AxiomXR shutdown complete.")

def main():
    """Main entry point"""
    print("AxiomXR - Pure Python VR/AR Runtime")
    print("=====================================")
    
    runtime = AxiomXR()
    runtime.run()

if __name__ == "__main__":
    main()