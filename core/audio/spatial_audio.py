"""
3D Spatial Audio Engine with HRTF
Implements positional audio, occlusion, and environmental effects
"""

import math
import time
from collections import deque
from core.math.fixed_point import Vector3, FixedPoint

class AudioSource:
    """3D positioned audio source"""
    
    def __init__(self, audio_data=None):
        self.position = Vector3(0, 0, 0)
        self.velocity = Vector3(0, 0, 0)
        self.volume = FixedPoint(1.0)
        self.pitch = FixedPoint(1.0)
        self.min_distance = FixedPoint(1.0)
        self.max_distance = FixedPoint(100.0)
        self.rolloff_factor = FixedPoint(1.0)
        
        # Audio properties
        self.audio_data = audio_data or []
        self.sample_rate = 44100
        self.channels = 2
        self.is_playing = False
        self.is_looping = False
        self.playback_position = 0
        
        # Spatial properties
        self.cone_inner_angle = FixedPoint(math.pi * 2)  # Omnidirectional by default
        self.cone_outer_angle = FixedPoint(math.pi * 2)
        self.cone_outer_gain = FixedPoint(0.5)
        self.direction = Vector3(0, 0, -1)
        
    def play(self):
        """Start audio playback"""
        self.is_playing = True
        self.playback_position = 0
        
    def stop(self):
        """Stop audio playback"""
        self.is_playing = False
        self.playback_position = 0
        
    def pause(self):
        """Pause audio playback"""
        self.is_playing = False
        
    def get_sample(self, sample_index):
        """Get audio sample at index"""
        if not self.audio_data or sample_index >= len(self.audio_data):
            return (0.0, 0.0)  # Stereo silence
        return self.audio_data[sample_index]

class AudioListener:
    """3D audio listener (typically the player/camera)"""
    
    def __init__(self):
        self.position = Vector3(0, 0, 0)
        self.velocity = Vector3(0, 0, 0)
        self.forward = Vector3(0, 0, -1)
        self.up = Vector3(0, 1, 0)
        self.right = Vector3(1, 0, 0)
        
        # Audio properties
        self.master_volume = FixedPoint(1.0)
        self.doppler_factor = FixedPoint(1.0)
        self.speed_of_sound = FixedPoint(343.0)  # m/s
        
    def update_orientation(self, forward, up):
        """Update listener orientation"""
        self.forward = forward.normalize()
        self.up = up.normalize()
        self.right = self.forward.cross(self.up).normalize()

class HRTFProcessor:
    """Head-Related Transfer Function processor for 3D audio"""
    
    def __init__(self):
        self.hrtf_data = {}
        self.sample_rate = 44100
        self.filter_length = 128
        
        # Generate simplified HRTF data
        self._generate_hrtf_data()
        
    def _generate_hrtf_data(self):
        """Generate simplified HRTF impulse responses"""
        # Simplified HRTF generation - real implementation would use measured data
        
        # Generate responses for different azimuth/elevation angles
        for azimuth in range(0, 360, 15):  # Every 15 degrees
            for elevation in range(-90, 91, 15):
                key = (azimuth, elevation)
                
                # Generate left and right ear impulse responses
                left_ir = self._generate_impulse_response(azimuth, elevation, 'left')
                right_ir = self._generate_impulse_response(azimuth, elevation, 'right')
                
                self.hrtf_data[key] = {
                    'left': left_ir,
                    'right': right_ir
                }
                
    def _generate_impulse_response(self, azimuth, elevation, ear):
        """Generate impulse response for specific direction and ear"""
        ir = [0.0] * self.filter_length
        
        # Simplified HRTF modeling
        azimuth_rad = math.radians(azimuth)
        elevation_rad = math.radians(elevation)
        
        # Head shadow effect
        if ear == 'left':
            shadow_factor = max(0.1, (1.0 + math.cos(azimuth_rad)) * 0.5)
        else:
            shadow_factor = max(0.1, (1.0 - math.cos(azimuth_rad)) * 0.5)
            
        # Time delay based on head size
        head_radius = 0.0875  # Average head radius in meters
        if ear == 'left':
            delay_samples = int((head_radius * (1 + math.sin(azimuth_rad)) / 343.0) * self.sample_rate)
        else:
            delay_samples = int((head_radius * (1 - math.sin(azimuth_rad)) / 343.0) * self.sample_rate)
            
        delay_samples = max(0, min(delay_samples, self.filter_length - 10))
        
        # Generate impulse response
        for i in range(self.filter_length):
            if i == delay_samples:
                ir[i] = shadow_factor
            elif i == delay_samples + 1:
                ir[i] = shadow_factor * 0.3  # Simple reflection
                
        return ir
        
    def process_audio(self, audio_sample, azimuth, elevation):
        """Process audio sample with HRTF"""
        # Find closest HRTF data
        closest_key = self._find_closest_hrtf(azimuth, elevation)
        
        if closest_key not in self.hrtf_data:
            return (audio_sample, audio_sample)  # No processing
            
        hrtf = self.hrtf_data[closest_key]
        
        # Convolve with HRTF (simplified - single sample)
        left_output = audio_sample * hrtf['left'][0]
        right_output = audio_sample * hrtf['right'][0]
        
        return (left_output, right_output)
        
    def _find_closest_hrtf(self, azimuth, elevation):
        """Find closest HRTF data for given angles"""
        # Quantize to available angles
        azimuth_q = round(azimuth / 15) * 15
        elevation_q = round(elevation / 15) * 15
        
        # Clamp to valid ranges
        azimuth_q = azimuth_q % 360
        elevation_q = max(-90, min(90, elevation_q))
        
        return (azimuth_q, elevation_q)

class ReverbProcessor:
    """Environmental reverb processor"""
    
    def __init__(self):
        self.delay_lines = []
        self.feedback_gains = []
        self.output_gains = []
        
        # Initialize delay lines for reverb
        delay_times = [0.03, 0.05, 0.07, 0.09, 0.11, 0.13]  # seconds
        sample_rate = 44100
        
        for delay_time in delay_times:
            delay_samples = int(delay_time * sample_rate)
            delay_line = deque([0.0] * delay_samples, maxlen=delay_samples)
            self.delay_lines.append(delay_line)
            self.feedback_gains.append(0.5)
            self.output_gains.append(0.3)
            
        self.wet_gain = FixedPoint(0.3)
        self.dry_gain = FixedPoint(0.7)
        
    def process(self, input_sample):
        """Process audio sample through reverb"""
        output = 0.0
        
        # Process each delay line
        for i, delay_line in enumerate(self.delay_lines):
            # Get delayed sample
            delayed = delay_line[0] if delay_line else 0.0
            
            # Add input with feedback
            new_sample = input_sample + delayed * self.feedback_gains[i]
            
            # Update delay line
            delay_line.append(new_sample)
            
            # Add to output
            output += delayed * self.output_gains[i]
            
        # Mix wet and dry signals
        wet_signal = output * float(self.wet_gain)
        dry_signal = input_sample * float(self.dry_gain)
        
        return wet_signal + dry_signal

class OcclusionProcessor:
    """Audio occlusion and obstruction processor"""
    
    def __init__(self):
        self.occlusion_rays = 8  # Number of rays for occlusion testing
        self.low_pass_cutoff = 1000.0  # Hz
        self.occlusion_strength = 0.8
        
        # Simple low-pass filter state
        self.filter_state = 0.0
        self.filter_alpha = 0.1
        
    def calculate_occlusion(self, source_pos, listener_pos, scene_geometry):
        """Calculate occlusion factor between source and listener"""
        direction = (listener_pos - source_pos).normalize()
        distance = math.sqrt(float((listener_pos - source_pos).magnitude_squared()))
        
        if distance < 0.1:
            return 0.0  # No occlusion for very close sources
            
        # Cast rays to test for occlusion
        occluded_rays = 0
        
        for i in range(self.occlusion_rays):
            # Generate ray with slight offset
            angle = (i / self.occlusion_rays) * 2 * math.pi
            offset = Vector3(
                math.cos(angle) * 0.1,
                math.sin(angle) * 0.1,
                0
            )
            
            ray_start = source_pos + offset
            ray_end = listener_pos + offset
            
            if self._ray_intersects_geometry(ray_start, ray_end, scene_geometry):
                occluded_rays += 1
                
        # Calculate occlusion factor
        occlusion_factor = occluded_rays / self.occlusion_rays
        return occlusion_factor * self.occlusion_strength
        
    def _ray_intersects_geometry(self, start, end, geometry):
        """Test if ray intersects scene geometry (simplified)"""
        # Simplified geometry intersection - real implementation would use proper ray casting
        for obj in geometry:
            if hasattr(obj, 'intersects_ray'):
                if obj.intersects_ray(start, end):
                    return True
        return False
        
    def apply_occlusion(self, audio_sample, occlusion_factor):
        """Apply occlusion effect to audio sample"""
        if occlusion_factor <= 0:
            return audio_sample
            
        # Apply low-pass filtering for occlusion
        self.filter_state += self.filter_alpha * (audio_sample - self.filter_state)
        filtered_sample = self.filter_state
        
        # Mix filtered and original based on occlusion
        return audio_sample * (1.0 - occlusion_factor) + filtered_sample * occlusion_factor

class DopplerProcessor:
    """Doppler effect processor"""
    
    def __init__(self):
        self.speed_of_sound = 343.0  # m/s
        self.previous_distance = 0.0
        self.previous_time = time.time()
        
    def calculate_doppler_shift(self, source_pos, source_vel, listener_pos, listener_vel):
        """Calculate Doppler frequency shift"""
        # Vector from source to listener
        direction = (listener_pos - source_pos).normalize()
        distance = math.sqrt(float((listener_pos - source_pos).magnitude_squared()))
        
        # Relative velocities along the line of sight
        source_velocity_los = float(source_vel.dot(direction))
        listener_velocity_los = float(listener_vel.dot(direction))
        
        # Doppler formula: f' = f * (c + vr) / (c + vs)
        # where vr is receiver velocity, vs is source velocity
        numerator = self.speed_of_sound + listener_velocity_los
        denominator = self.speed_of_sound + source_velocity_los
        
        if abs(denominator) < 0.1:  # Avoid division by zero
            return 1.0
            
        doppler_factor = numerator / denominator
        
        # Clamp to reasonable range
        return max(0.5, min(2.0, doppler_factor))

class SpatialAudioEngine:
    """Main 3D spatial audio engine"""
    
    def __init__(self, sample_rate=44100, buffer_size=512):
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        
        self.listener = AudioListener()
        self.sources = []
        
        # Audio processors
        self.hrtf_processor = HRTFProcessor()
        self.reverb_processor = ReverbProcessor()
        self.occlusion_processor = OcclusionProcessor()
        self.doppler_processor = DopplerProcessor()
        
        # Output buffer
        self.output_buffer = [(0.0, 0.0)] * buffer_size
        
        # Scene geometry for occlusion
        self.scene_geometry = []
        
    def add_source(self, source):
        """Add audio source to engine"""
        self.sources.append(source)
        
    def remove_source(self, source):
        """Remove audio source from engine"""
        if source in self.sources:
            self.sources.remove(source)
            
    def set_listener_transform(self, position, forward, up):
        """Update listener position and orientation"""
        self.listener.position = position
        self.listener.update_orientation(forward, up)
        
    def add_geometry(self, geometry):
        """Add geometry for occlusion calculations"""
        self.scene_geometry.append(geometry)
        
    def process_audio_frame(self):
        """Process one frame of audio"""
        # Clear output buffer
        for i in range(self.buffer_size):
            self.output_buffer[i] = (0.0, 0.0)
            
        # Process each active source
        for source in self.sources:
            if not source.is_playing:
                continue
                
            # Calculate spatial parameters
            spatial_params = self._calculate_spatial_parameters(source)
            
            # Process source audio
            for i in range(self.buffer_size):
                # Get source sample
                sample_index = source.playback_position + i
                if source.is_looping and sample_index >= len(source.audio_data):
                    sample_index = sample_index % len(source.audio_data)
                    
                if sample_index < len(source.audio_data):
                    mono_sample = source.get_sample(sample_index)[0]  # Use left channel as mono
                else:
                    mono_sample = 0.0
                    
                # Apply distance attenuation
                attenuated_sample = mono_sample * spatial_params['attenuation']
                
                # Apply Doppler effect
                doppler_sample = attenuated_sample * spatial_params['doppler_factor']
                
                # Apply occlusion
                occluded_sample = self.occlusion_processor.apply_occlusion(
                    doppler_sample, spatial_params['occlusion']
                )
                
                # Apply HRTF for 3D positioning
                left_sample, right_sample = self.hrtf_processor.process_audio(
                    occluded_sample, spatial_params['azimuth'], spatial_params['elevation']
                )
                
                # Apply reverb
                left_reverb = self.reverb_processor.process(left_sample)
                right_reverb = self.reverb_processor.process(right_sample)
                
                # Add to output buffer
                current_left, current_right = self.output_buffer[i]
                self.output_buffer[i] = (
                    current_left + left_reverb,
                    current_right + right_reverb
                )
                
            # Update source playback position
            source.playback_position += self.buffer_size
            if not source.is_looping and source.playback_position >= len(source.audio_data):
                source.stop()
                
        return self.output_buffer
        
    def _calculate_spatial_parameters(self, source):
        """Calculate spatial audio parameters for source"""
        # Vector from listener to source
        source_vector = source.position - self.listener.position
        distance = math.sqrt(float(source_vector.magnitude_squared()))
        
        if distance < 0.001:
            distance = 0.001  # Avoid division by zero
            
        direction = source_vector.normalize()
        
        # Calculate azimuth and elevation in listener space
        # Transform to listener coordinate system
        local_x = float(direction.dot(self.listener.right))
        local_y = float(direction.dot(self.listener.up))
        local_z = float(direction.dot(self.listener.forward))
        
        azimuth = math.degrees(math.atan2(local_x, -local_z))
        elevation = math.degrees(math.asin(max(-1, min(1, local_y))))
        
        # Normalize azimuth to [0, 360)
        if azimuth < 0:
            azimuth += 360
            
        # Calculate distance attenuation
        min_dist = float(source.min_distance)
        max_dist = float(source.max_distance)
        rolloff = float(source.rolloff_factor)
        
        if distance <= min_dist:
            attenuation = 1.0
        elif distance >= max_dist:
            attenuation = 0.0
        else:
            # Inverse distance law with rolloff
            attenuation = min_dist / (min_dist + rolloff * (distance - min_dist))
            
        # Apply volume
        attenuation *= float(source.volume) * float(self.listener.master_volume)
        
        # Calculate Doppler shift
        doppler_factor = self.doppler_processor.calculate_doppler_shift(
            source.position, source.velocity,
            self.listener.position, self.listener.velocity
        )
        
        # Calculate occlusion
        occlusion = self.occlusion_processor.calculate_occlusion(
            source.position, self.listener.position, self.scene_geometry
        )
        
        return {
            'distance': distance,
            'azimuth': azimuth,
            'elevation': elevation,
            'attenuation': attenuation,
            'doppler_factor': doppler_factor,
            'occlusion': occlusion
        }
        
    def get_output_buffer(self):
        """Get processed audio output buffer"""
        return self.output_buffer
        
    def set_reverb_parameters(self, wet_gain, dry_gain):
        """Set reverb mix parameters"""
        self.reverb_processor.wet_gain = FixedPoint(wet_gain)
        self.reverb_processor.dry_gain = FixedPoint(dry_gain)
        
    def set_master_volume(self, volume):
        """Set master volume"""
        self.listener.master_volume = FixedPoint(volume)