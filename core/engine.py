"""
VR Engine Core - Main rendering and update loop
Handles scene management, rendering pipeline, and frame timing
"""

import time
import math
from core.math.fixed_point import Vector3, Matrix4, Quaternion
from core.rendering.rasterizer import SoftwareRasterizer, Mesh
from core.rendering.distortion import DistortionCorrection
from core.rendering.advanced import FoveatedRenderer, AsyncTimewarp, MotionPrediction
from drivers.hmd_driver import HMDManager
from utils.performance import PerformanceMonitor, FramePacer, cpu_profiler, profile

class Camera:
    """VR Camera with stereo rendering support"""
    def __init__(self):
        self.position = Vector3(0, 0, 0)
        self.rotation = Quaternion()
        self.fov = 90.0  # Field of view in degrees
        self.near_plane = 0.1
        self.far_plane = 1000.0
        self.ipd = 0.064  # Interpupillary distance in meters
        
    def get_view_matrix(self, eye_offset=0):
        """Get view matrix for left/right eye"""
        eye_pos = self.position + Vector3(eye_offset, 0, 0)
        target = eye_pos + Vector3(0, 0, -1)  # Looking forward
        up = Vector3(0, 1, 0)
        return Matrix4.look_at(eye_pos, target, up)
        
    def get_projection_matrix(self, aspect_ratio):
        """Get projection matrix"""
        return Matrix4.perspective(self.fov, aspect_ratio, self.near_plane, self.far_plane)

class Scene:
    """3D Scene containing objects"""
    def __init__(self):
        self.objects = []
        self.lights = []
        
    def add_object(self, obj):
        """Add object to scene"""
        self.objects.append(obj)
        
    def update(self, delta_time):
        """Update scene objects"""
        for obj in self.objects:
            obj.update(delta_time)

class SceneObject:
    """Basic scene object"""
    def __init__(self, mesh):
        self.mesh = mesh
        self.position = Vector3(0, 0, 0)
        self.rotation = Quaternion()
        self.scale = Vector3(1, 1, 1)
        
    def get_transform_matrix(self):
        """Get object transformation matrix"""
        # For simplicity, just return identity with translation
        matrix = Matrix4()
        matrix.m[0][3] = self.position.x
        matrix.m[1][3] = self.position.y
        matrix.m[2][3] = self.position.z
        return matrix
        
    def update(self, delta_time):
        """Update object (override in subclasses)"""
        pass

class VREngine:
    """Main VR Engine with comprehensive VR pipeline"""
    def __init__(self):
        self.camera = Camera()
        self.scene = Scene()
        self.left_rasterizer = None
        self.right_rasterizer = None
        self.distortion = DistortionCorrection()
        self.frame_data = {}
        self.last_frame_time = 0
        
        # HMD integration
        self.hmd_manager = HMDManager()
        
        # Performance systems
        self.performance_monitor = PerformanceMonitor()
        self.frame_pacer = FramePacer(90)  # 90 Hz target
        self.frame_count = 0
        self.fps_counter = 0
        self.last_fps_time = 0
        
        # Advanced rendering features
        self.foveated_rendering = FoveatedRenderer()
        self.async_timewarp = AsyncTimewarp()
        self.prediction_system = MotionPrediction()
        
        # Rendering optimizations
        self.enable_foveated_rendering = True
        self.enable_async_timewarp = True
        self.enable_motion_prediction = True
        
        # Initialize extensions if method exists
        if hasattr(self, '__init_extensions__'):
            self.__init_extensions__()
        
    def initialize(self):
        """Initialize the comprehensive VR engine"""
        # Initialize HMD system
        if not self.hmd_manager.initialize():
            print("Warning: HMD manager failed to initialize")
        
        # Detect and connect to HMDs
        detected_hmds = self.hmd_manager.detect_hmds()
        if detected_hmds:
            print(f"Detected {len(detected_hmds)} HMD(s)")
            
            # Get display properties from active HMD
            display_props = self.hmd_manager.get_display_properties()
            eye_width = display_props.get('width', 1080)
            eye_height = display_props.get('height', 1200)
        else:
            print("No HMDs detected, using default resolution")
            eye_width, eye_height = 1080, 1200
        
        # Create stereo rasterizers with HMD resolution
        self.left_rasterizer = SoftwareRasterizer(eye_width, eye_height)
        self.right_rasterizer = SoftwareRasterizer(eye_width, eye_height)
        
        # Initialize distortion correction
        self.distortion.initialize(eye_width, eye_height)
        
        # Initialize advanced rendering systems
        self.foveated_rendering.initialize(eye_width, eye_height)
        self.async_timewarp.initialize()
        self.prediction_system.initialize()
        
        # Create test scene
        self._create_test_scene()
        
        print(f"VR Engine initialized - Resolution: {eye_width}x{eye_height}")
        
    def _create_test_scene(self):
        """Create a test scene with some objects"""
        # Add a rotating cube
        cube_mesh = Mesh.create_cube()
        cube_obj = RotatingCube(cube_mesh)
        cube_obj.position = Vector3(0, 0, -5)
        self.scene.add_object(cube_obj)
        
        # Add more cubes for depth testing
        for i in range(3):
            cube = SceneObject(Mesh.create_cube())
            cube.position = Vector3(i * 3 - 3, 0, -8 - i * 2)
            self.scene.add_object(cube)
        
    @profile("engine_update")
    def update(self, current_time):
        """Update engine state with performance monitoring"""
        self.performance_monitor.begin_frame()
        
        delta_time = current_time - self.last_frame_time
        self.last_frame_time = current_time
        
        # Update HMD tracking
        tracking_data = self.hmd_manager.get_tracking_data()
        if tracking_data:
            self._update_camera_from_tracking(tracking_data)
        
        # Motion prediction for low latency
        predicted_pose = self.prediction_system.predict_pose(tracking_data, delta_time)
        if predicted_pose:
            self._apply_predicted_pose(predicted_pose)
        
        # Update scene
        self.scene.update(delta_time)
        
        # Update FPS counter
        self.frame_count += 1
        if current_time - self.last_fps_time >= 1.0:
            self.fps_counter = self.frame_count
            self.frame_count = 0
            self.last_fps_time = current_time
            
    @profile("engine_render")
    def render(self):
        """Render stereo frames with advanced VR features"""
        self.performance_monitor.begin_render()
        
        # Get eye tracking data for foveated rendering
        eye_tracking = self._get_eye_tracking_data()
        
        # Render left eye with optional foveated rendering
        if self.enable_foveated_rendering:
            self._render_eye_foveated(self.left_rasterizer, -self.camera.ipd / 2, 'left', eye_tracking)
        else:
            self._render_eye(self.left_rasterizer, -self.camera.ipd / 2)
        
        # Render right eye with optional foveated rendering
        if self.enable_foveated_rendering:
            self._render_eye_foveated(self.right_rasterizer, self.camera.ipd / 2, 'right', eye_tracking)
        else:
            self._render_eye(self.right_rasterizer, self.camera.ipd / 2)
        
        self.performance_monitor.end_render()
        self.performance_monitor.begin_present()
        
        # Apply distortion correction
        left_corrected = self.distortion.apply_distortion(self.left_rasterizer.get_framebuffer())
        right_corrected = self.distortion.apply_distortion(self.right_rasterizer.get_framebuffer())
        
        # Apply async timewarp for reduced latency
        if self.enable_async_timewarp:
            left_timewarped = self.async_timewarp.apply_timewarp(left_corrected, 'left')
            right_timewarped = self.async_timewarp.apply_timewarp(right_corrected, 'right')
        else:
            left_timewarped = left_corrected
            right_timewarped = right_corrected
        
        # Submit frames to HMD
        if self.hmd_manager.get_active_driver():
            self.hmd_manager.submit_stereo_frame(left_timewarped, right_timewarped)
        
        # Store frame data
        self.frame_data = {
            'left_eye': left_timewarped,
            'right_eye': right_timewarped,
            'fps': self.fps_counter,
            'timestamp': time.time(),
            'performance': self.performance_monitor.get_performance_stats()
        }
        
        self.performance_monitor.end_present()
        self.performance_monitor.end_frame()
        
        # Frame pacing for consistent 90Hz
        self.frame_pacer.wait_for_next_frame()
        
    def _render_eye(self, rasterizer, eye_offset):
        """Render scene for one eye"""
        # Clear framebuffer
        rasterizer.clear((32, 32, 64, 255))  # Dark blue background
        
        # Get camera matrices
        view_matrix = self.camera.get_view_matrix(eye_offset)
        proj_matrix = self.camera.get_projection_matrix(16.0/9.0)  # Aspect ratio
        
        # Render all scene objects
        for obj in self.scene.objects:
            self._render_object(rasterizer, obj, view_matrix, proj_matrix)
            
    def _render_object(self, rasterizer, obj, view_matrix, proj_matrix):
        """Render a single object"""
        # Get object transform
        model_matrix = obj.get_transform_matrix()
        
        # Transform vertices and render triangles
        for triangle in obj.mesh.triangles:
            # Transform vertices
            transformed_triangle = self._transform_triangle(triangle, model_matrix, view_matrix, proj_matrix)
            
            # Render triangle
            rasterizer.draw_triangle(transformed_triangle)
            
    def _transform_triangle(self, triangle, model_matrix, view_matrix, proj_matrix):
        """Transform triangle vertices through the pipeline"""
        from core.rendering.rasterizer import Triangle, Vertex
        
        transformed_vertices = []
        
        for vertex in triangle.vertices:
            # Model -> World -> View -> Projection
            pos = model_matrix.transform_vector(vertex.position)
            pos = view_matrix.transform_vector(pos)
            pos = proj_matrix.transform_vector(pos)
            
            # Create new vertex with transformed position
            new_vertex = Vertex(pos, vertex.normal, vertex.uv, vertex.color)
            transformed_vertices.append(new_vertex)
            
        return Triangle(transformed_vertices[0], transformed_vertices[1], transformed_vertices[2])
        
    def get_frame_data(self):
        """Get current frame data for display"""
        return self.frame_data
        
    def shutdown(self):
        """Shutdown the engine"""
        print("VR Engine shutdown")

class RotatingCube(SceneObject):
    """A cube that rotates automatically"""
    def __init__(self, mesh):
        super().__init__(mesh)
        self.rotation_speed = 1.0  # radians per second
        
    def update(self, delta_time):
        """Rotate the cube"""
        # Simple rotation around Y axis
        angle = self.rotation_speed * delta_time
        # For simplicity, we'll just update position slightly to show animation
        import math
        self.position.x = Vector3(math.sin(time.time()) * 2).x