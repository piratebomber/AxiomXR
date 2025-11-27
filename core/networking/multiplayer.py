"""
Multiplayer VR Networking System
Implements real-time synchronization, voice chat, and shared virtual spaces
"""

import time
import threading
import socket
import struct
import json
from collections import deque
from core.math.fixed_point import Vector3, Quaternion, FixedPoint

class NetworkMessage:
    """Network message with serialization"""
    
    MESSAGE_TYPES = {
        'USER_TRANSFORM': 0x01,
        'USER_GESTURE': 0x02,
        'OBJECT_UPDATE': 0x03,
        'VOICE_DATA': 0x04,
        'CHAT_MESSAGE': 0x05,
        'WORLD_STATE': 0x06,
        'USER_JOIN': 0x07,
        'USER_LEAVE': 0x08,
        'HEARTBEAT': 0x09,
        'SYNC_REQUEST': 0x0A
    }
    
    def __init__(self, message_type, data=None, user_id=None):
        self.type = message_type
        self.data = data or {}
        self.user_id = user_id
        self.timestamp = time.time()
        self.sequence_id = 0
        
    def serialize(self):
        """Serialize message to bytes"""
        # Create header
        header = struct.pack('BBHI', 
                           self.MESSAGE_TYPES.get(self.type, 0),
                           len(str(self.user_id)) if self.user_id else 0,
                           self.sequence_id,
                           int(self.timestamp * 1000000) & 0xFFFFFFFF)
        
        # Serialize user ID
        user_id_bytes = str(self.user_id).encode('utf-8') if self.user_id else b''
        
        # Serialize data
        data_json = json.dumps(self.data, default=self._json_serializer)
        data_bytes = data_json.encode('utf-8')
        
        # Combine all parts
        return header + user_id_bytes + data_bytes
        
    @classmethod
    def deserialize(cls, data):
        """Deserialize message from bytes"""
        if len(data) < 8:  # Minimum header size
            return None
            
        # Parse header
        msg_type, user_id_len, sequence_id, timestamp = struct.unpack('BBHI', data[:8])
        
        # Find message type name
        type_name = None
        for name, value in cls.MESSAGE_TYPES.items():
            if value == msg_type:
                type_name = name
                break
                
        if not type_name:
            return None
            
        offset = 8
        
        # Parse user ID
        user_id = None
        if user_id_len > 0:
            user_id = data[offset:offset + user_id_len].decode('utf-8')
            offset += user_id_len
            
        # Parse data
        try:
            data_json = data[offset:].decode('utf-8')
            message_data = json.loads(data_json)
        except:
            message_data = {}
            
        # Create message
        message = cls(type_name, message_data, user_id)
        message.sequence_id = sequence_id
        message.timestamp = timestamp / 1000000.0
        
        return message
        
    def _json_serializer(self, obj):
        """Custom JSON serializer for Vector3, Quaternion, etc."""
        if isinstance(obj, Vector3):
            return {'_type': 'Vector3', 'x': float(obj.x), 'y': float(obj.y), 'z': float(obj.z)}
        elif isinstance(obj, Quaternion):
            return {'_type': 'Quaternion', 'w': float(obj.w), 'x': float(obj.x), 'y': float(obj.y), 'z': float(obj.z)}
        elif isinstance(obj, FixedPoint):
            return {'_type': 'FixedPoint', 'value': float(obj)}
        else:
            return str(obj)

class NetworkUser:
    """Remote user in multiplayer session"""
    
    def __init__(self, user_id, username="Unknown"):
        self.user_id = user_id
        self.username = username
        self.position = Vector3(0, 0, 0)
        self.orientation = Quaternion()
        self.head_position = Vector3(0, 1.7, 0)
        self.head_orientation = Quaternion()
        
        # Hand tracking
        self.left_hand_position = Vector3(-0.3, 1.2, -0.3)
        self.left_hand_orientation = Quaternion()
        self.right_hand_position = Vector3(0.3, 1.2, -0.3)
        self.right_hand_orientation = Quaternion()
        
        # State
        self.is_connected = True
        self.last_update = time.time()
        self.ping = 0
        self.voice_enabled = True
        
        # Interpolation
        self.target_position = Vector3(0, 0, 0)
        self.target_orientation = Quaternion()
        self.interpolation_speed = 10.0
        
    def update_transform(self, position, orientation, head_pos=None, head_orient=None):
        """Update user transform with interpolation targets"""
        self.target_position = position
        self.target_orientation = orientation
        
        if head_pos:
            self.head_position = head_pos
        if head_orient:
            self.head_orientation = head_orient
            
        self.last_update = time.time()
        
    def interpolate_transform(self, dt):
        """Interpolate to target transform"""
        # Position interpolation
        pos_diff = self.target_position - self.position
        self.position = self.position + pos_diff * (self.interpolation_speed * dt)
        
        # Orientation interpolation (SLERP)
        self.orientation = self._slerp_quaternion(self.orientation, self.target_orientation, self.interpolation_speed * dt)
        
    def _slerp_quaternion(self, q1, q2, t):
        """Spherical linear interpolation"""
        t = min(1.0, max(0.0, t))
        
        dot = float(q1.w * q2.w + q1.x * q2.x + q1.y * q2.y + q1.z * q2.z)
        
        if dot < 0:
            q2 = Quaternion(-q2.w, -q2.x, -q2.y, -q2.z)
            dot = -dot
            
        if dot > 0.9995:
            # Linear interpolation for very close quaternions
            result = Quaternion(
                float(q1.w) + t * (float(q2.w) - float(q1.w)),
                float(q1.x) + t * (float(q2.x) - float(q1.x)),
                float(q1.y) + t * (float(q2.y) - float(q1.y)),
                float(q1.z) + t * (float(q2.z) - float(q1.z))
            )
            return result.normalize()
            
        # Spherical interpolation
        import math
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

class VoiceChat:
    """Voice chat system for multiplayer VR"""
    
    def __init__(self):
        self.is_enabled = False
        self.sample_rate = 16000  # 16kHz for voice
        self.channels = 1  # Mono
        self.buffer_size = 1024
        
        # Audio buffers
        self.input_buffer = deque(maxlen=10)
        self.output_buffers = {}  # Per-user output buffers
        
        # Voice activity detection
        self.vad_threshold = 0.01
        self.is_speaking = False
        
        # Spatial audio
        self.spatial_audio = True
        self.max_voice_distance = 50.0
        
    def initialize(self):
        """Initialize voice chat system"""
        # In real implementation, would initialize audio devices
        self.is_enabled = True
        print("Voice chat initialized")
        
    def process_input_audio(self, audio_data):
        """Process microphone input"""
        if not self.is_enabled:
            return None
            
        # Voice activity detection
        audio_level = self._calculate_audio_level(audio_data)
        self.is_speaking = audio_level > self.vad_threshold
        
        if self.is_speaking:
            # Compress audio for network transmission
            compressed_data = self._compress_audio(audio_data)
            return compressed_data
            
        return None
        
    def process_received_voice(self, user_id, voice_data, user_position, listener_position):
        """Process received voice data from remote user"""
        if not self.is_enabled or user_id not in self.output_buffers:
            return
            
        # Decompress audio
        audio_data = self._decompress_audio(voice_data)
        
        # Apply spatial audio if enabled
        if self.spatial_audio:
            audio_data = self._apply_spatial_voice(audio_data, user_position, listener_position)
            
        # Add to output buffer
        self.output_buffers[user_id].extend(audio_data)
        
    def _calculate_audio_level(self, audio_data):
        """Calculate RMS audio level"""
        if not audio_data:
            return 0.0
            
        sum_squares = sum(sample * sample for sample in audio_data)
        rms = (sum_squares / len(audio_data)) ** 0.5
        
        return rms
        
    def _compress_audio(self, audio_data):
        """Compress audio for network transmission"""
        # Simplified compression - real implementation would use Opus or similar
        # Quantize to 8-bit
        compressed = []
        for sample in audio_data:
            quantized = int(sample * 127)
            quantized = max(-128, min(127, quantized))
            compressed.append(quantized)
            
        return bytes(compressed)
        
    def _decompress_audio(self, compressed_data):
        """Decompress received audio data"""
        # Decompress from 8-bit
        audio_data = []
        for byte_val in compressed_data:
            # Convert signed byte to float
            if byte_val > 127:
                byte_val -= 256
            sample = byte_val / 127.0
            audio_data.append(sample)
            
        return audio_data
        
    def _apply_spatial_voice(self, audio_data, speaker_pos, listener_pos):
        """Apply spatial audio effects to voice"""
        # Calculate distance and direction
        distance_vec = speaker_pos - listener_pos
        distance = (float(distance_vec.magnitude_squared())) ** 0.5
        
        if distance > self.max_voice_distance:
            return [0.0] * len(audio_data)  # Too far to hear
            
        # Distance attenuation
        attenuation = 1.0 / (1.0 + distance * 0.1)
        
        # Apply attenuation
        spatialized_audio = [sample * attenuation for sample in audio_data]
        
        return spatialized_audio
        
    def add_user(self, user_id):
        """Add user to voice chat"""
        self.output_buffers[user_id] = deque(maxlen=100)
        
    def remove_user(self, user_id):
        """Remove user from voice chat"""
        if user_id in self.output_buffers:
            del self.output_buffers[user_id]

class WorldSynchronizer:
    """Synchronizes shared world state between clients"""
    
    def __init__(self):
        self.world_objects = {}
        self.object_ownership = {}  # Which user owns which objects
        self.sync_frequency = 20  # Hz
        self.last_sync = 0
        
        # Conflict resolution
        self.authority_server = True  # Server has authority
        
    def add_object(self, object_id, object_data, owner_id=None):
        """Add object to synchronized world"""
        self.world_objects[object_id] = {
            'data': object_data,
            'last_update': time.time(),
            'version': 1
        }
        
        if owner_id:
            self.object_ownership[object_id] = owner_id
            
    def update_object(self, object_id, object_data, user_id=None):
        """Update synchronized object"""
        if object_id not in self.world_objects:
            return False
            
        # Check ownership
        if object_id in self.object_ownership:
            if self.object_ownership[object_id] != user_id:
                return False  # Not authorized to update
                
        # Update object
        self.world_objects[object_id]['data'] = object_data
        self.world_objects[object_id]['last_update'] = time.time()
        self.world_objects[object_id]['version'] += 1
        
        return True
        
    def get_world_state(self):
        """Get current world state for synchronization"""
        return {
            'objects': self.world_objects.copy(),
            'timestamp': time.time()
        }
        
    def apply_world_state(self, world_state):
        """Apply received world state"""
        if not world_state or 'objects' not in world_state:
            return
            
        for object_id, object_info in world_state['objects'].items():
            if object_id not in self.world_objects:
                # New object
                self.world_objects[object_id] = object_info
            else:
                # Check version for conflict resolution
                local_version = self.world_objects[object_id].get('version', 0)
                remote_version = object_info.get('version', 0)
                
                if remote_version > local_version:
                    # Remote version is newer
                    self.world_objects[object_id] = object_info
                    
    def should_sync(self):
        """Check if world state should be synchronized"""
        current_time = time.time()
        return (current_time - self.last_sync) >= (1.0 / self.sync_frequency)
        
    def mark_synced(self):
        """Mark that synchronization occurred"""
        self.last_sync = time.time()

class MultiplayerClient:
    """Multiplayer VR client"""
    
    def __init__(self, user_id, username="Player"):
        self.user_id = user_id
        self.username = username
        self.is_connected = False
        
        # Network
        self.socket = None
        self.server_address = None
        self.receive_thread = None
        self.send_queue = deque()
        
        # Users and world
        self.remote_users = {}
        self.voice_chat = VoiceChat()
        self.world_sync = WorldSynchronizer()
        
        # Local state
        self.local_position = Vector3(0, 0, 0)
        self.local_orientation = Quaternion()
        self.local_head_pos = Vector3(0, 1.7, 0)
        self.local_head_orient = Quaternion()
        
        # Network stats
        self.bytes_sent = 0
        self.bytes_received = 0
        self.messages_sent = 0
        self.messages_received = 0
        
        # Update timing
        self.last_transform_send = 0
        self.transform_send_rate = 30  # Hz
        
    def connect(self, server_host, server_port):
        """Connect to multiplayer server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((server_host, server_port))
            self.server_address = (server_host, server_port)
            
            # Start receive thread
            self.receive_thread = threading.Thread(target=self._receive_loop)
            self.receive_thread.daemon = True
            self.receive_thread.start()
            
            # Send join message
            join_msg = NetworkMessage('USER_JOIN', {
                'username': self.username,
                'position': self.local_position,
                'orientation': self.local_orientation
            }, self.user_id)
            
            self._send_message(join_msg)
            
            self.is_connected = True
            self.voice_chat.initialize()
            
            print(f"Connected to server {server_host}:{server_port}")
            return True
            
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from server"""
        if not self.is_connected:
            return
            
        # Send leave message
        leave_msg = NetworkMessage('USER_LEAVE', {}, self.user_id)
        self._send_message(leave_msg)
        
        self.is_connected = False
        
        if self.socket:
            self.socket.close()
            
        print("Disconnected from server")
        
    def update(self, dt):
        """Update multiplayer client"""
        if not self.is_connected:
            return
            
        # Send transform updates
        self._send_transform_update()
        
        # Update remote users
        self._update_remote_users(dt)
        
        # Process send queue
        self._process_send_queue()
        
        # Sync world state
        if self.world_sync.should_sync():
            self._send_world_sync()
            
    def _send_transform_update(self):
        """Send local transform to server"""
        current_time = time.time()
        
        if (current_time - self.last_transform_send) < (1.0 / self.transform_send_rate):
            return
            
        transform_msg = NetworkMessage('USER_TRANSFORM', {
            'position': self.local_position,
            'orientation': self.local_orientation,
            'head_position': self.local_head_pos,
            'head_orientation': self.local_head_orient
        }, self.user_id)
        
        self._send_message(transform_msg)
        self.last_transform_send = current_time
        
    def _update_remote_users(self, dt):
        """Update remote user interpolation"""
        current_time = time.time()
        
        # Remove disconnected users
        disconnected_users = []
        for user_id, user in self.remote_users.items():
            if (current_time - user.last_update) > 5.0:  # 5 second timeout
                disconnected_users.append(user_id)
            else:
                user.interpolate_transform(dt)
                
        for user_id in disconnected_users:
            self._remove_user(user_id)
            
    def _send_message(self, message):
        """Send message to server"""
        self.send_queue.append(message)
        
    def _process_send_queue(self):
        """Process outgoing message queue"""
        while self.send_queue and self.is_connected:
            message = self.send_queue.popleft()
            
            try:
                data = message.serialize()
                
                # Send message length first
                length_header = struct.pack('I', len(data))
                self.socket.send(length_header)
                self.socket.send(data)
                
                self.bytes_sent += len(data) + 4
                self.messages_sent += 1
                
            except Exception as e:
                print(f"Failed to send message: {e}")
                self.disconnect()
                break
                
    def _receive_loop(self):
        """Network receive loop"""
        while self.is_connected:
            try:
                # Receive message length
                length_data = self._receive_exact(4)
                if not length_data:
                    break
                    
                message_length = struct.unpack('I', length_data)[0]
                
                # Receive message data
                message_data = self._receive_exact(message_length)
                if not message_data:
                    break
                    
                # Deserialize message
                message = NetworkMessage.deserialize(message_data)
                if message:
                    self._handle_received_message(message)
                    
                self.bytes_received += message_length + 4
                self.messages_received += 1
                
            except Exception as e:
                print(f"Receive error: {e}")
                break
                
        self.disconnect()
        
    def _receive_exact(self, num_bytes):
        """Receive exact number of bytes"""
        data = b''
        while len(data) < num_bytes:
            chunk = self.socket.recv(num_bytes - len(data))
            if not chunk:
                return None
            data += chunk
        return data
        
    def _handle_received_message(self, message):
        """Handle received network message"""
        if message.type == 'USER_TRANSFORM':
            self._handle_user_transform(message)
        elif message.type == 'USER_JOIN':
            self._handle_user_join(message)
        elif message.type == 'USER_LEAVE':
            self._handle_user_leave(message)
        elif message.type == 'VOICE_DATA':
            self._handle_voice_data(message)
        elif message.type == 'WORLD_STATE':
            self._handle_world_state(message)
        elif message.type == 'CHAT_MESSAGE':
            self._handle_chat_message(message)
            
    def _handle_user_transform(self, message):
        """Handle user transform update"""
        user_id = message.user_id
        
        if user_id == self.user_id:
            return  # Ignore own messages
            
        if user_id not in self.remote_users:
            self.remote_users[user_id] = NetworkUser(user_id)
            self.voice_chat.add_user(user_id)
            
        user = self.remote_users[user_id]
        
        # Parse transform data
        data = message.data
        position = self._parse_vector3(data.get('position'))
        orientation = self._parse_quaternion(data.get('orientation'))
        head_pos = self._parse_vector3(data.get('head_position'))
        head_orient = self._parse_quaternion(data.get('head_orientation'))
        
        user.update_transform(position, orientation, head_pos, head_orient)
        
    def _handle_user_join(self, message):
        """Handle user join"""
        user_id = message.user_id
        username = message.data.get('username', 'Unknown')
        
        if user_id != self.user_id:
            self.remote_users[user_id] = NetworkUser(user_id, username)
            self.voice_chat.add_user(user_id)
            print(f"User {username} joined")
            
    def _handle_user_leave(self, message):
        """Handle user leave"""
        user_id = message.user_id
        self._remove_user(user_id)
        
    def _handle_voice_data(self, message):
        """Handle voice chat data"""
        user_id = message.user_id
        voice_data = message.data.get('audio_data')
        
        if user_id in self.remote_users and voice_data:
            user_pos = self.remote_users[user_id].head_position
            self.voice_chat.process_received_voice(user_id, voice_data, user_pos, self.local_head_pos)
            
    def _handle_world_state(self, message):
        """Handle world state synchronization"""
        world_state = message.data
        self.world_sync.apply_world_state(world_state)
        
    def _handle_chat_message(self, message):
        """Handle chat message"""
        user_id = message.user_id
        text = message.data.get('text', '')
        
        username = "Unknown"
        if user_id in self.remote_users:
            username = self.remote_users[user_id].username
            
        print(f"[Chat] {username}: {text}")
        
    def _remove_user(self, user_id):
        """Remove user from session"""
        if user_id in self.remote_users:
            username = self.remote_users[user_id].username
            del self.remote_users[user_id]
            self.voice_chat.remove_user(user_id)
            print(f"User {username} left")
            
    def _parse_vector3(self, data):
        """Parse Vector3 from network data"""
        if isinstance(data, dict) and data.get('_type') == 'Vector3':
            return Vector3(data['x'], data['y'], data['z'])
        return Vector3(0, 0, 0)
        
    def _parse_quaternion(self, data):
        """Parse Quaternion from network data"""
        if isinstance(data, dict) and data.get('_type') == 'Quaternion':
            return Quaternion(data['w'], data['x'], data['y'], data['z'])
        return Quaternion()
        
    def _send_world_sync(self):
        """Send world synchronization"""
        world_state = self.world_sync.get_world_state()
        
        sync_msg = NetworkMessage('WORLD_STATE', world_state, self.user_id)
        self._send_message(sync_msg)
        
        self.world_sync.mark_synced()
        
    def send_chat_message(self, text):
        """Send chat message"""
        chat_msg = NetworkMessage('CHAT_MESSAGE', {'text': text}, self.user_id)
        self._send_message(chat_msg)
        
    def send_voice_data(self, audio_data):
        """Send voice chat data"""
        compressed_audio = self.voice_chat.process_input_audio(audio_data)
        
        if compressed_audio:
            voice_msg = NetworkMessage('VOICE_DATA', {'audio_data': compressed_audio}, self.user_id)
            self._send_message(voice_msg)
            
    def update_local_transform(self, position, orientation, head_pos=None, head_orient=None):
        """Update local user transform"""
        self.local_position = position
        self.local_orientation = orientation
        
        if head_pos:
            self.local_head_pos = head_pos
        if head_orient:
            self.local_head_orient = head_orient
            
    def get_remote_users(self):
        """Get all remote users"""
        return self.remote_users.copy()
        
    def get_network_stats(self):
        """Get network statistics"""
        return {
            'bytes_sent': self.bytes_sent,
            'bytes_received': self.bytes_received,
            'messages_sent': self.messages_sent,
            'messages_received': self.messages_received,
            'connected_users': len(self.remote_users),
            'is_connected': self.is_connected
        }