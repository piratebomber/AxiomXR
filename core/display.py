"""
Display management system for VR/AR
Handles window creation, frame presentation, and cross-platform display
"""

import sys
import time
from core.platform.window import WindowManager
from core.memory import SharedMemoryManager

class DisplayManager:
    """Main display management system"""
    
    def __init__(self):
        self.window_manager = WindowManager()
        self.shared_memory = SharedMemoryManager()
        self.is_initialized = False
        
        # Display properties
        self.eye_width = 1080
        self.eye_height = 1200
        self.refresh_rate = 90  # Hz
        self.vsync_enabled = True
        
        # Frame timing
        self.frame_time_target = 1.0 / self.refresh_rate
        self.last_present_time = 0.0
        
        # Performance metrics
        self.frames_presented = 0
        self.dropped_frames = 0
        
    def initialize(self):
        """Initialize display systems"""
        print("Initializing display systems...")
        
        # Initialize window manager
        if not self.window_manager.initialize():
            print("Failed to initialize window manager")
            return False
            
        # Create main display window
        window_width = self.eye_width * 2  # Side-by-side stereo
        window_height = self.eye_height
        
        if not self.window_manager.create_window(window_width, window_height, "AxiomXR"):
            print("Failed to create display window")
            return False
            
        # Initialize shared memory for frame data
        frame_size = window_width * window_height * 4  # RGBA
        self.shared_memory.initialize("axiomxr_frames", frame_size)
        
        self.is_initialized = True
        print("Display systems initialized")
        return True
        
    def present_frame(self, frame_data):
        """Present stereo frame to display"""
        if not self.is_initialized or not frame_data:
            return False
            
        current_time = time.time()
        
        # Check frame timing
        time_since_last = current_time - self.last_present_time
        if time_since_last < self.frame_time_target and self.vsync_enabled:
            # Wait for vsync
            sleep_time = self.frame_time_target - time_since_last
            time.sleep(sleep_time)
            current_time = time.time()
            
        # Combine stereo frames side-by-side
        combined_frame = self._combine_stereo_frames(
            frame_data.get('left_eye'),
            frame_data.get('right_eye')
        )
        
        # Present to window
        if self.window_manager.present_frame(combined_frame):
            self.frames_presented += 1
            self.last_present_time = current_time
            
            # Update shared memory for external access
            self.shared_memory.write_frame_data(combined_frame)
            
            return True
        else:
            self.dropped_frames += 1
            return False
            
    def _combine_stereo_frames(self, left_frame, right_frame):
        """Combine left and right eye frames into side-by-side format"""
        if not left_frame or not right_frame:
            return None
            
        combined_width = self.eye_width * 2
        combined_height = self.eye_height
        
        # Create combined frame buffer
        combined_frame = [[(0, 0, 0, 255) for _ in range(combined_width)] for _ in range(combined_height)]
        
        # Copy left eye to left half
        for y in range(self.eye_height):
            for x in range(self.eye_width):
                if hasattr(left_frame, 'color_buffer'):
                    combined_frame[y][x] = left_frame.color_buffer[y][x]
                    
        # Copy right eye to right half
        for y in range(self.eye_height):
            for x in range(self.eye_width):
                if hasattr(right_frame, 'color_buffer'):
                    combined_frame[y][x + self.eye_width] = right_frame.color_buffer[y][x]
                    
        return combined_frame
        
    def get_display_info(self):
        """Get display information"""
        return {
            'eye_resolution': (self.eye_width, self.eye_height),
            'combined_resolution': (self.eye_width * 2, self.eye_height),
            'refresh_rate': self.refresh_rate,
            'frames_presented': self.frames_presented,
            'dropped_frames': self.dropped_frames,
            'vsync_enabled': self.vsync_enabled
        }
        
    def set_display_mode(self, width, height, refresh_rate):
        """Set display mode"""
        self.eye_width = width
        self.eye_height = height
        self.refresh_rate = refresh_rate
        self.frame_time_target = 1.0 / refresh_rate
        
        # Recreate window with new dimensions
        if self.is_initialized:
            self.window_manager.resize_window(width * 2, height)
            
    def enable_vsync(self, enabled):
        """Enable or disable vsync"""
        self.vsync_enabled = enabled
        self.window_manager.set_vsync(enabled)
        
    def shutdown(self):
        """Shutdown display systems"""
        if self.is_initialized:
            self.shared_memory.shutdown()
            self.window_manager.shutdown()
            self.is_initialized = False
            print("Display systems shutdown")

class FrameBuffer:
    """Frame buffer for display output"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.color_buffer = [[(0, 0, 0, 255) for _ in range(width)] for _ in range(height)]
        
    def clear(self, color=(0, 0, 0, 255)):
        """Clear frame buffer"""
        for y in range(self.height):
            for x in range(self.width):
                self.color_buffer[y][x] = color
                
    def set_pixel(self, x, y, color):
        """Set pixel color"""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.color_buffer[y][x] = color
            
    def get_pixel(self, x, y):
        """Get pixel color"""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.color_buffer[y][x]
        return (0, 0, 0, 255)
        
    def blit(self, source_buffer, dest_x=0, dest_y=0):
        """Blit another buffer to this buffer"""
        for y in range(source_buffer.height):
            for x in range(source_buffer.width):
                dest_pixel_x = dest_x + x
                dest_pixel_y = dest_y + y
                
                if (0 <= dest_pixel_x < self.width and 
                    0 <= dest_pixel_y < self.height):
                    self.color_buffer[dest_pixel_y][dest_pixel_x] = source_buffer.color_buffer[y][x]

class DisplayCalibration:
    """Display calibration for VR optics"""
    
    def __init__(self):
        self.ipd = 0.064  # Interpupillary distance in meters
        self.lens_separation = 0.064  # Physical lens separation
        self.screen_distance = 0.04  # Distance from eye to screen
        
        # Per-eye adjustments
        self.left_eye_offset = (0, 0)
        self.right_eye_offset = (0, 0)
        
    def calibrate_ipd(self, measured_ipd):
        """Calibrate for user's IPD"""
        self.ipd = measured_ipd
        
        # Adjust eye offsets based on IPD
        offset = (measured_ipd - self.lens_separation) / 2.0
        self.left_eye_offset = (-offset, 0)
        self.right_eye_offset = (offset, 0)
        
    def get_eye_projection_matrix(self, eye, fov, aspect, near, far):
        """Get projection matrix adjusted for eye position"""
        from core.math.fixed_point import Matrix4
        
        # Base projection matrix
        matrix = Matrix4.perspective(fov, aspect, near, far)
        
        # Apply eye offset
        if eye == 'left':
            offset_x, offset_y = self.left_eye_offset
        else:
            offset_x, offset_y = self.right_eye_offset
            
        # Adjust projection for eye offset
        matrix.m[0][2] = matrix.m[0][2] + offset_x
        matrix.m[1][2] = matrix.m[1][2] + offset_y
        
        return matrix