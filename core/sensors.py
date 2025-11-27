"""
Sensor and tracking system for VR/AR
Handles IMU data, position tracking, and sensor fusion
"""

import time
import math
from core.math.fixed_point import Vector3, Quaternion

class IMUData:
    """IMU sensor data structure"""
    def __init__(self):
        self.accelerometer = Vector3(0, 0, 0)  # m/s²
        self.gyroscope = Vector3(0, 0, 0)      # rad/s
        self.magnetometer = Vector3(0, 0, 0)   # μT
        self.timestamp = 0.0

class TrackingData:
    """Combined tracking data"""
    def __init__(self):
        self.position = Vector3(0, 0, 0)
        self.orientation = Quaternion()
        self.velocity = Vector3(0, 0, 0)
        self.angular_velocity = Vector3(0, 0, 0)
        self.confidence = 1.0
        self.timestamp = 0.0

class SensorFusion:
    """Sensor fusion algorithm for stable tracking"""
    
    def __init__(self):
        self.orientation = Quaternion()
        self.gyro_bias = Vector3(0, 0, 0)
        self.last_update = 0.0
        
        # Filter parameters
        self.gyro_weight = 0.98
        self.accel_weight = 0.02
        
    def update(self, imu_data):
        """Update orientation using sensor fusion"""
        current_time = time.time()
        dt = current_time - self.last_update if self.last_update > 0 else 0.016
        self.last_update = current_time
        
        # Integrate gyroscope for orientation
        gyro_corrected = imu_data.gyroscope - self.gyro_bias
        
        # Convert gyro to quaternion delta
        angle = math.sqrt(float(gyro_corrected.x)**2 + float(gyro_corrected.y)**2 + float(gyro_corrected.z)**2) * dt
        
        if angle > 0:
            axis_x = float(gyro_corrected.x) / (angle / dt)
            axis_y = float(gyro_corrected.y) / (angle / dt)
            axis_z = float(gyro_corrected.z) / (angle / dt)
            
            # Create rotation quaternion
            half_angle = angle * 0.5
            sin_half = math.sin(half_angle)
            cos_half = math.cos(half_angle)
            
            gyro_quat = Quaternion(cos_half, axis_x * sin_half, axis_y * sin_half, axis_z * sin_half)
            
            # Apply gyro rotation
            self.orientation = self.orientation * gyro_quat
            
        # Accelerometer-based correction
        accel_quat = self._get_accel_orientation(imu_data.accelerometer)
        
        # Complementary filter
        self.orientation = self._slerp(accel_quat, self.orientation, self.gyro_weight)
        self.orientation = self.orientation.normalize()
        
        return self.orientation
        
    def _get_accel_orientation(self, accel):
        """Get orientation from accelerometer (gravity vector)"""
        # Normalize accelerometer reading
        accel_mag = math.sqrt(float(accel.x)**2 + float(accel.y)**2 + float(accel.z)**2)
        if accel_mag < 0.1:
            return self.orientation  # Return current if no significant acceleration
            
        norm_accel = accel * (1.0 / accel_mag)
        
        # Calculate rotation from gravity vector
        up = Vector3(0, 1, 0)
        gravity = Vector3(0, -1, 0)  # Gravity points down
        
        # Cross product for rotation axis
        axis = gravity.cross(norm_accel).normalize()
        
        # Dot product for rotation angle
        dot = gravity.dot(norm_accel)
        angle = math.acos(max(-1, min(1, float(dot))))
        
        if float(axis.magnitude_squared()) > 0.01:
            # Create quaternion from axis-angle
            half_angle = angle * 0.5
            sin_half = math.sin(half_angle)
            cos_half = math.cos(half_angle)
            
            return Quaternion(cos_half, float(axis.x) * sin_half, 
                            float(axis.y) * sin_half, float(axis.z) * sin_half)
        
        return Quaternion()  # Identity if no rotation needed
        
    def _slerp(self, q1, q2, t):
        """Spherical linear interpolation between quaternions"""
        # Simple linear interpolation approximation for performance
        w = q1.w * (1 - t) + q2.w * t
        x = q1.x * (1 - t) + q2.x * t
        y = q1.y * (1 - t) + q2.y * t
        z = q1.z * (1 - t) + q2.z * t
        
        return Quaternion(w, x, y, z).normalize()

class VirtualIMU:
    """Virtual IMU for testing when no hardware is available"""
    
    def __init__(self):
        self.time_offset = time.time()
        
    def get_data(self):
        """Generate synthetic IMU data"""
        current_time = time.time() - self.time_offset
        
        data = IMUData()
        
        # Simulate some motion
        data.accelerometer = Vector3(
            math.sin(current_time * 0.5) * 0.1,
            -9.81 + math.cos(current_time * 0.3) * 0.2,  # Gravity + small variations
            math.sin(current_time * 0.7) * 0.1
        )
        
        data.gyroscope = Vector3(
            math.sin(current_time * 0.2) * 0.05,
            math.cos(current_time * 0.15) * 0.03,
            math.sin(current_time * 0.25) * 0.04
        )
        
        data.magnetometer = Vector3(25.0, 0.0, 45.0)  # Typical Earth magnetic field
        data.timestamp = current_time
        
        return data

class PositionTracker:
    """Position tracking using various methods"""
    
    def __init__(self):
        self.position = Vector3(0, 0, 0)
        self.velocity = Vector3(0, 0, 0)
        self.last_update = 0.0
        
    def update_from_imu(self, imu_data, orientation):
        """Update position using IMU double integration (drift-prone)"""
        current_time = time.time()
        dt = current_time - self.last_update if self.last_update > 0 else 0.016
        self.last_update = current_time
        
        # Remove gravity from accelerometer reading
        gravity_world = Vector3(0, -9.81, 0)
        
        # Transform accelerometer to world coordinates
        # (Simplified - should use full rotation matrix)
        accel_world = imu_data.accelerometer - gravity_world
        
        # Integrate acceleration to get velocity
        self.velocity = self.velocity + accel_world * dt
        
        # Integrate velocity to get position
        self.position = self.position + self.velocity * dt
        
        # Apply some damping to prevent drift
        self.velocity = self.velocity * 0.99
        
        return self.position

class SensorManager:
    """Main sensor management system"""
    
    def __init__(self):
        self.imu = VirtualIMU()
        self.sensor_fusion = SensorFusion()
        self.position_tracker = PositionTracker()
        self.tracking_data = TrackingData()
        
        # Calibration data
        self.is_calibrated = False
        self.calibration_samples = []
        
    def initialize(self):
        """Initialize sensor systems"""
        print("Initializing sensor systems...")
        
        # Start calibration
        self._start_calibration()
        
        print("Sensor systems initialized")
        
    def _start_calibration(self):
        """Start sensor calibration process"""
        print("Starting sensor calibration - keep device still...")
        
        # Collect samples for bias estimation
        for i in range(100):
            data = self.imu.get_data()
            self.calibration_samples.append(data)
            time.sleep(0.01)
            
        # Calculate gyro bias
        gyro_sum = Vector3(0, 0, 0)
        for sample in self.calibration_samples:
            gyro_sum = gyro_sum + sample.gyroscope
            
        self.sensor_fusion.gyro_bias = gyro_sum * (1.0 / len(self.calibration_samples))
        self.is_calibrated = True
        
        print("Sensor calibration complete")
        
    def update(self):
        """Update all sensor data"""
        if not self.is_calibrated:
            return
            
        # Get IMU data
        imu_data = self.imu.get_data()
        
        # Update sensor fusion
        orientation = self.sensor_fusion.update(imu_data)
        
        # Update position tracking
        position = self.position_tracker.update_from_imu(imu_data, orientation)
        
        # Update tracking data
        self.tracking_data.position = position
        self.tracking_data.orientation = orientation
        self.tracking_data.timestamp = time.time()
        self.tracking_data.confidence = 0.8  # Simulated confidence
        
    def get_tracking_data(self):
        """Get current tracking data"""
        return self.tracking_data
        
    def reset_tracking(self):
        """Reset tracking to origin"""
        self.position_tracker.position = Vector3(0, 0, 0)
        self.position_tracker.velocity = Vector3(0, 0, 0)
        self.sensor_fusion.orientation = Quaternion()
        
    def shutdown(self):
        """Shutdown sensor systems"""
        print("Sensor systems shutdown")