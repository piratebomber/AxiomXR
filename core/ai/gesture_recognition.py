"""
AI-powered Gesture Recognition and Hand Tracking
Implements machine learning-based gesture detection and prediction
"""

import math
import time
from collections import deque
from core.math.fixed_point import Vector3, FixedPoint

class HandJoint:
    """Individual hand joint with position and orientation"""
    
    def __init__(self, joint_type):
        self.type = joint_type
        self.position = Vector3(0, 0, 0)
        self.rotation = Vector3(0, 0, 0)  # Euler angles
        self.velocity = Vector3(0, 0, 0)
        self.confidence = FixedPoint(1.0)
        self.is_tracked = True

class HandSkeleton:
    """Complete hand skeleton with all joints"""
    
    JOINT_TYPES = [
        'wrist', 'thumb_cmc', 'thumb_mcp', 'thumb_ip', 'thumb_tip',
        'index_mcp', 'index_pip', 'index_dip', 'index_tip',
        'middle_mcp', 'middle_pip', 'middle_dip', 'middle_tip',
        'ring_mcp', 'ring_pip', 'ring_dip', 'ring_tip',
        'pinky_mcp', 'pinky_pip', 'pinky_dip', 'pinky_tip'
    ]
    
    def __init__(self, hand_type='right'):
        self.hand_type = hand_type  # 'left' or 'right'
        self.joints = {}
        
        # Initialize all joints
        for joint_type in self.JOINT_TYPES:
            self.joints[joint_type] = HandJoint(joint_type)
            
        self.palm_center = Vector3(0, 0, 0)
        self.palm_normal = Vector3(0, 1, 0)
        self.confidence = FixedPoint(1.0)
        self.timestamp = time.time()
        
    def get_joint(self, joint_type):
        """Get specific joint"""
        return self.joints.get(joint_type)
        
    def get_finger_joints(self, finger):
        """Get all joints for a specific finger"""
        finger_joints = []
        
        if finger == 'thumb':
            joints = ['thumb_cmc', 'thumb_mcp', 'thumb_ip', 'thumb_tip']
        elif finger == 'index':
            joints = ['index_mcp', 'index_pip', 'index_dip', 'index_tip']
        elif finger == 'middle':
            joints = ['middle_mcp', 'middle_pip', 'middle_dip', 'middle_tip']
        elif finger == 'ring':
            joints = ['ring_mcp', 'ring_pip', 'ring_dip', 'ring_tip']
        elif finger == 'pinky':
            joints = ['pinky_mcp', 'pinky_pip', 'pinky_dip', 'pinky_tip']
        else:
            return []
            
        for joint_type in joints:
            if joint_type in self.joints:
                finger_joints.append(self.joints[joint_type])
                
        return finger_joints
        
    def calculate_finger_curl(self, finger):
        """Calculate how curled a finger is (0 = straight, 1 = fully curled)"""
        joints = self.get_finger_joints(finger)
        
        if len(joints) < 3:
            return FixedPoint(0)
            
        # Calculate angles between consecutive joints
        total_curl = 0.0
        angle_count = 0
        
        for i in range(len(joints) - 2):
            joint1 = joints[i]
            joint2 = joints[i + 1]
            joint3 = joints[i + 2]
            
            # Calculate vectors
            vec1 = joint2.position - joint1.position
            vec2 = joint3.position - joint2.position
            
            # Calculate angle
            dot_product = float(vec1.dot(vec2))
            mag1 = math.sqrt(float(vec1.magnitude_squared()))
            mag2 = math.sqrt(float(vec2.magnitude_squared()))
            
            if mag1 > 0 and mag2 > 0:
                cos_angle = dot_product / (mag1 * mag2)
                cos_angle = max(-1, min(1, cos_angle))  # Clamp to valid range
                angle = math.acos(cos_angle)
                
                # Convert to curl factor (0 = straight, 1 = curled)
                curl_factor = 1.0 - (angle / math.pi)
                total_curl += curl_factor
                angle_count += 1
                
        if angle_count > 0:
            return FixedPoint(total_curl / angle_count)
        else:
            return FixedPoint(0)

class Gesture:
    """Gesture definition with recognition parameters"""
    
    def __init__(self, name):
        self.name = name
        self.finger_states = {}  # Expected finger curl states
        self.hand_orientation = None  # Expected palm orientation
        self.relative_positions = {}  # Expected relative joint positions
        self.duration_range = (0.1, 2.0)  # Min/max gesture duration
        self.confidence_threshold = FixedPoint(0.7)
        
    def set_finger_curl(self, finger, min_curl, max_curl):
        """Set expected curl range for finger"""
        self.finger_states[finger] = (min_curl, max_curl)
        
    def set_hand_orientation(self, palm_normal, tolerance=0.3):
        """Set expected hand orientation"""
        self.hand_orientation = (palm_normal, tolerance)
        
    def calculate_match_score(self, hand_skeleton):
        """Calculate how well hand skeleton matches this gesture"""
        total_score = 0.0
        component_count = 0
        
        # Check finger curl states
        for finger, (min_curl, max_curl) in self.finger_states.items():
            actual_curl = float(hand_skeleton.calculate_finger_curl(finger))
            
            if min_curl <= actual_curl <= max_curl:
                # Perfect match
                score = 1.0
            else:
                # Calculate distance from range
                if actual_curl < min_curl:
                    distance = min_curl - actual_curl
                else:
                    distance = actual_curl - max_curl
                    
                # Convert distance to score (exponential falloff)
                score = math.exp(-distance * 3.0)
                
            total_score += score
            component_count += 1
            
        # Check hand orientation
        if self.hand_orientation:
            expected_normal, tolerance = self.hand_orientation
            actual_normal = hand_skeleton.palm_normal
            
            dot_product = float(actual_normal.dot(expected_normal))
            angle_diff = math.acos(max(-1, min(1, abs(dot_product))))
            
            if angle_diff <= tolerance:
                orientation_score = 1.0
            else:
                orientation_score = math.exp(-(angle_diff - tolerance) * 2.0)
                
            total_score += orientation_score
            component_count += 1
            
        # Calculate average score
        if component_count > 0:
            return FixedPoint(total_score / component_count)
        else:
            return FixedPoint(0)

class GestureRecognizer:
    """Main gesture recognition system"""
    
    def __init__(self):
        self.gestures = {}
        self.hand_history = deque(maxlen=100)  # Store recent hand states
        self.active_gestures = {}  # Currently detected gestures
        self.gesture_callbacks = {}
        
        # Recognition parameters
        self.min_confidence = FixedPoint(0.6)
        self.temporal_smoothing = 0.8
        self.gesture_timeout = 2.0  # Seconds
        
        # Initialize common gestures
        self._initialize_common_gestures()
        
    def _initialize_common_gestures(self):
        """Initialize common hand gestures"""
        
        # Fist gesture
        fist = Gesture('fist')
        fist.set_finger_curl('thumb', 0.7, 1.0)
        fist.set_finger_curl('index', 0.8, 1.0)
        fist.set_finger_curl('middle', 0.8, 1.0)
        fist.set_finger_curl('ring', 0.8, 1.0)
        fist.set_finger_curl('pinky', 0.8, 1.0)
        self.add_gesture(fist)
        
        # Open hand gesture
        open_hand = Gesture('open_hand')
        open_hand.set_finger_curl('thumb', 0.0, 0.3)
        open_hand.set_finger_curl('index', 0.0, 0.2)
        open_hand.set_finger_curl('middle', 0.0, 0.2)
        open_hand.set_finger_curl('ring', 0.0, 0.2)
        open_hand.set_finger_curl('pinky', 0.0, 0.2)
        self.add_gesture(open_hand)
        
        # Point gesture
        point = Gesture('point')
        point.set_finger_curl('thumb', 0.5, 1.0)
        point.set_finger_curl('index', 0.0, 0.2)  # Index extended
        point.set_finger_curl('middle', 0.7, 1.0)
        point.set_finger_curl('ring', 0.7, 1.0)
        point.set_finger_curl('pinky', 0.7, 1.0)
        self.add_gesture(point)
        
        # Peace sign
        peace = Gesture('peace')
        peace.set_finger_curl('thumb', 0.5, 1.0)
        peace.set_finger_curl('index', 0.0, 0.2)  # Extended
        peace.set_finger_curl('middle', 0.0, 0.2)  # Extended
        peace.set_finger_curl('ring', 0.7, 1.0)
        peace.set_finger_curl('pinky', 0.7, 1.0)
        self.add_gesture(peace)
        
        # Thumbs up
        thumbs_up = Gesture('thumbs_up')
        thumbs_up.set_finger_curl('thumb', 0.0, 0.2)  # Thumb extended
        thumbs_up.set_finger_curl('index', 0.7, 1.0)
        thumbs_up.set_finger_curl('middle', 0.7, 1.0)
        thumbs_up.set_finger_curl('ring', 0.7, 1.0)
        thumbs_up.set_finger_curl('pinky', 0.7, 1.0)
        thumbs_up.set_hand_orientation(Vector3(0, 0, 1), 0.5)  # Palm facing forward
        self.add_gesture(thumbs_up)
        
        # OK sign
        ok_sign = Gesture('ok_sign')
        ok_sign.set_finger_curl('thumb', 0.3, 0.7)  # Partially curled
        ok_sign.set_finger_curl('index', 0.3, 0.7)  # Partially curled (touching thumb)
        ok_sign.set_finger_curl('middle', 0.0, 0.2)
        ok_sign.set_finger_curl('ring', 0.0, 0.2)
        ok_sign.set_finger_curl('pinky', 0.0, 0.2)
        self.add_gesture(ok_sign)
        
    def add_gesture(self, gesture):
        """Add gesture to recognition system"""
        self.gestures[gesture.name] = gesture
        
    def remove_gesture(self, gesture_name):
        """Remove gesture from recognition system"""
        if gesture_name in self.gestures:
            del self.gestures[gesture_name]
            
    def set_gesture_callback(self, gesture_name, callback):
        """Set callback for gesture detection"""
        self.gesture_callbacks[gesture_name] = callback
        
    def process_hand_data(self, hand_skeleton):
        """Process hand tracking data and recognize gestures"""
        if not hand_skeleton:
            return
            
        # Add to history
        self.hand_history.append({
            'skeleton': hand_skeleton,
            'timestamp': time.time()
        })
        
        # Recognize gestures
        current_time = time.time()
        recognized_gestures = {}
        
        for gesture_name, gesture in self.gestures.items():
            match_score = gesture.calculate_match_score(hand_skeleton)
            
            if float(match_score) >= float(gesture.confidence_threshold):
                # Apply temporal smoothing
                if gesture_name in self.active_gestures:
                    previous_score = self.active_gestures[gesture_name]['score']
                    smoothed_score = (float(previous_score) * self.temporal_smoothing + 
                                    float(match_score) * (1.0 - self.temporal_smoothing))
                    match_score = FixedPoint(smoothed_score)
                    
                recognized_gestures[gesture_name] = {
                    'score': match_score,
                    'timestamp': current_time,
                    'hand_type': hand_skeleton.hand_type
                }
                
        # Update active gestures
        self.active_gestures = recognized_gestures
        
        # Trigger callbacks for newly detected gestures
        for gesture_name, gesture_data in recognized_gestures.items():
            if gesture_name in self.gesture_callbacks:
                self.gesture_callbacks[gesture_name](gesture_data)
                
        # Clean up old gestures
        self._cleanup_old_gestures(current_time)
        
        return recognized_gestures
        
    def _cleanup_old_gestures(self, current_time):
        """Remove old gesture detections"""
        expired_gestures = []
        
        for gesture_name, gesture_data in self.active_gestures.items():
            if current_time - gesture_data['timestamp'] > self.gesture_timeout:
                expired_gestures.append(gesture_name)
                
        for gesture_name in expired_gestures:
            del self.active_gestures[gesture_name]
            
    def get_active_gestures(self):
        """Get currently active gestures"""
        return self.active_gestures.copy()
        
    def is_gesture_active(self, gesture_name):
        """Check if specific gesture is currently active"""
        return gesture_name in self.active_gestures

class HandTracker:
    """Hand tracking system using computer vision"""
    
    def __init__(self):
        self.is_initialized = False
        self.tracking_confidence = FixedPoint(0.8)
        self.smoothing_factor = 0.7
        
        # Previous hand states for smoothing
        self.previous_hands = {}
        
        # Tracking parameters
        self.min_detection_confidence = 0.5
        self.min_tracking_confidence = 0.5
        
    def initialize(self):
        """Initialize hand tracking system"""
        # In a real implementation, this would initialize camera and ML models
        self.is_initialized = True
        print("Hand tracking system initialized")
        
    def process_frame(self, frame_data):
        """Process camera frame and extract hand data"""
        if not self.is_initialized:
            return []
            
        # Simulate hand detection and tracking
        detected_hands = self._simulate_hand_detection(frame_data)
        
        # Apply smoothing
        smoothed_hands = self._apply_smoothing(detected_hands)
        
        return smoothed_hands
        
    def _simulate_hand_detection(self, frame_data):
        """Simulate hand detection (placeholder for real ML model)"""
        # In a real implementation, this would use MediaPipe, OpenPose, or custom ML model
        
        current_time = time.time()
        detected_hands = []
        
        # Simulate detecting one or two hands
        for hand_id in range(2):  # Max 2 hands
            if self._should_detect_hand(hand_id, current_time):
                hand_type = 'left' if hand_id == 0 else 'right'
                hand_skeleton = self._generate_simulated_hand(hand_type, current_time)
                detected_hands.append(hand_skeleton)
                
        return detected_hands
        
    def _should_detect_hand(self, hand_id, current_time):
        """Determine if hand should be detected (simulation)"""
        # Simulate intermittent hand detection
        detection_probability = 0.8 + 0.2 * math.sin(current_time * 2 + hand_id)
        return detection_probability > 0.5
        
    def _generate_simulated_hand(self, hand_type, current_time):
        """Generate simulated hand skeleton data"""
        hand_skeleton = HandSkeleton(hand_type)
        
        # Simulate hand position and orientation
        base_x = -0.2 if hand_type == 'left' else 0.2
        base_y = 0.0
        base_z = -0.5
        
        # Add some motion
        motion_x = 0.1 * math.sin(current_time * 1.5)
        motion_y = 0.05 * math.cos(current_time * 2.0)
        motion_z = 0.02 * math.sin(current_time * 0.8)
        
        hand_skeleton.palm_center = Vector3(
            base_x + motion_x,
            base_y + motion_y,
            base_z + motion_z
        )
        
        # Simulate finger positions
        self._simulate_finger_positions(hand_skeleton, current_time)
        
        # Set confidence
        hand_skeleton.confidence = FixedPoint(0.8 + 0.2 * math.sin(current_time * 3))
        hand_skeleton.timestamp = current_time
        
        return hand_skeleton
        
    def _simulate_finger_positions(self, hand_skeleton, current_time):
        """Simulate finger joint positions"""
        palm_center = hand_skeleton.palm_center
        
        # Finger base positions relative to palm
        finger_bases = {
            'thumb': Vector3(-0.03, 0, 0.02),
            'index': Vector3(-0.02, 0, -0.08),
            'middle': Vector3(0, 0, -0.09),
            'ring': Vector3(0.02, 0, -0.08),
            'pinky': Vector3(0.04, 0, -0.06)
        }
        
        # Simulate finger curl based on time (creates gesture-like motion)
        gesture_phase = math.sin(current_time * 0.5)
        
        for finger, base_offset in finger_bases.items():
            finger_joints = hand_skeleton.get_finger_joints(finger)
            
            if not finger_joints:
                continue
                
            # Calculate curl amount for this finger
            if finger == 'thumb':
                curl_amount = max(0, gesture_phase * 0.5 + 0.3)
            elif finger == 'index':
                curl_amount = max(0, gesture_phase * 0.3 + 0.1)
            else:
                curl_amount = max(0, gesture_phase * 0.7 + 0.2)
                
            # Position finger joints
            for i, joint in enumerate(finger_joints):
                # Calculate joint position based on curl
                segment_length = 0.02  # 2cm per segment
                
                if i == 0:  # Base joint
                    joint.position = palm_center + base_offset
                else:
                    # Calculate curled position
                    prev_joint = finger_joints[i - 1]
                    
                    # Curl direction (simplified)
                    curl_angle = curl_amount * math.pi * 0.3  # Max 54 degrees per joint
                    
                    direction = Vector3(0, -math.sin(curl_angle), -math.cos(curl_angle))
                    joint.position = prev_joint.position + direction * segment_length
                    
    def _apply_smoothing(self, detected_hands):
        """Apply temporal smoothing to hand tracking data"""
        smoothed_hands = []
        
        for hand in detected_hands:
            hand_key = hand.hand_type
            
            if hand_key in self.previous_hands:
                # Apply smoothing
                prev_hand = self.previous_hands[hand_key]
                smoothed_hand = self._smooth_hand_skeleton(prev_hand, hand)
            else:
                smoothed_hand = hand
                
            smoothed_hands.append(smoothed_hand)
            self.previous_hands[hand_key] = smoothed_hand
            
        return smoothed_hands
        
    def _smooth_hand_skeleton(self, prev_hand, current_hand):
        """Smooth hand skeleton between frames"""
        smoothed_hand = HandSkeleton(current_hand.hand_type)
        
        # Smooth palm center
        smoothed_hand.palm_center = self._lerp_vector3(
            prev_hand.palm_center, current_hand.palm_center, 1.0 - self.smoothing_factor
        )
        
        # Smooth joint positions
        for joint_type in HandSkeleton.JOINT_TYPES:
            if joint_type in prev_hand.joints and joint_type in current_hand.joints:
                prev_joint = prev_hand.joints[joint_type]
                current_joint = current_hand.joints[joint_type]
                
                smoothed_hand.joints[joint_type].position = self._lerp_vector3(
                    prev_joint.position, current_joint.position, 1.0 - self.smoothing_factor
                )
                
                # Smooth confidence
                smoothed_hand.joints[joint_type].confidence = FixedPoint(
                    float(prev_joint.confidence) * self.smoothing_factor +
                    float(current_joint.confidence) * (1.0 - self.smoothing_factor)
                )
                
        # Smooth overall confidence
        smoothed_hand.confidence = FixedPoint(
            float(prev_hand.confidence) * self.smoothing_factor +
            float(current_hand.confidence) * (1.0 - self.smoothing_factor)
        )
        
        smoothed_hand.timestamp = current_hand.timestamp
        
        return smoothed_hand
        
    def _lerp_vector3(self, a, b, t):
        """Linear interpolation between two Vector3"""
        return Vector3(
            float(a.x) * (1 - t) + float(b.x) * t,
            float(a.y) * (1 - t) + float(b.y) * t,
            float(a.z) * (1 - t) + float(b.z) * t
        )

class GestureAI:
    """AI system for gesture recognition and prediction"""
    
    def __init__(self):
        self.hand_tracker = HandTracker()
        self.gesture_recognizer = GestureRecognizer()
        self.is_running = False
        
        # Performance optimization
        self.adaptive_quality = True
        self.target_fps = 30
        self.current_fps = 30
        
        # Setup gesture callbacks
        self._setup_gesture_callbacks()
        
    def initialize(self):
        """Initialize AI gesture system"""
        self.hand_tracker.initialize()
        print("Gesture AI system initialized")
        
    def _setup_gesture_callbacks(self):
        """Setup callbacks for gesture detection"""
        
        def on_fist_detected(gesture_data):
            print(f"Fist detected on {gesture_data['hand_type']} hand (confidence: {gesture_data['score']:.2f})")
            
        def on_open_hand_detected(gesture_data):
            print(f"Open hand detected on {gesture_data['hand_type']} hand (confidence: {gesture_data['score']:.2f})")
            
        def on_point_detected(gesture_data):
            print(f"Point gesture detected on {gesture_data['hand_type']} hand (confidence: {gesture_data['score']:.2f})")
            
        def on_peace_detected(gesture_data):
            print(f"Peace sign detected on {gesture_data['hand_type']} hand (confidence: {gesture_data['score']:.2f})")
            
        def on_thumbs_up_detected(gesture_data):
            print(f"Thumbs up detected on {gesture_data['hand_type']} hand (confidence: {gesture_data['score']:.2f})")
            
        # Register callbacks
        self.gesture_recognizer.set_gesture_callback('fist', on_fist_detected)
        self.gesture_recognizer.set_gesture_callback('open_hand', on_open_hand_detected)
        self.gesture_recognizer.set_gesture_callback('point', on_point_detected)
        self.gesture_recognizer.set_gesture_callback('peace', on_peace_detected)
        self.gesture_recognizer.set_gesture_callback('thumbs_up', on_thumbs_up_detected)
        
    def process_frame(self, frame_data):
        """Process camera frame for gesture recognition"""
        if not self.is_running:
            return {}
            
        # Track hands
        detected_hands = self.hand_tracker.process_frame(frame_data)
        
        # Recognize gestures for each hand
        all_gestures = {}
        
        for hand_skeleton in detected_hands:
            hand_gestures = self.gesture_recognizer.process_hand_data(hand_skeleton)
            
            # Merge gestures by hand type
            hand_key = f"{hand_skeleton.hand_type}_hand"
            all_gestures[hand_key] = hand_gestures
            
        return all_gestures
        
    def start(self):
        """Start gesture recognition"""
        self.is_running = True
        print("Gesture recognition started")
        
    def stop(self):
        """Stop gesture recognition"""
        self.is_running = False
        print("Gesture recognition stopped")
        
    def add_custom_gesture(self, gesture):
        """Add custom gesture to recognition system"""
        self.gesture_recognizer.add_gesture(gesture)
        
    def get_active_gestures(self):
        """Get all currently active gestures"""
        return self.gesture_recognizer.get_active_gestures()
        
    def set_adaptive_quality(self, enabled):
        """Enable/disable adaptive quality based on performance"""
        self.adaptive_quality = enabled
        
    def update_performance_metrics(self, fps):
        """Update performance metrics for adaptive quality"""
        self.current_fps = fps
        
        if self.adaptive_quality:
            if fps < self.target_fps * 0.8:
                # Reduce quality
                self.hand_tracker.min_detection_confidence = min(0.8, self.hand_tracker.min_detection_confidence + 0.1)
            elif fps > self.target_fps * 1.1:
                # Increase quality
                self.hand_tracker.min_detection_confidence = max(0.3, self.hand_tracker.min_detection_confidence - 0.05)