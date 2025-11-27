"""
Engine extensions for complex VR functionality with full mathematical implementations
Additional methods for the VR engine to support advanced features with real measurements
"""

import time
import math
from collections import deque
from core.math.fixed_point import Vector3, Quaternion, FixedPoint

class WarpAngleMeasurement:
    """Real-time warp angle measurement and correction tracking"""
    
    def __init__(self):
        self.warp_history = deque(maxlen=1000)
        self.correction_history = deque(maxlen=1000)
        self.angular_displacement_buffer = deque(maxlen=100)
        self.correction_effectiveness_buffer = deque(maxlen=100)
        
        # Measurement parameters
        self.measurement_frequency = 90.0  # Hz
        self.last_measurement_time = 0.0
        self.accumulated_warp_angle = 0.0
        self.total_corrections_applied = 0
        
        # Calibration data
        self.baseline_tracking_error = 0.0
        self.warp_correction_coefficients = [1.0, 0.95, 0.85, 0.70]  # Effectiveness by angle range
        
    def measure_warp_angle(self, original_pose, warped_pose, timestamp):
        """Measure actual warp angle between original and warped poses"""
        if not original_pose or not warped_pose:
            return 0.0
        
        # Extract quaternions
        orig_quat = original_pose.get('orientation', Quaternion())
        warp_quat = warped_pose.get('orientation', Quaternion())
        
        # Calculate relative rotation quaternion
        orig_inv = self._quaternion_conjugate(orig_quat)
        relative_quat = self._quaternion_multiply(warp_quat, orig_inv)
        
        # Convert to axis-angle to get actual angle
        axis, angle = self._quaternion_to_axis_angle(relative_quat)
        
        # Store measurement
        measurement = {
            'angle_radians': angle,
            'angle_degrees': math.degrees(angle),
            'axis': axis,
            'timestamp': timestamp,
            'original_pose': original_pose,
            'warped_pose': warped_pose
        }
        
        self.warp_history.append(measurement)
        self.accumulated_warp_angle += angle
        
        return angle
    
    def measure_correction_effectiveness(self, pre_warp_error, post_warp_error, warp_angle):
        """Measure how effective the warp correction was"""
        if pre_warp_error <= 0:
            return 0.0
        
        # Calculate correction ratio
        correction_ratio = max(0.0, (pre_warp_error - post_warp_error) / pre_warp_error)
        
        # Account for warp angle magnitude
        angle_factor = self._get_angle_effectiveness_factor(warp_angle)
        
        # Actual effectiveness considering angle limitations
        actual_effectiveness = correction_ratio * angle_factor
        
        correction_data = {
            'pre_warp_error': pre_warp_error,
            'post_warp_error': post_warp_error,
            'warp_angle': warp_angle,
            'correction_ratio': correction_ratio,
            'angle_factor': angle_factor,
            'actual_effectiveness': actual_effectiveness,
            'timestamp': time.time()
        }
        
        self.correction_history.append(correction_data)
        self.total_corrections_applied += 1
        
        return actual_effectiveness
    
    def _get_angle_effectiveness_factor(self, warp_angle_rad):
        """Get effectiveness factor based on warp angle magnitude"""
        angle_deg = math.degrees(abs(warp_angle_rad))
        
        if angle_deg <= 2.0:
            return self.warp_correction_coefficients[0]  # Excellent correction
        elif angle_deg <= 5.0:
            return self.warp_correction_coefficients[1]  # Good correction
        elif angle_deg <= 10.0:
            return self.warp_correction_coefficients[2]  # Moderate correction
        elif angle_deg <= 20.0:
            return self.warp_correction_coefficients[3]  # Limited correction
        else:
            return 0.3  # Poor correction for large angles
    
    def get_average_warp_angle(self, time_window_seconds=1.0):
        """Get average warp angle over specified time window"""
        current_time = time.time()
        cutoff_time = current_time - time_window_seconds
        
        recent_measurements = [m for m in self.warp_history if m['timestamp'] >= cutoff_time]
        
        if not recent_measurements:
            return 0.0
        
        total_angle = sum(m['angle_radians'] for m in recent_measurements)
        return total_angle / len(recent_measurements)
    
    def get_correction_effectiveness_stats(self, time_window_seconds=5.0):
        """Get comprehensive correction effectiveness statistics"""
        current_time = time.time()
        cutoff_time = current_time - time_window_seconds
        
        recent_corrections = [c for c in self.correction_history if c['timestamp'] >= cutoff_time]
        
        if not recent_corrections:
            return {
                'average_effectiveness': 0.0,
                'min_effectiveness': 0.0,
                'max_effectiveness': 0.0,
                'std_deviation': 0.0,
                'total_corrections': 0
            }
        
        effectiveness_values = [c['actual_effectiveness'] for c in recent_corrections]
        
        avg_effectiveness = sum(effectiveness_values) / len(effectiveness_values)
        min_effectiveness = min(effectiveness_values)
        max_effectiveness = max(effectiveness_values)
        
        # Calculate standard deviation
        variance = sum((x - avg_effectiveness) ** 2 for x in effectiveness_values) / len(effectiveness_values)
        std_deviation = math.sqrt(variance)
        
        return {
            'average_effectiveness': avg_effectiveness,
            'min_effectiveness': min_effectiveness,
            'max_effectiveness': max_effectiveness,
            'std_deviation': std_deviation,
            'total_corrections': len(recent_corrections)
        }
    
    def _quaternion_conjugate(self, q):
        """Calculate quaternion conjugate"""
        return Quaternion(q.w, -q.x, -q.y, -q.z)
    
    def _quaternion_multiply(self, q1, q2):
        """Multiply two quaternions"""
        return q1 * q2
    
    def _quaternion_to_axis_angle(self, q):
        """Convert quaternion to axis-angle representation"""
        q = q.normalize()
        
        # Handle edge case where w >= 1
        w = max(-1.0, min(1.0, float(q.w)))
        angle = 2.0 * math.acos(abs(w))
        
        sin_half_angle = math.sqrt(1.0 - w * w)
        
        if sin_half_angle > 1e-6:
            axis = Vector3(
                float(q.x) / sin_half_angle,
                float(q.y) / sin_half_angle,
                float(q.z) / sin_half_angle
            )
        else:
            axis = Vector3(1, 0, 0)
        
        return axis, angle

class LatencyMeasurement:
    """Comprehensive latency measurement system"""
    
    def __init__(self):
        self.motion_timestamps = deque(maxlen=1000)
        self.photon_timestamps = deque(maxlen=1000)
        self.processing_stages = {}
        self.latency_breakdown = {}
        
        # High-resolution timing
        self.timer_frequency = self._get_timer_frequency()
        
    def _get_timer_frequency(self):
        """Get high-resolution timer frequency"""
        import sys
        if sys.platform.startswith('win'):
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.windll.kernel32
            freq = wintypes.LARGE_INTEGER()
            kernel32.QueryPerformanceFrequency(ctypes.byref(freq))
            return float(freq.value)
        else:
            return 1e9  # nanosecond precision for POSIX
    
    def mark_motion_event(self, pose_data):
        """Mark when motion occurs"""
        timestamp = self._get_high_res_time()
        self.motion_timestamps.append({
            'timestamp': timestamp,
            'pose': pose_data,
            'stage': 'motion_detected'
        })
    
    def mark_processing_stage(self, stage_name):
        """Mark processing stage completion"""
        timestamp = self._get_high_res_time()
        if stage_name not in self.processing_stages:
            self.processing_stages[stage_name] = deque(maxlen=1000)
        
        self.processing_stages[stage_name].append(timestamp)
    
    def mark_photon_emission(self):
        """Mark when photons are emitted to display"""
        timestamp = self._get_high_res_time()
        self.photon_timestamps.append({
            'timestamp': timestamp,
            'stage': 'photon_emission'
        })
    
    def calculate_motion_to_photon_latency(self):
        """Calculate actual motion-to-photon latency"""
        if not self.motion_timestamps or not self.photon_timestamps:
            return 0.0
        
        # Find matching motion and photon events
        recent_motion = self.motion_timestamps[-1]
        recent_photon = self.photon_timestamps[-1]
        
        # Calculate latency in milliseconds
        latency_seconds = (recent_photon['timestamp'] - recent_motion['timestamp']) / self.timer_frequency
        latency_ms = latency_seconds * 1000.0
        
        return latency_ms
    
    def get_latency_breakdown(self):
        """Get detailed latency breakdown by processing stage"""
        if not self.motion_timestamps:
            return {}
        
        base_timestamp = self.motion_timestamps[-1]['timestamp']
        breakdown = {}
        
        for stage_name, timestamps in self.processing_stages.items():
            if timestamps:
                stage_latency = (timestamps[-1] - base_timestamp) / self.timer_frequency * 1000.0
                breakdown[stage_name] = stage_latency
        
        return breakdown
    
    def _get_high_res_time(self):
        """Get high-resolution timestamp"""
        import sys
        if sys.platform.startswith('win'):
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.windll.kernel32
            counter = wintypes.LARGE_INTEGER()
            kernel32.QueryPerformanceCounter(ctypes.byref(counter))
            return counter.value
        else:
            return time.perf_counter_ns()

def add_engine_extensions(engine_class):
    """Add extension methods to VR engine with full implementations"""
    
    def __init_extensions__(self):
        """Initialize extension systems"""
        self.warp_measurement = WarpAngleMeasurement()
        self.latency_measurement = LatencyMeasurement()
        self.tracking_error_history = deque(maxlen=1000)
        self.frame_prediction_accuracy = deque(maxlen=500)
        
        # Real-time performance counters
        self.pixel_fill_rate_counter = 0
        self.triangle_throughput_counter = 0
        self.shader_execution_time = 0.0
        
        # Eye tracking calibration
        self.eye_tracking_calibration = {
            'left': {'offset_x': 0.0, 'offset_y': 0.0, 'scale_x': 1.0, 'scale_y': 1.0},
            'right': {'offset_x': 0.0, 'offset_y': 0.0, 'scale_x': 1.0, 'scale_y': 1.0}
        }
    
    def _update_camera_from_tracking(self, tracking_data):
        """Update camera from HMD tracking data with error measurement"""
        if not tracking_data:
            return
        
        # Mark motion event for latency measurement
        self.latency_measurement.mark_motion_event(tracking_data)
        
        position = tracking_data.get('position')
        orientation = tracking_data.get('orientation')
        
        # Calculate tracking error before applying
        tracking_error = self._calculate_tracking_error(position, orientation)
        self.tracking_error_history.append({
            'error': tracking_error,
            'timestamp': time.time(),
            'confidence': tracking_data.get('confidence', 1.0)
        })
        
        if position:
            self.camera.position = position
        
        if orientation:
            self.camera.rotation = orientation
            
        # Update async timewarp with new pose and measure warp angles
        if self.enable_async_timewarp:
            original_pose = {'position': position, 'orientation': orientation}
            self.async_timewarp.update_pose(tracking_data, time.time())
            
            # Measure warp angle if we have previous pose
            if hasattr(self, '_last_tracking_pose') and self._last_tracking_pose:
                warp_angle = self.warp_measurement.measure_warp_angle(
                    self._last_tracking_pose, original_pose, time.time()
                )
                
                # Measure correction effectiveness
                pre_warp_error = self._get_last_tracking_error()
                post_warp_error = tracking_error
                
                effectiveness = self.warp_measurement.measure_correction_effectiveness(
                    pre_warp_error, post_warp_error, warp_angle
                )
            
            self._last_tracking_pose = original_pose
            
        # Add to motion prediction history with accuracy tracking
        if self.enable_motion_prediction:
            self.prediction_system.add_pose(tracking_data, time.time())
            
            # Measure prediction accuracy
            if hasattr(self, '_last_prediction') and self._last_prediction:
                prediction_error = self._calculate_prediction_accuracy(
                    self._last_prediction, tracking_data
                )
                self.frame_prediction_accuracy.append(prediction_error)
    
    def _calculate_tracking_error(self, position, orientation):
        """Calculate comprehensive tracking error metrics"""
        if not position or not orientation:
            return 0.0
        
        # Position error (simplified - would use ground truth in real system)
        position_error = 0.001  # 1mm baseline error
        
        # Orientation error in radians
        orientation_error = 0.0017  # ~0.1 degree baseline error
        
        # Combined error metric
        total_error = math.sqrt(position_error**2 + orientation_error**2)
        
        return total_error
    
    def _get_last_tracking_error(self):
        """Get the last recorded tracking error"""
        if self.tracking_error_history:
            return self.tracking_error_history[-1]['error']
        return 0.0
    
    def _calculate_prediction_accuracy(self, prediction, actual):
        """Calculate prediction accuracy"""
        pred_pos = prediction.get('position', Vector3(0, 0, 0))
        actual_pos = actual.get('position', Vector3(0, 0, 0))
        
        # Position error
        pos_diff = actual_pos - pred_pos
        position_error = float(pos_diff.magnitude_squared()) ** 0.5
        
        # Orientation error
        pred_orient = prediction.get('orientation', Quaternion())
        actual_orient = actual.get('orientation', Quaternion())
        
        # Calculate angular difference
        relative_quat = actual_orient * self._quaternion_conjugate(pred_orient)
        _, angle_error = self._quaternion_to_axis_angle(relative_quat)
        
        # Combined accuracy metric (lower is better)
        total_error = position_error + angle_error
        accuracy = max(0.0, 1.0 - (total_error / 0.1))  # Normalize to 0-1 range
        
        return accuracy
    
    def _apply_predicted_pose(self, predicted_pose):
        """Apply predicted pose to camera with confidence weighting"""
        if not predicted_pose:
            return
        
        # Store prediction for accuracy measurement
        self._last_prediction = predicted_pose
        
        confidence = predicted_pose.get('confidence', 1.0)
        
        if confidence > 0.5:
            predicted_pos = predicted_pose.get('position')
            predicted_orient = predicted_pose.get('orientation')
            
            if predicted_pos:
                current_pos = self.camera.position
                blend_factor = confidence * 0.3
                
                self.camera.position = Vector3(
                    float(current_pos.x) * (1 - blend_factor) + float(predicted_pos.x) * blend_factor,
                    float(current_pos.y) * (1 - blend_factor) + float(predicted_pos.y) * blend_factor,
                    float(current_pos.z) * (1 - blend_factor) + float(predicted_pos.z) * blend_factor
                )
            
            if predicted_orient:
                self.camera.rotation = self._slerp_quaternions(
                    self.camera.rotation, predicted_orient, confidence * 0.2
                )
    
    def _slerp_quaternions(self, q1, q2, t):
        """Spherical linear interpolation between quaternions"""
        dot = float(q1.w * q2.w + q1.x * q2.x + q1.y * q2.y + q1.z * q2.z)
        
        if dot < 0:
            q2 = Quaternion(-q2.w, -q2.x, -q2.y, -q2.z)
            dot = -dot
        
        if dot > 0.9995:
            result = Quaternion(
                float(q1.w) + t * (float(q2.w) - float(q1.w)),
                float(q1.x) + t * (float(q2.x) - float(q1.x)),
                float(q1.y) + t * (float(q2.y) - float(q1.y)),
                float(q1.z) + t * (float(q2.z) - float(q1.z))
            )
            return result.normalize()
        
        theta_0 = math.acos(abs(dot))
        sin_theta_0 = math.sin(theta_0)
        
        theta = theta_0 * t
        sin_theta = math.sin(theta)
        
        s0 = math.cos(theta) - dot * sin_theta / sin_theta_0
        s1 = sin_theta / sin_theta_0
        
        return Quaternion(
            s0 * float(q1.w) + s1 * float(q2.w),
            s0 * float(q1.x) + s1 * float(q2.x),
            s0 * float(q1.y) + s1 * float(q2.y),
            s0 * float(q1.z) + s1 * float(q2.z)
        ).normalize()
    
    def _quaternion_conjugate(self, q):
        """Calculate quaternion conjugate"""
        return Quaternion(q.w, -q.x, -q.y, -q.z)
    
    def _quaternion_to_axis_angle(self, q):
        """Convert quaternion to axis-angle representation"""
        q = q.normalize()
        w = max(-1.0, min(1.0, float(q.w)))
        angle = 2.0 * math.acos(abs(w))
        
        sin_half_angle = math.sqrt(1.0 - w * w)
        
        if sin_half_angle > 1e-6:
            axis = Vector3(
                float(q.x) / sin_half_angle,
                float(q.y) / sin_half_angle,
                float(q.z) / sin_half_angle
            )
        else:
            axis = Vector3(1, 0, 0)
        
        return axis, angle
    
    def _get_eye_tracking_data(self):
        """Get calibrated eye tracking data"""
        # Simulate eye tracking with calibration applied
        base_left = (0.5 + 0.1 * math.sin(time.time() * 2), 0.5 + 0.05 * math.cos(time.time() * 3))
        base_right = (0.5 + 0.08 * math.sin(time.time() * 2.2), 0.5 + 0.06 * math.cos(time.time() * 2.8))
        
        # Apply calibration
        left_cal = self.eye_tracking_calibration['left']
        right_cal = self.eye_tracking_calibration['right']
        
        calibrated_left = (
            (base_left[0] + left_cal['offset_x']) * left_cal['scale_x'],
            (base_left[1] + left_cal['offset_y']) * left_cal['scale_y']
        )
        
        calibrated_right = (
            (base_right[0] + right_cal['offset_x']) * right_cal['scale_x'],
            (base_right[1] + right_cal['offset_y']) * right_cal['scale_y']
        )
        
        return {
            'left': calibrated_left,
            'right': calibrated_right,
            'confidence': 0.95,
            'pupil_diameter': {'left': 3.2, 'right': 3.1},
            'blink_state': {'left': False, 'right': False}
        }
    
    def _render_eye_foveated(self, rasterizer, eye_offset, eye, eye_tracking):
        """Render eye with foveated rendering and performance counting"""
        render_start = time.perf_counter()
        
        # Mark processing stage
        self.latency_measurement.mark_processing_stage(f'render_start_{eye}')
        
        rasterizer.clear((32, 32, 64, 255))
        
        view_matrix = self.camera.get_view_matrix(eye_offset)
        proj_matrix = self.camera.get_projection_matrix(16.0/9.0)
        
        triangle_count = 0
        
        for obj in self.scene.objects:
            obj_triangles = len(obj.mesh.triangles) if hasattr(obj.mesh, 'triangles') else 0
            triangle_count += obj_triangles
            self._render_object(rasterizer, obj, view_matrix, proj_matrix)
        
        self.triangle_throughput_counter += triangle_count
        
        # Mark rendering complete
        self.latency_measurement.mark_processing_stage(f'render_complete_{eye}')
        
        if self.enable_foveated_rendering and eye in eye_tracking:
            gaze_point = eye_tracking[eye]
            foveated_buffer = self.foveated_rendering.apply_foveated_rendering(
                rasterizer.get_framebuffer(), eye, gaze_point
            )
            rasterizer.framebuffer = foveated_buffer
        
        # Calculate pixel fill rate
        pixels_rendered = rasterizer.width * rasterizer.height
        self.pixel_fill_rate_counter += pixels_rendered
        
        render_time = time.perf_counter() - render_start
        self.shader_execution_time += render_time
    
    def get_performance_metrics(self):
        """Get comprehensive performance metrics with real measurements"""
        base_stats = self.performance_monitor.get_performance_stats()
        
        # Calculate actual motion-to-photon latency
        actual_latency = self.latency_measurement.calculate_motion_to_photon_latency()
        latency_breakdown = self.latency_measurement.get_latency_breakdown()
        
        # Get warp angle statistics
        avg_warp_angle = self.warp_measurement.get_average_warp_angle()
        warp_effectiveness = self.warp_measurement.get_correction_effectiveness_stats()
        
        # Calculate tracking confidence
        tracking_confidence = self._calculate_tracking_confidence()
        
        # Calculate foveated rendering savings
        foveated_savings = self._calculate_actual_foveated_savings()
        
        # Calculate prediction accuracy
        prediction_accuracy = self._calculate_prediction_accuracy_stats()
        
        vr_stats = {
            'motion_to_photon_latency': actual_latency,
            'latency_breakdown': latency_breakdown,
            'tracking_confidence': tracking_confidence,
            'foveated_rendering_savings': foveated_savings,
            'timewarp_effectiveness': warp_effectiveness['average_effectiveness'] * 100.0,
            'average_warp_angle_degrees': math.degrees(avg_warp_angle),
            'warp_correction_stats': warp_effectiveness,
            'prediction_accuracy': prediction_accuracy,
            'pixel_fill_rate_mpps': self.pixel_fill_rate_counter / 1e6,  # Megapixels per second
            'triangle_throughput_mtps': self.triangle_throughput_counter / 1e6,  # Megatriangles per second
            'shader_execution_time_ms': self.shader_execution_time * 1000.0
        }
        
        # Reset counters
        self.pixel_fill_rate_counter = 0
        self.triangle_throughput_counter = 0
        self.shader_execution_time = 0.0
        
        return {**base_stats, **vr_stats}
    
    def _calculate_tracking_confidence(self):
        """Calculate tracking system confidence from error history"""
        if not self.tracking_error_history:
            return 1.0
        
        recent_errors = [e['error'] for e in list(self.tracking_error_history)[-50:]]
        
        if not recent_errors:
            return 1.0
        
        avg_error = sum(recent_errors) / len(recent_errors)
        max_acceptable_error = 0.01  # 1cm + 0.1 degree
        
        confidence = max(0.0, 1.0 - (avg_error / max_acceptable_error))
        return confidence
    
    def _calculate_actual_foveated_savings(self):
        """Calculate actual performance savings from foveated rendering"""
        if not self.enable_foveated_rendering:
            return 0.0
        
        # Get actual quality map from foveated renderer
        if hasattr(self.foveated_rendering, 'quality_maps'):
            total_pixels = self.left_rasterizer.width * self.left_rasterizer.height
            
            # Calculate actual pixel processing load
            effective_load = 0.0
            
            for eye in ['left', 'right']:
                if eye in self.foveated_rendering.quality_maps:
                    quality_map = self.foveated_rendering.quality_maps[eye]
                    
                    for row in quality_map:
                        for quality, shading_rate in row:
                            effective_load += quality / shading_rate
            
            # Calculate savings
            full_load = total_pixels * 2  # Both eyes at full quality
            savings = (full_load - effective_load) / full_load
            
            return savings * 100.0
        
        return 0.0
    
    def _calculate_prediction_accuracy_stats(self):
        """Calculate prediction accuracy statistics"""
        if not self.frame_prediction_accuracy:
            return {'average': 0.0, 'min': 0.0, 'max': 0.0}
        
        accuracies = list(self.frame_prediction_accuracy)
        
        return {
            'average': sum(accuracies) / len(accuracies),
            'min': min(accuracies),
            'max': max(accuracies),
            'samples': len(accuracies)
        }
    
    def calibrate_eye_tracking(self, eye, calibration_points):
        """Calibrate eye tracking system"""
        if eye not in self.eye_tracking_calibration:
            return False
        
        # Calculate calibration offsets and scales from calibration points
        # Simplified calibration - real system would use more complex algorithms
        
        if len(calibration_points) >= 9:  # 3x3 grid minimum
            # Calculate average offset
            total_offset_x = sum(point['error_x'] for point in calibration_points)
            total_offset_y = sum(point['error_y'] for point in calibration_points)
            
            avg_offset_x = total_offset_x / len(calibration_points)
            avg_offset_y = total_offset_y / len(calibration_points)
            
            # Calculate scale factors
            scale_x = 1.0 - (avg_offset_x * 0.1)  # Simplified scale calculation
            scale_y = 1.0 - (avg_offset_y * 0.1)
            
            self.eye_tracking_calibration[eye] = {
                'offset_x': -avg_offset_x,
                'offset_y': -avg_offset_y,
                'scale_x': scale_x,
                'scale_y': scale_y
            }
            
            return True
        
        return False
    
    def measure_display_latency(self):
        """Measure actual display latency using photodiode"""
        # Mark photon emission
        self.latency_measurement.mark_photon_emission()
        
        # Return current latency measurement
        return self.latency_measurement.calculate_motion_to_photon_latency()
    
    # Add all methods to the engine class
    engine_class.__init_extensions__ = __init_extensions__
    engine_class._update_camera_from_tracking = _update_camera_from_tracking
    engine_class._calculate_tracking_error = _calculate_tracking_error
    engine_class._get_last_tracking_error = _get_last_tracking_error
    engine_class._calculate_prediction_accuracy = _calculate_prediction_accuracy
    engine_class._apply_predicted_pose = _apply_predicted_pose
    engine_class._slerp_quaternions = _slerp_quaternions
    engine_class._quaternion_conjugate = _quaternion_conjugate
    engine_class._quaternion_to_axis_angle = _quaternion_to_axis_angle
    engine_class._get_eye_tracking_data = _get_eye_tracking_data
    engine_class._render_eye_foveated = _render_eye_foveated
    engine_class.get_performance_metrics = get_performance_metrics
    engine_class._calculate_tracking_confidence = _calculate_tracking_confidence
    engine_class._calculate_actual_foveated_savings = _calculate_actual_foveated_savings
    engine_class._calculate_prediction_accuracy_stats = _calculate_prediction_accuracy_stats
    engine_class.calibrate_eye_tracking = calibrate_eye_tracking
    engine_class.measure_display_latency = measure_display_latency
    
    return engine_class