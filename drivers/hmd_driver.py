"""
HMD (Head-Mounted Display) driver system
Handles communication with VR headsets and display devices
"""

import ctypes
from ctypes import wintypes
import sys
import time
import threading
from core.math.fixed_point import Vector3, Quaternion

class HMDDriver:
    """Base HMD driver interface"""
    
    def __init__(self):
        self.device_info = {}
        self.is_connected = False
        self.display_properties = {}
        self.tracking_data = None
        
    def initialize(self):
        """Initialize HMD driver"""
        return True
        
    def connect(self):
        """Connect to HMD device"""
        return True
        
    def get_display_properties(self):
        """Get HMD display properties"""
        return self.display_properties
        
    def get_tracking_data(self):
        """Get current tracking data"""
        return self.tracking_data
        
    def submit_frame(self, eye, frame_data):
        """Submit frame to HMD"""
        return True
        
    def disconnect(self):
        """Disconnect from HMD"""
        self.is_connected = False

class OpenVRDriver(HMDDriver):
    """OpenVR-compatible driver implementation"""
    
    def __init__(self):
        super().__init__()
        self.openvr_lib = None
        self.vr_system = None
        self.compositor = None
        
    def initialize(self):
        """Initialize OpenVR driver"""
        try:
            # Load OpenVR library
            if sys.platform.startswith('win'):
                self.openvr_lib = ctypes.CDLL("openvr_api.dll")
            elif sys.platform.startswith('linux'):
                self.openvr_lib = ctypes.CDLL("libopenvr_api.so")
            elif sys.platform.startswith('darwin'):
                self.openvr_lib = ctypes.CDLL("libopenvr_api.dylib")
            
            if not self.openvr_lib:
                raise Exception("Failed to load OpenVR library")
            
            # Set up function prototypes
            self._setup_openvr_prototypes()
            
            # Initialize VR system
            error_code = ctypes.c_int()
            self.vr_system = self.openvr_lib.VR_Init(
                ctypes.byref(error_code), 1  # VRApplication_Scene
            )
            
            if error_code.value != 0:
                raise Exception(f"VR_Init failed with error: {error_code.value}")
            
            # Get compositor
            self.compositor = self.openvr_lib.VRCompositor()
            
            print("OpenVR driver initialized")
            return True
            
        except Exception as e:
            print(f"Failed to initialize OpenVR driver: {e}")
            # Fall back to simulation mode
            return self._initialize_simulation()
            
    def _setup_openvr_prototypes(self):
        """Set up OpenVR function prototypes"""
        self.openvr_lib.VR_Init.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int]
        self.openvr_lib.VR_Init.restype = ctypes.c_void_p
        
        self.openvr_lib.VR_Shutdown.argtypes = []
        self.openvr_lib.VR_Shutdown.restype = None
        
    def _initialize_simulation(self):
        """Initialize simulation mode when OpenVR is not available"""
        self.display_properties = {
            'width': 1080,
            'height': 1200,
            'refresh_rate': 90,
            'fov': 110,
            'ipd': 0.064
        }
        
        # Start simulation thread
        self.sim_thread = threading.Thread(target=self._simulation_loop)
        self.sim_thread.daemon = True
        self.sim_thread.start()
        
        print("OpenVR simulation mode initialized")
        return True
        
    def _simulation_loop(self):
        """Simulation loop for tracking data"""
        start_time = time.time()
        
        while self.is_connected:
            current_time = time.time() - start_time
            
            # Simulate head movement
            self.tracking_data = {
                'position': Vector3(
                    0.1 * math.sin(current_time * 0.5),
                    1.7,  # Average head height
                    0.1 * math.cos(current_time * 0.3)
                ),
                'orientation': Quaternion(
                    math.cos(current_time * 0.1),
                    0.1 * math.sin(current_time * 0.2),
                    0.1 * math.sin(current_time * 0.15),
                    0.1 * math.sin(current_time * 0.25)
                ).normalize(),
                'timestamp': time.time()
            }
            
            time.sleep(1.0 / 90.0)  # 90 Hz update rate
            
    def connect(self):
        """Connect to OpenVR HMD"""
        try:
            if self.vr_system:
                # Get HMD properties
                self._get_hmd_properties()
            
            self.is_connected = True
            print("Connected to OpenVR HMD")
            return True
            
        except Exception as e:
            print(f"Failed to connect to OpenVR HMD: {e}")
            return False
            
    def _get_hmd_properties(self):
        """Get HMD display properties from OpenVR"""
        # Get render target size
        width = ctypes.c_uint32()
        height = ctypes.c_uint32()
        
        if hasattr(self.openvr_lib, 'VRSystem_GetRecommendedRenderTargetSize'):
            self.openvr_lib.VRSystem_GetRecommendedRenderTargetSize(
                ctypes.byref(width), ctypes.byref(height)
            )
            
            self.display_properties = {
                'width': width.value,
                'height': height.value,
                'refresh_rate': 90,
                'fov': 110,
                'ipd': 0.064
            }
        
    def submit_frame(self, eye, frame_data):
        """Submit frame to OpenVR compositor"""
        if not self.is_connected:
            return False
        
        try:
            if self.compositor:
                # Convert frame data to OpenVR texture format
                texture = self._create_openvr_texture(frame_data)
                
                # Submit to compositor
                eye_id = 0 if eye == 'left' else 1
                result = self.openvr_lib.VRCompositor_Submit(eye_id, texture)
                
                return result == 0  # VRCompositorError_None
            
            return True  # Simulation mode
            
        except Exception as e:
            print(f"Failed to submit frame: {e}")
            return False
            
    def _create_openvr_texture(self, frame_data):
        """Create OpenVR texture from frame data"""
        # Simplified texture creation
        # Real implementation would create proper OpenGL/D3D texture
        return ctypes.c_void_p(0)
        
    def disconnect(self):
        """Disconnect from OpenVR"""
        if self.openvr_lib and self.vr_system:
            self.openvr_lib.VR_Shutdown()
        
        super().disconnect()
        print("Disconnected from OpenVR HMD")

class OculusDriver(HMDDriver):
    """Oculus SDK driver implementation"""
    
    def __init__(self):
        super().__init__()
        self.ovr_lib = None
        self.session = None
        
    def initialize(self):
        """Initialize Oculus driver"""
        try:
            # Load Oculus SDK library
            if sys.platform.startswith('win'):
                self.ovr_lib = ctypes.CDLL("LibOVR.dll")
            else:
                raise Exception("Oculus SDK only supports Windows")
            
            # Set up function prototypes
            self._setup_ovr_prototypes()
            
            # Initialize OVR
            init_params = ctypes.create_string_buffer(64)  # ovrInitParams
            result = self.ovr_lib.ovr_Initialize(init_params)
            
            if result != 0:  # ovrSuccess
                raise Exception(f"ovr_Initialize failed: {result}")
            
            # Create session
            session = ctypes.c_void_p()
            luid = ctypes.create_string_buffer(8)  # ovrGraphicsLuid
            
            result = self.ovr_lib.ovr_Create(
                ctypes.byref(session), ctypes.byref(luid)
            )
            
            if result != 0:
                raise Exception(f"ovr_Create failed: {result}")
            
            self.session = session
            
            print("Oculus driver initialized")
            return True
            
        except Exception as e:
            print(f"Failed to initialize Oculus driver: {e}")
            return self._initialize_simulation()
            
    def _setup_ovr_prototypes(self):
        """Set up Oculus SDK function prototypes"""
        self.ovr_lib.ovr_Initialize.argtypes = [ctypes.c_void_p]
        self.ovr_lib.ovr_Initialize.restype = ctypes.c_int
        
        self.ovr_lib.ovr_Create.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        self.ovr_lib.ovr_Create.restype = ctypes.c_int
        
        self.ovr_lib.ovr_Destroy.argtypes = [ctypes.c_void_p]
        self.ovr_lib.ovr_Destroy.restype = None
        
    def _initialize_simulation(self):
        """Initialize Oculus simulation mode"""
        self.display_properties = {
            'width': 1832,  # Oculus Quest 2 resolution
            'height': 1920,
            'refresh_rate': 90,
            'fov': 115,
            'ipd': 0.063
        }
        
        print("Oculus simulation mode initialized")
        return True
        
    def connect(self):
        """Connect to Oculus HMD"""
        if self.session:
            # Get HMD description
            self._get_hmd_description()
        
        self.is_connected = True
        print("Connected to Oculus HMD")
        return True
        
    def _get_hmd_description(self):
        """Get Oculus HMD description"""
        # Get HMD info from Oculus SDK
        # Simplified implementation
        pass
        
    def submit_frame(self, eye, frame_data):
        """Submit frame to Oculus compositor"""
        if not self.is_connected:
            return False
        
        try:
            if self.session:
                # Submit frame using Oculus SDK
                # Simplified implementation
                pass
            
            return True
            
        except Exception as e:
            print(f"Failed to submit Oculus frame: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from Oculus"""
        if self.ovr_lib and self.session:
            self.ovr_lib.ovr_Destroy(self.session)
            self.ovr_lib.ovr_Shutdown()
        
        super().disconnect()
        print("Disconnected from Oculus HMD")

class HMDManager:
    """HMD driver manager"""
    
    def __init__(self):
        self.drivers = []
        self.active_driver = None
        
    def initialize(self):
        """Initialize HMD manager"""
        # Register available drivers
        self.drivers = [
            OpenVRDriver(),
            OculusDriver()
        ]
        
        # Try to initialize drivers
        for driver in self.drivers:
            if driver.initialize():
                print(f"Driver {driver.__class__.__name__} initialized")
            
        return True
        
    def detect_hmds(self):
        """Detect connected HMDs"""
        detected = []
        
        for driver in self.drivers:
            try:
                if driver.connect():
                    detected.append(driver)
                    if not self.active_driver:
                        self.active_driver = driver
                        print(f"Using {driver.__class__.__name__} as active driver")
            except Exception as e:
                print(f"Driver {driver.__class__.__name__} detection failed: {e}")
        
        return detected
        
    def get_active_driver(self):
        """Get currently active HMD driver"""
        return self.active_driver
        
    def submit_stereo_frame(self, left_frame, right_frame):
        """Submit stereo frame to active HMD"""
        if not self.active_driver:
            return False
        
        success = True
        success &= self.active_driver.submit_frame('left', left_frame)
        success &= self.active_driver.submit_frame('right', right_frame)
        
        return success
        
    def get_tracking_data(self):
        """Get tracking data from active HMD"""
        if self.active_driver:
            return self.active_driver.get_tracking_data()
        return None
        
    def get_display_properties(self):
        """Get display properties from active HMD"""
        if self.active_driver:
            return self.active_driver.get_display_properties()
        return {}
        
    def shutdown(self):
        """Shutdown HMD manager"""
        for driver in self.drivers:
            try:
                driver.disconnect()
            except Exception as e:
                print(f"Error shutting down driver: {e}")
        
        self.active_driver = None
        print("HMD manager shutdown")