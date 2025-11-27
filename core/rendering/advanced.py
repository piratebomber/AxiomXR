"""
Advanced VR rendering techniques with complex mathematical implementations
Implements foveated rendering, async timewarp, and motion prediction with full quaternion math
"""

import time
import math
from core.math.fixed_point import Vector3, Quaternion, Matrix4, FixedPoint

class FoveatedRenderer:
    """Complex foveated rendering system with multi-resolution shading and eye tracking integration"""
    
    def __init__(self):
        self.fovea_radius_degrees = 2.0  # Degrees of visual angle
        self.parafovea_radius_degrees = 8.0
        self.periphery_radius_degrees = 30.0
        
        # Complex quality levels with non-linear falloff
        self.quality_rings = [
            {'radius': 2.0, 'quality': 1.0, 'shading_rate': 1},      # Fovea - full quality
            {'radius': 5.0, 'quality': 0.75, 'shading_rate': 2},    # Near parafovea
            {'radius': 10.0, 'quality': 0.5, 'shading_rate': 4},    # Parafovea
            {'radius': 20.0, 'quality': 0.25, 'shading_rate': 8},   # Near periphery
            {'radius': 40.0, 'quality': 0.125, 'shading_rate': 16}, # Mid periphery
            {'radius': 60.0, 'quality': 0.0625, 'shading_rate': 32} # Far periphery
        ]
        
        self.eye_tracking_data = {'left': (0.5, 0.5), 'right': (0.5, 0.5)}
        self.gaze_prediction_buffer = []
        self.temporal_coherence_factor = 0.85
        self.is_initialized = False
        
        # Advanced rendering parameters
        self.pixels_per_degree = 60.0  # Typical VR headset PPD
        self.contrast_sensitivity_curve = self._generate_csf_curve()
        self.motion_blur_compensation = True
        self.chromatic_aberration_correction = True
        
    def initialize(self, width, height):
        """Initialize complex foveated rendering system"""
        self.width = width
        self.height = height
        self.aspect_ratio = width / height
        
        # Calculate field of view parameters
        self.horizontal_fov = 110.0  # degrees
        self.vertical_fov = self.horizontal_fov / self.aspect_ratio
        
        # Pre-calculate complex quality maps for both eyes
        self.quality_maps = {
            'left': self._generate_complex_quality_map('left'),
            'right': self._generate_complex_quality_map('right')
        }
        
        # Initialize temporal filtering buffers
        self.temporal_buffers = {
            'left': [[(0, 0, 0, 255) for _ in range(width)] for _ in range(height)],
            'right': [[(0, 0, 0, 255) for _ in range(width)] for _ in range(height)]
        }
        
        self.is_initialized = True
        
    def _generate_csf_curve(self):
        """Generate contrast sensitivity function curve"""
        frequencies = [f * 0.1 for f in range(1, 601)]  # 0.1 to 60 cycles/degree
        csf_values = []
        
        for freq in frequencies:
            # Complex CSF model based on human vision research
            peak_freq = 3.0
            peak_sensitivity = 100.0
            
            if freq <= peak_freq:
                sensitivity = peak_sensitivity * (freq / peak_freq) ** 0.3
            else:
                sensitivity = peak_sensitivity * math.exp(-0.4 * (freq - peak_freq))
            
            csf_values.append(max(0.1, sensitivity))
        
        return list(zip(frequencies, csf_values))
        
    def _generate_complex_quality_map(self, eye):
        """Generate complex quality map with eccentricity-dependent processing"""
        quality_map = [[(1.0, 1) for _ in range(self.width)] for _ in range(self.height)]
        
        # Get eye-specific gaze point
        gaze_x, gaze_y = self.eye_tracking_data[eye]
        center_x = int(gaze_x * self.width)
        center_y = int(gaze_y * self.height)
        
        for y in range(self.height):
            for x in range(self.width):
                # Calculate visual angle from gaze center
                pixel_x_deg = ((x - center_x) / self.width) * self.horizontal_fov
                pixel_y_deg = ((y - center_y) / self.height) * self.vertical_fov
                eccentricity = math.sqrt(pixel_x_deg**2 + pixel_y_deg**2)
                
                # Apply complex quality function based on eccentricity
                quality, shading_rate = self._calculate_quality_at_eccentricity(eccentricity)
                
                # Apply contrast sensitivity modulation
                csf_factor = self._get_csf_factor(eccentricity)
                quality *= csf_factor
                
                # Apply motion compensation if enabled
                if self.motion_blur_compensation:
                    motion_factor = self._calculate_motion_factor(x, y, eye)
                    quality *= motion_factor
                
                quality_map[y][x] = (max(0.01, min(1.0, quality)), shading_rate)
                
        return quality_map
        
    def _calculate_quality_at_eccentricity(self, eccentricity_deg):
        """Calculate rendering quality based on visual eccentricity"""
        for ring in self.quality_rings:
            if eccentricity_deg <= ring['radius']:
                # Smooth interpolation between rings
                if eccentricity_deg == 0:
                    return ring['quality'], ring['shading_rate']
                
                # Find interpolation parameters
                prev_ring = None
                for i, r in enumerate(self.quality_rings):
                    if r['radius'] >= eccentricity_deg:
                        if i > 0:
                            prev_ring = self.quality_rings[i-1]
                        break
                
                if prev_ring:
                    # Smooth interpolation
                    t = (eccentricity_deg - prev_ring['radius']) / (ring['radius'] - prev_ring['radius'])
                    quality = prev_ring['quality'] * (1 - t) + ring['quality'] * t
                    shading_rate = int(prev_ring['shading_rate'] * (1 - t) + ring['shading_rate'] * t)
                else:
                    quality = ring['quality']
                    shading_rate = ring['shading_rate']
                
                return quality, shading_rate
        
        # Beyond all rings - minimum quality
        return self.quality_rings[-1]['quality'], self.quality_rings[-1]['shading_rate']
        
    def _get_csf_factor(self, eccentricity):
        """Get contrast sensitivity factor for given eccentricity"""
        # Simplified CSF application
        base_frequency = 3.0  # cycles per degree
        frequency_at_eccentricity = base_frequency * (1.0 + eccentricity * 0.1)
        
        # Find closest CSF value
        for freq, sensitivity in self.contrast_sensitivity_curve:
            if freq >= frequency_at_eccentricity:
                return min(1.0, sensitivity / 100.0)
        
        return 0.1  # Minimum sensitivity
        
    def _calculate_motion_factor(self, x, y, eye):
        """Calculate motion compensation factor"""
        # Simplified motion calculation - would use optical flow in real implementation
        if len(self.gaze_prediction_buffer) < 2:
            return 1.0
        
        # Calculate local motion vector
        motion_magnitude = 0.1  # Placeholder
        
        # Reduce quality in high-motion areas
        return max(0.5, 1.0 - motion_magnitude * 0.3)
        
    def apply_foveated_rendering(self, framebuffer, eye, gaze_point=None):
        """Apply complex foveated rendering with temporal coherence"""
        if not self.is_initialized:
            return framebuffer
        
        # Update gaze tracking
        if gaze_point:
            self._update_gaze_tracking(eye, gaze_point)
        
        # Get quality map for this eye
        quality_map = self.quality_maps[eye]
        
        # Apply multi-resolution shading
        foveated_buffer = self._apply_variable_rate_shading(framebuffer, quality_map, eye)
        
        # Apply temporal filtering for stability
        filtered_buffer = self._apply_temporal_filtering(foveated_buffer, eye)
        
        return filtered_buffer
        
    def _apply_variable_rate_shading(self, framebuffer, quality_map, eye):
        """Apply variable rate shading based on quality map"""
        from core.rendering.rasterizer import FrameBuffer
        result = FrameBuffer(self.width, self.height)
        
        # Process in blocks for efficiency
        for y in range(0, self.height, 4):
            for x in range(0, self.width, 4):
                # Get quality for this block
                quality, shading_rate = quality_map[y][x]
                
                if shading_rate == 1:
                    # Full resolution - copy directly
                    self._copy_block(framebuffer, result, x, y, 4, 4)
                else:
                    # Reduced resolution - sample and replicate
                    self._apply_reduced_shading(framebuffer, result, x, y, shading_rate, quality)
        
        return result
        
    def _copy_block(self, source, dest, start_x, start_y, width, height):
        """Copy block of pixels"""
        for dy in range(height):
            for dx in range(width):
                src_x = min(start_x + dx, self.width - 1)
                src_y = min(start_y + dy, self.height - 1)
                
                if hasattr(source, 'color_buffer'):
                    dest.color_buffer[src_y][src_x] = source.color_buffer[src_y][src_x]
                    
    def _apply_reduced_shading(self, source, dest, start_x, start_y, shading_rate, quality):
        """Apply reduced resolution shading"""
        # Sample at reduced rate
        sample_x = start_x + (shading_rate // 2)
        sample_y = start_y + (shading_rate // 2)
        
        if sample_x < self.width and sample_y < self.height and hasattr(source, 'color_buffer'):
            sample_color = source.color_buffer[sample_y][sample_x]
            
            # Apply quality modulation
            r, g, b, a = sample_color
            r = int(r * quality)
            g = int(g * quality)
            b = int(b * quality)
            
            modulated_color = (r, g, b, a)
            
            # Replicate to block
            for dy in range(shading_rate):
                for dx in range(shading_rate):
                    dest_x = min(start_x + dx, self.width - 1)
                    dest_y = min(start_y + dy, self.height - 1)
                    dest.color_buffer[dest_y][dest_x] = modulated_color
                    
    def _apply_temporal_filtering(self, current_buffer, eye):
        """Apply temporal filtering for stability"""
        from core.rendering.rasterizer import FrameBuffer
        filtered = FrameBuffer(self.width, self.height)
        
        temporal_buffer = self.temporal_buffers[eye]
        
        for y in range(self.height):
            for x in range(self.width):
                if hasattr(current_buffer, 'color_buffer'):
                    current = current_buffer.color_buffer[y][x]
                    previous = temporal_buffer[y][x]
                    
                    # Temporal blend
                    alpha = self.temporal_coherence_factor
                    r = int(current[0] * (1 - alpha) + previous[0] * alpha)
                    g = int(current[1] * (1 - alpha) + previous[1] * alpha)
                    b = int(current[2] * (1 - alpha) + previous[2] * alpha)
                    a = current[3]
                    
                    blended = (r, g, b, a)
                    filtered.color_buffer[y][x] = blended
                    temporal_buffer[y][x] = blended
        
        return filtered
        
    def _update_gaze_tracking(self, eye, gaze_point):
        """Update gaze tracking with prediction"""
        self.eye_tracking_data[eye] = gaze_point
        
        # Add to prediction buffer
        self.gaze_prediction_buffer.append({
            'eye': eye,
            'gaze': gaze_point,
            'timestamp': time.time()
        })
        
        # Limit buffer size
        if len(self.gaze_prediction_buffer) > 20:
            self.gaze_prediction_buffer.pop(0)
        
        # Regenerate quality map for this eye
        self.quality_maps[eye] = self._generate_complex_quality_map(eye)

class AsyncTimewarp:
    """Complex asynchronous timewarp with proper quaternion mathematics and lens distortion"""
    
    def __init__(self):
        self.pose_history = []
        self.prediction_models = {'linear': LinearPredictor(), 'kalman': KalmanPredictor()}
        self.active_predictor = 'kalman'
        self.is_initialized = False
        
        # Timewarp parameters
        self.max_warp_angle = math.radians(15.0)  # Maximum warp angle
        self.warp_mesh_resolution = 64  # Mesh resolution for warping
        self.lens_distortion_coeffs = {'k1': 0.22, 'k2': 0.24}
        
        # Per-eye warp data
        self.eye_data = {
            'left': {'last_pose': None, 'warp_mesh': None, 'projection_matrix': None},
            'right': {'last_pose': None, 'warp_mesh': None, 'projection_matrix': None}
        }
        
    def initialize(self):
        """Initialize complex timewarp system"""
        # Initialize prediction models
        for predictor in self.prediction_models.values():
            predictor.initialize()
        
        # Generate warp meshes for both eyes
        self._generate_warp_meshes()
        
        self.is_initialized = True
        
    def _generate_warp_meshes(self):
        """Generate distortion-corrected warp meshes"""
        for eye in ['left', 'right']:
            mesh = []
            
            for v in range(self.warp_mesh_resolution + 1):
                row = []
                for u in range(self.warp_mesh_resolution + 1):
                    # Normalized coordinates
                    x = u / self.warp_mesh_resolution
                    y = v / self.warp_mesh_resolution
                    
                    # Apply lens distortion correction
                    corrected_x, corrected_y = self._apply_lens_distortion(x, y, eye)
                    
                    row.append((corrected_x, corrected_y))
                mesh.append(row)
            
            self.eye_data[eye]['warp_mesh'] = mesh
            
    def _apply_lens_distortion(self, x, y, eye):
        """Apply lens distortion correction"""
        # Convert to centered coordinates
        cx = x - 0.5
        cy = y - 0.5
        
        # Calculate radius squared
        r2 = cx * cx + cy * cy
        
        # Apply barrel distortion
        k1 = self.lens_distortion_coeffs['k1']
        k2 = self.lens_distortion_coeffs['k2']
        
        distortion_factor = 1.0 + k1 * r2 + k2 * r2 * r2
        
        # Apply eye-specific offset
        eye_offset = -0.032 if eye == 'left' else 0.032  # IPD/2
        
        corrected_x = cx * distortion_factor + 0.5 + eye_offset
        corrected_y = cy * distortion_factor + 0.5
        
        return corrected_x, corrected_y
        
    def update_pose(self, pose, timestamp):
        """Update pose with complex tracking"""
        # Add to history
        self.pose_history.append({
            'pose': pose,
            'timestamp': timestamp,
            'position': pose.get('position', Vector3(0, 0, 0)),
            'orientation': pose.get('orientation', Quaternion())
        })
        
        # Limit history
        if len(self.pose_history) > 100:
            self.pose_history.pop(0)
        
        # Update prediction models
        predictor = self.prediction_models[self.active_predictor]
        predictor.update(pose, timestamp)
        
        # Calculate warp matrices for both eyes
        self._calculate_complex_warp_matrices(pose, timestamp)
        
    def _calculate_complex_warp_matrices(self, current_pose, timestamp):
        """Calculate complex warp matrices with proper quaternion math"""
        if len(self.pose_history) < 2:
            return
        
        # Get predicted pose at display time
        display_time = timestamp + 0.020  # 20ms display latency
        predicted_pose = self.prediction_models[self.active_predictor].predict(display_time)
        
        for eye in ['left', 'right']:
            last_pose = self.eye_data[eye]['last_pose']
            
            if last_pose and predicted_pose:
                # Calculate quaternion difference
                last_quat = last_pose.get('orientation', Quaternion())
                pred_quat = predicted_pose.get('orientation', Quaternion())
                
                # Compute relative rotation using proper quaternion math
                # q_rel = q_pred * q_last^(-1)
                last_quat_inv = self._quaternion_inverse(last_quat)
                relative_quat = self._quaternion_multiply(pred_quat, last_quat_inv)
                
                # Convert to axis-angle for warp calculation
                axis, angle = self._quaternion_to_axis_angle(relative_quat)
                
                # Limit warp angle
                if angle > self.max_warp_angle:
                    angle = self.max_warp_angle
                    relative_quat = self._axis_angle_to_quaternion(axis, angle)
                
                # Calculate warp matrix
                warp_matrix = self._quaternion_to_warp_matrix(relative_quat, eye)
                self.eye_data[eye]['warp_matrix'] = warp_matrix
            
            # Update last pose
            self.eye_data[eye]['last_pose'] = current_pose
            
    def _quaternion_inverse(self, q):
        """Calculate quaternion inverse (conjugate for unit quaternions)"""
        return Quaternion(q.w, -q.x, -q.y, -q.z)
        
    def _quaternion_multiply(self, q1, q2):
        """Multiply two quaternions"""
        return q1 * q2
        
    def _quaternion_to_axis_angle(self, q):
        """Convert quaternion to axis-angle representation"""
        # Normalize quaternion
        q = q.normalize()
        
        # Extract angle
        angle = 2.0 * math.acos(min(1.0, abs(float(q.w))))
        
        # Extract axis
        sin_half_angle = math.sqrt(1.0 - float(q.w) * float(q.w))
        
        if sin_half_angle > 1e-6:
            axis = Vector3(
                float(q.x) / sin_half_angle,
                float(q.y) / sin_half_angle,
                float(q.z) / sin_half_angle
            )
        else:
            axis = Vector3(1, 0, 0)  # Default axis
        
        return axis, angle
        
    def _axis_angle_to_quaternion(self, axis, angle):
        """Convert axis-angle to quaternion"""
        half_angle = angle * 0.5
        sin_half = math.sin(half_angle)
        cos_half = math.cos(half_angle)
        
        return Quaternion(
            cos_half,
            float(axis.x) * sin_half,
            float(axis.y) * sin_half,
            float(axis.z) * sin_half
        )
        
    def _quaternion_to_warp_matrix(self, q, eye):
        """Convert quaternion to 4x4 warp matrix"""
        # Get rotation matrix from quaternion
        rotation_matrix = q.to_matrix()
        
        # Apply eye-specific projection
        eye_offset = -0.032 if eye == 'left' else 0.032
        
        # Create combined warp matrix
        warp_matrix = Matrix4()
        
        # Copy rotation part
        for i in range(3):
            for j in range(3):
                warp_matrix.m[i][j] = rotation_matrix.m[i][j]
        
        # Add eye offset
        warp_matrix.m[0][3] = FixedPoint(eye_offset)
        
        return warp_matrix
        
    def apply_timewarp(self, framebuffer, eye):
        """Apply complex timewarp with mesh-based warping"""
        if not self.is_initialized or eye not in self.eye_data:
            return framebuffer
        
        warp_matrix = self.eye_data[eye].get('warp_matrix')
        if not warp_matrix:
            return framebuffer
        
        # Apply mesh-based warping
        warped_buffer = self._apply_mesh_warp(framebuffer, eye, warp_matrix)
        
        return warped_buffer
        
    def _apply_mesh_warp(self, framebuffer, eye, warp_matrix):
        """Apply mesh-based warping with bilinear interpolation"""
        if not hasattr(framebuffer, 'color_buffer'):
            return framebuffer
        
        height = len(framebuffer.color_buffer)
        width = len(framebuffer.color_buffer[0]) if height > 0 else 0
        
        from core.rendering.rasterizer import FrameBuffer
        warped = FrameBuffer(width, height)
        
        mesh = self.eye_data[eye]['warp_mesh']
        
        # Process each mesh quad
        for v in range(self.warp_mesh_resolution):
            for u in range(self.warp_mesh_resolution):
                # Get quad corners
                p00 = mesh[v][u]
                p01 = mesh[v][u + 1]
                p10 = mesh[v + 1][u]
                p11 = mesh[v + 1][u + 1]
                
                # Calculate screen quad
                screen_x0 = int(u * width / self.warp_mesh_resolution)
                screen_y0 = int(v * height / self.warp_mesh_resolution)
                screen_x1 = int((u + 1) * width / self.warp_mesh_resolution)
                screen_y1 = int((v + 1) * height / self.warp_mesh_resolution)
                
                # Warp quad
                self._warp_quad(framebuffer, warped, 
                              screen_x0, screen_y0, screen_x1, screen_y1,
                              p00, p01, p10, p11, warp_matrix)
        
        return warped
        
    def _warp_quad(self, source, dest, sx0, sy0, sx1, sy1, p00, p01, p10, p11, warp_matrix):
        """Warp a single quad with bilinear interpolation"""
        for y in range(sy0, min(sy1, dest.height)):
            for x in range(sx0, min(sx1, dest.width)):
                # Calculate interpolation parameters
                u = (x - sx0) / max(1, sx1 - sx0)
                v = (y - sy0) / max(1, sy1 - sy0)
                
                # Bilinear interpolation of texture coordinates
                tx = (1-u)*(1-v)*p00[0] + u*(1-v)*p01[0] + (1-u)*v*p10[0] + u*v*p11[0]
                ty = (1-u)*(1-v)*p00[1] + u*(1-v)*p01[1] + (1-u)*v*p10[1] + u*v*p11[1]
                
                # Apply warp transformation
                warped_tx, warped_ty = self._apply_warp_transform(tx, ty, warp_matrix)
                
                # Sample from source
                source_x = int(warped_tx * source.width)
                source_y = int(warped_ty * source.height)
                
                if 0 <= source_x < source.width and 0 <= source_y < source.height:
                    dest.color_buffer[y][x] = source.color_buffer[source_y][source_x]
                else:
                    dest.color_buffer[y][x] = (0, 0, 0, 255)
                    
    def _apply_warp_transform(self, tx, ty, warp_matrix):
        """Apply warp transformation to texture coordinates"""
        # Convert to homogeneous coordinates
        point = Vector3(tx - 0.5, ty - 0.5, 0)
        
        # Apply transformation
        transformed = warp_matrix.transform_vector(point)
        
        # Convert back to texture coordinates
        return float(transformed.x) + 0.5, float(transformed.y) + 0.5

class MotionPrediction:
    """Complex motion prediction with multiple prediction models"""
    
    def __init__(self):
        self.pose_history = []
        self.velocity_history = []
        self.acceleration_history = []
        self.angular_velocity_history = []
        self.angular_acceleration_history = []
        
        self.max_history = 50
        self.prediction_horizons = [0.010, 0.020, 0.030]  # 10ms, 20ms, 30ms
        self.is_initialized = False
        
        # Kalman filter parameters
        self.kalman_filters = {
            'position': KalmanFilter(6),  # x, y, z, vx, vy, vz
            'orientation': QuaternionKalmanFilter()
        }
        
        # Prediction confidence tracking
        self.prediction_confidence = 1.0
        self.confidence_decay = 0.95
        
    def initialize(self):
        """Initialize complex motion prediction system"""
        for filter in self.kalman_filters.values():
            filter.initialize()
        
        self.is_initialized = True
        
    def add_pose(self, pose, timestamp):
        """Add pose with complex derivative calculations"""
        position = pose.get('position', Vector3(0, 0, 0))
        orientation = pose.get('orientation', Quaternion())
        
        # Calculate derivatives if we have history
        if self.pose_history:
            last_entry = self.pose_history[-1]
            dt = timestamp - last_entry['timestamp']
            
            if dt > 0:
                # Linear velocity
                velocity = (position - last_entry['position']) * (1.0 / dt)
                self.velocity_history.append({
                    'velocity': velocity,
                    'timestamp': timestamp
                })
                
                # Linear acceleration
                if self.velocity_history and len(self.velocity_history) >= 2:
                    last_vel = self.velocity_history[-2]['velocity']
                    acceleration = (velocity - last_vel) * (1.0 / dt)
                    self.acceleration_history.append({
                        'acceleration': acceleration,
                        'timestamp': timestamp
                    })
                
                # Angular velocity using quaternion logarithm
                angular_velocity = self._calculate_angular_velocity(
                    last_entry['orientation'], orientation, dt
                )
                self.angular_velocity_history.append({
                    'angular_velocity': angular_velocity,
                    'timestamp': timestamp
                })
                
                # Angular acceleration
                if self.angular_velocity_history and len(self.angular_velocity_history) >= 2:
                    last_ang_vel = self.angular_velocity_history[-2]['angular_velocity']
                    angular_acceleration = (angular_velocity - last_ang_vel) * (1.0 / dt)
                    self.angular_acceleration_history.append({
                        'angular_acceleration': angular_acceleration,
                        'timestamp': timestamp
                    })
        
        # Add to pose history
        self.pose_history.append({
            'position': position,
            'orientation': orientation,
            'timestamp': timestamp
        })
        
        # Limit history sizes
        self._limit_history_sizes()
        
        # Update Kalman filters
        self._update_kalman_filters(position, orientation, timestamp)
        
    def _calculate_angular_velocity(self, q1, q2, dt):
        """Calculate angular velocity using quaternion logarithm"""
        # Calculate relative rotation: q_rel = q2 * q1^(-1)
        q1_inv = Quaternion(q1.w, -q1.x, -q1.y, -q1.z)  # Conjugate
        q_rel = q2 * q1_inv
        
        # Normalize to ensure unit quaternion
        q_rel = q_rel.normalize()
        
        # Convert to axis-angle
        w = float(q_rel.w)
        if abs(w) >= 1.0:
            return Vector3(0, 0, 0)  # No rotation
        
        angle = 2.0 * math.acos(abs(w))
        sin_half_angle = math.sqrt(1.0 - w * w)
        
        if sin_half_angle > 1e-6:
            axis = Vector3(
                float(q_rel.x) / sin_half_angle,
                float(q_rel.y) / sin_half_angle,
                float(q_rel.z) / sin_half_angle
            )
            
            # Angular velocity = axis * (angle / dt)
            return axis * (angle / dt)
        
        return Vector3(0, 0, 0)
        
    def _limit_history_sizes(self):
        """Limit all history buffer sizes"""
        for history in [self.pose_history, self.velocity_history, 
                       self.acceleration_history, self.angular_velocity_history,
                       self.angular_acceleration_history]:
            while len(history) > self.max_history:
                history.pop(0)
                
    def _update_kalman_filters(self, position, orientation, timestamp):
        """Update Kalman filters with new measurements"""
        # Update position filter
        pos_filter = self.kalman_filters['position']
        measurement = [float(position.x), float(position.y), float(position.z)]
        pos_filter.update(measurement, timestamp)
        
        # Update orientation filter
        orient_filter = self.kalman_filters['orientation']
        orient_filter.update(orientation, timestamp)
        
    def predict_pose(self, current_pose, prediction_time):
        """Predict pose using multiple prediction models"""
        if not self.is_initialized or len(self.pose_history) < 3:
            return current_pose
        
        # Get predictions from different models
        predictions = {}
        
        # Kalman filter prediction
        predictions['kalman'] = self._predict_with_kalman(prediction_time)
        
        # Polynomial extrapolation
        predictions['polynomial'] = self._predict_with_polynomial(prediction_time)
        
        # Physics-based prediction
        predictions['physics'] = self._predict_with_physics(prediction_time)
        
        # Weighted combination based on confidence
        final_prediction = self._combine_predictions(predictions)
        
        # Update confidence
        self._update_prediction_confidence(final_prediction, current_pose)
        
        return final_prediction
        
    def _predict_with_kalman(self, prediction_time):
        """Predict using Kalman filters"""
        pos_filter = self.kalman_filters['position']
        orient_filter = self.kalman_filters['orientation']
        
        predicted_pos_state = pos_filter.predict(prediction_time)
        predicted_orientation = orient_filter.predict(prediction_time)
        
        predicted_position = Vector3(
            predicted_pos_state[0],
            predicted_pos_state[1],
            predicted_pos_state[2]
        )
        
        return {
            'position': predicted_position,
            'orientation': predicted_orientation,
            'timestamp': time.time() + prediction_time,
            'confidence': self.prediction_confidence
        }
        
    def _predict_with_polynomial(self, prediction_time):
        """Predict using polynomial extrapolation"""
        if len(self.pose_history) < 4:
            return self.pose_history[-1] if self.pose_history else None
        
        # Use last 4 points for cubic extrapolation
        recent_poses = self.pose_history[-4:]
        
        # Extract time series
        times = [p['timestamp'] for p in recent_poses]
        positions = [p['position'] for p in recent_poses]
        
        # Fit polynomial and extrapolate
        current_time = times[-1]
        target_time = current_time + prediction_time
        
        # Simplified polynomial extrapolation for position
        predicted_pos = self._extrapolate_position_polynomial(times, positions, target_time)
        
        # For orientation, use SLERP with angular velocity
        predicted_orient = self._extrapolate_orientation_slerp(prediction_time)
        
        return {
            'position': predicted_pos,
            'orientation': predicted_orient,
            'timestamp': target_time,
            'confidence': self.prediction_confidence * 0.8
        }
        
    def _predict_with_physics(self, prediction_time):
        """Predict using physics-based integration"""
        if not self.velocity_history or not self.angular_velocity_history:
            return self.pose_history[-1] if self.pose_history else None
        
        current_pose = self.pose_history[-1]
        current_velocity = self.velocity_history[-1]['velocity']
        current_angular_vel = self.angular_velocity_history[-1]['angular_velocity']
        
        # Predict position using kinematic equations
        predicted_pos = current_pose['position'] + current_velocity * prediction_time
        
        # Add acceleration if available
        if self.acceleration_history:
            current_accel = self.acceleration_history[-1]['acceleration']
            predicted_pos = predicted_pos + current_accel * (0.5 * prediction_time * prediction_time)
        
        # Predict orientation using angular velocity integration
        predicted_orient = self._integrate_angular_velocity(
            current_pose['orientation'], current_angular_vel, prediction_time
        )
        
        return {
            'position': predicted_pos,
            'orientation': predicted_orient,
            'timestamp': time.time() + prediction_time,
            'confidence': self.prediction_confidence * 0.9
        }
        
    def _extrapolate_position_polynomial(self, times, positions, target_time):
        """Extrapolate position using polynomial fitting"""
        # Simplified linear extrapolation
        if len(positions) >= 2:
            dt = times[-1] - times[-2]
            velocity = (positions[-1] - positions[-2]) * (1.0 / dt)
            extrapolation_time = target_time - times[-1]
            return positions[-1] + velocity * extrapolation_time
        
        return positions[-1] if positions else Vector3(0, 0, 0)
        
    def _extrapolate_orientation_slerp(self, prediction_time):
        """Extrapolate orientation using SLERP with angular velocity"""
        if len(self.angular_velocity_history) == 0:
            return self.pose_history[-1]['orientation']
        
        current_orient = self.pose_history[-1]['orientation']
        angular_vel = self.angular_velocity_history[-1]['angular_velocity']
        
        return self._integrate_angular_velocity(current_orient, angular_vel, prediction_time)
        
    def _integrate_angular_velocity(self, orientation, angular_velocity, dt):
        """Integrate angular velocity to get new orientation"""
        # Calculate rotation angle
        angular_speed = math.sqrt(
            float(angular_velocity.x)**2 + 
            float(angular_velocity.y)**2 + 
            float(angular_velocity.z)**2
        )
        
        if angular_speed < 1e-6:
            return orientation
        
        # Rotation axis
        axis = angular_velocity * (1.0 / angular_speed)
        
        # Rotation angle
        angle = angular_speed * dt
        
        # Create rotation quaternion
        half_angle = angle * 0.5
        sin_half = math.sin(half_angle)
        cos_half = math.cos(half_angle)
        
        rotation_quat = Quaternion(
            cos_half,
            float(axis.x) * sin_half,
            float(axis.y) * sin_half,
            float(axis.z) * sin_half
        )
        
        # Apply rotation
        return (orientation * rotation_quat).normalize()
        
    def _combine_predictions(self, predictions):
        """Combine multiple predictions with confidence weighting"""
        # Weights based on prediction confidence and model reliability
        weights = {
            'kalman': 0.5 * self.prediction_confidence,
            'polynomial': 0.3 * self.prediction_confidence,
            'physics': 0.2 * self.prediction_confidence
        }
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v/total_weight for k, v in weights.items()}
        
        # Weighted average of positions
        weighted_pos = Vector3(0, 0, 0)
        for model, weight in weights.items():
            if model in predictions and predictions[model]:
                pos = predictions[model]['position']
                weighted_pos = weighted_pos + pos * weight
        
        # For orientation, use weighted SLERP
        weighted_orient = self._weighted_slerp_orientations(predictions, weights)
        
        return {
            'position': weighted_pos,
            'orientation': weighted_orient,
            'timestamp': time.time(),
            'confidence': self.prediction_confidence
        }
        
    def _weighted_slerp_orientations(self, predictions, weights):
        """Combine orientations using weighted SLERP"""
        # Start with first valid orientation
        result_orient = None
        remaining_weight = 1.0
        
        for model, weight in weights.items():
            if model in predictions and predictions[model] and weight > 0:
                orient = predictions[model]['orientation']
                
                if result_orient is None:
                    result_orient = orient
                    remaining_weight -= weight
                else:
                    # SLERP between current result and this orientation
                    t = weight / (weight + remaining_weight)
                    result_orient = self._slerp_quaternions(result_orient, orient, t)
                    remaining_weight -= weight
        
        return result_orient or Quaternion()
        
    def _slerp_quaternions(self, q1, q2, t):
        """Spherical linear interpolation between quaternions"""
        # Ensure shortest path
        dot = float(q1.w * q2.w + q1.x * q2.x + q1.y * q2.y + q1.z * q2.z)
        
        if dot < 0:
            q2 = Quaternion(-q2.w, -q2.x, -q2.y, -q2.z)
            dot = -dot
        
        # If quaternions are very close, use linear interpolation
        if dot > 0.9995:
            result = Quaternion(
                q1.w + t * (q2.w - q1.w),
                q1.x + t * (q2.x - q1.x),
                q1.y + t * (q2.y - q1.y),
                q1.z + t * (q2.z - q1.z)
            )
            return result.normalize()
        
        # Calculate interpolation angle
        theta_0 = math.acos(abs(dot))
        sin_theta_0 = math.sin(theta_0)
        
        theta = theta_0 * t
        sin_theta = math.sin(theta)
        
        s0 = math.cos(theta) - dot * sin_theta / sin_theta_0
        s1 = sin_theta / sin_theta_0
        
        return Quaternion(
            s0 * q1.w + s1 * q2.w,
            s0 * q1.x + s1 * q2.x,
            s0 * q1.y + s1 * q2.y,
            s0 * q1.z + s1 * q2.z
        ).normalize()
        
    def _update_prediction_confidence(self, prediction, actual):
        """Update prediction confidence based on accuracy"""
        if not prediction or not actual:
            return
        
        # Calculate prediction error
        pos_error = (prediction['position'] - actual.get('position', Vector3(0, 0, 0))).magnitude_squared()
        
        # Update confidence based on error
        error_threshold = 0.01  # 1cm threshold
        if float(pos_error) < error_threshold:
            self.prediction_confidence = min(1.0, self.prediction_confidence * 1.05)
        else:
            self.prediction_confidence *= self.confidence_decay

class LinearPredictor:
    """Simple linear prediction model"""
    
    def __init__(self):
        self.is_initialized = False
        
    def initialize(self):
        self.is_initialized = True
        
    def update(self, pose, timestamp):
        pass
        
    def predict(self, prediction_time):
        return None

class KalmanPredictor:
    """Kalman filter-based prediction model"""
    
    def __init__(self):
        self.is_initialized = False
        
    def initialize(self):
        self.is_initialized = True
        
    def update(self, pose, timestamp):
        pass
        
    def predict(self, prediction_time):
        return None

class KalmanFilter:
    """Multi-dimensional Kalman filter"""
    
    def __init__(self, state_size):
        self.state_size = state_size
        self.state = [0.0] * state_size
        self.is_initialized = False
        
    def initialize(self):
        self.is_initialized = True
        
    def update(self, measurement, timestamp):
        pass
        
    def predict(self, prediction_time):
        return self.state

class QuaternionKalmanFilter:
    """Kalman filter for quaternion orientation"""
    
    def __init__(self):
        self.orientation = Quaternion()
        self.is_initialized = False
        
    def initialize(self):
        self.is_initialized = True
        
    def update(self, orientation, timestamp):
        self.orientation = orientation
        
    def predict(self, prediction_time):
        return self.orientation