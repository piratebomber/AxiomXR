#!/usr/bin/env python3
"""
AxiomXR Comprehensive Demo
Demonstrates all VR/AR runtime capabilities with complex scenarios
"""

import time
import math
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from axiom_xr import AxiomXR
from core.math.fixed_point import Vector3, Quaternion
from core.rendering.rasterizer import Mesh, Triangle, Vertex

class VRDemo:
    """Comprehensive VR demonstration"""
    
    def __init__(self):
        self.runtime = AxiomXR()
        self.demo_scenes = []
        self.current_scene = 0
        self.demo_start_time = 0
        
    def initialize(self):
        """Initialize demo environment"""
        print("Initializing AxiomXR Comprehensive Demo...")
        
        if not self.runtime.initialize():
            print("Failed to initialize AxiomXR runtime")
            return False
        
        # Create demo scenes
        self._create_demo_scenes()
        
        # Set initial rendering quality
        self.runtime.engine.set_rendering_quality('medium')
        
        # Enable debug visualization
        self.runtime.engine.enable_debug_visualization(True)
        
        # Calibrate for demo user
        self.runtime.engine.calibrate_user_settings(
            ipd=64.0,  # 64mm IPD
            eye_relief=12.0,  # 12mm eye relief
            lens_distance=40.0  # 40mm lens distance
        )
        
        self.demo_start_time = time.time()
        print("Demo initialized successfully!")
        return True
        
    def _create_demo_scenes(self):
        """Create various demo scenes"""
        
        # Scene 1: Performance stress test
        scene1 = {
            'name': 'Performance Stress Test',
            'duration': 30.0,
            'description': 'High polygon count with complex motion',
            'setup': self._setup_stress_test_scene
        }
        
        # Scene 2: Foveated rendering demo
        scene2 = {
            'name': 'Foveated Rendering Demo',
            'duration': 20.0,
            'description': 'Demonstrates eye tracking and foveated rendering',
            'setup': self._setup_foveated_demo_scene
        }
        
        # Scene 3: Motion prediction showcase
        scene3 = {
            'name': 'Motion Prediction Showcase',
            'duration': 25.0,
            'description': 'Rapid head movements with prediction',
            'setup': self._setup_motion_prediction_scene
        }
        
        # Scene 4: Timewarp effectiveness
        scene4 = {
            'name': 'Async Timewarp Demo',
            'duration': 20.0,
            'description': 'High latency simulation with timewarp correction',
            'setup': self._setup_timewarp_demo_scene
        }
        
        self.demo_scenes = [scene1, scene2, scene3, scene4]
        
    def _setup_stress_test_scene(self):
        """Setup performance stress test scene"""
        print("Setting up stress test scene...")
        
        # Clear existing scene
        self.runtime.engine.scene.objects.clear()
        
        # Create multiple complex objects
        for i in range(20):
            cube_mesh = Mesh.create_cube()
            cube = ComplexRotatingCube(cube_mesh, i)
            cube.position = Vector3(
                (i % 5 - 2) * 4,
                (i // 5 - 2) * 4,
                -10 - (i * 2)
            )
            self.runtime.engine.scene.add_object(cube)
        
        # Enable all performance features
        self.runtime.engine.enable_foveated_rendering = True
        self.runtime.engine.enable_async_timewarp = True
        self.runtime.engine.enable_motion_prediction = True
        
    def _setup_foveated_demo_scene(self):
        """Setup foveated rendering demonstration"""
        print("Setting up foveated rendering demo...")
        
        self.runtime.engine.scene.objects.clear()
        
        # Create detailed scene with varying complexity
        for ring in range(5):
            for i in range(8):
                angle = (i / 8.0) * 2 * math.pi
                radius = (ring + 1) * 3
                
                cube_mesh = Mesh.create_cube()
                cube = DetailedCube(cube_mesh, ring)
                cube.position = Vector3(
                    math.cos(angle) * radius,
                    math.sin(ring * 0.5) * 2,
                    math.sin(angle) * radius - 15
                )
                self.runtime.engine.scene.add_object(cube)
        
        # Force enable foveated rendering
        self.runtime.engine.enable_foveated_rendering = True
        
    def _setup_motion_prediction_scene(self):
        """Setup motion prediction demonstration"""
        print("Setting up motion prediction demo...")
        
        self.runtime.engine.scene.objects.clear()
        
        # Create fast-moving objects
        for i in range(10):
            cube_mesh = Mesh.create_cube()
            cube = FastMovingCube(cube_mesh, i)
            cube.position = Vector3(i * 2 - 10, 0, -8)
            self.runtime.engine.scene.add_object(cube)
        
        # Enable motion prediction
        self.runtime.engine.enable_motion_prediction = True
        
    def _setup_timewarp_demo_scene(self):
        """Setup async timewarp demonstration"""
        print("Setting up timewarp demo...")
        
        self.runtime.engine.scene.objects.clear()
        
        # Create scene with high contrast patterns
        for i in range(15):
            cube_mesh = Mesh.create_cube()
            cube = HighContrastCube(cube_mesh, i)
            cube.position = Vector3(
                (i % 5 - 2) * 3,
                0,
                -5 - (i // 5) * 3
            )
            self.runtime.engine.scene.add_object(cube)
        
        # Enable timewarp
        self.runtime.engine.enable_async_timewarp = True
        
    def run_demo(self):
        """Run the comprehensive demo"""
        if not self.initialize():
            return False
        
        print(f"\\nStarting demo with {len(self.demo_scenes)} scenes...")
        
        try:
            for scene_idx, scene in enumerate(self.demo_scenes):
                print(f"\\n--- Scene {scene_idx + 1}: {scene['name']} ---")
                print(f"Description: {scene['description']}")
                print(f"Duration: {scene['duration']} seconds")
                
                # Setup scene
                scene['setup']()
                
                # Run scene
                self._run_scene(scene)
                
                # Print scene statistics
                self._print_scene_stats()
                
        except KeyboardInterrupt:
            print("\\nDemo interrupted by user")
        finally:
            self._print_final_statistics()
            self.runtime.shutdown()
            
    def _run_scene(self, scene):
        """Run a single demo scene"""
        scene_start = time.time()
        frame_count = 0
        
        while (time.time() - scene_start) < scene['duration']:
            frame_start = time.time()
            
            # Simulate head tracking data
            tracking_data = self._generate_demo_tracking_data(time.time() - scene_start)
            
            # Update engine
            self.runtime.engine.update(frame_start)
            
            # Inject tracking data
            if hasattr(self.runtime.engine, '_update_camera_from_tracking'):
                self.runtime.engine._update_camera_from_tracking(tracking_data)
            
            # Render frame
            self.runtime.engine.render()
            
            # Display frame
            self.runtime.display_manager.present_frame(self.runtime.engine.get_frame_data())
            
            # Network updates
            self.runtime.network_manager.update()
            
            frame_count += 1
            
            # Maintain target framerate
            frame_time = time.time() - frame_start
            target_time = 1.0 / 90.0
            if frame_time < target_time:
                time.sleep(target_time - frame_time)
        
        print(f"Scene completed: {frame_count} frames rendered")
        
    def _generate_demo_tracking_data(self, scene_time):
        """Generate realistic tracking data for demo"""
        # Simulate head movement patterns
        base_frequency = 0.5  # Hz
        
        # Position with natural head movement
        position = Vector3(
            0.1 * math.sin(scene_time * base_frequency * 2 * math.pi),
            1.7 + 0.05 * math.sin(scene_time * base_frequency * 4 * math.pi),
            0.1 * math.cos(scene_time * base_frequency * 1.5 * math.pi)
        )
        
        # Orientation with natural head rotation
        yaw = 0.2 * math.sin(scene_time * base_frequency * math.pi)
        pitch = 0.1 * math.sin(scene_time * base_frequency * 3 * math.pi)
        roll = 0.05 * math.sin(scene_time * base_frequency * 5 * math.pi)
        
        # Convert to quaternion
        cy = math.cos(yaw * 0.5)
        sy = math.sin(yaw * 0.5)
        cp = math.cos(pitch * 0.5)
        sp = math.sin(pitch * 0.5)
        cr = math.cos(roll * 0.5)
        sr = math.sin(roll * 0.5)
        
        orientation = Quaternion(
            cr * cp * cy + sr * sp * sy,
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy
        ).normalize()
        
        return {
            'position': position,
            'orientation': orientation,
            'confidence': 0.95 + 0.05 * math.sin(scene_time * 10),
            'timestamp': time.time()
        }
        
    def _print_scene_stats(self):
        """Print statistics for the current scene"""
        if hasattr(self.runtime.engine, 'get_performance_metrics'):
            stats = self.runtime.engine.get_performance_metrics()
            
            print("\\nScene Performance Statistics:")
            print(f"  FPS: {stats.get('fps', 0):.1f}")
            print(f"  Frame Time: {stats.get('frame_time_ms', 0):.2f}ms")
            print(f"  Motion-to-Photon Latency: {stats.get('motion_to_photon_latency', 0):.2f}ms")
            print(f"  Tracking Confidence: {stats.get('tracking_confidence', 0):.3f}")
            
            if 'average_warp_angle_degrees' in stats:
                print(f"  Average Warp Angle: {stats['average_warp_angle_degrees']:.2f}°")
            
            if 'timewarp_effectiveness' in stats:
                print(f"  Timewarp Effectiveness: {stats['timewarp_effectiveness']:.1f}%")
            
            if 'foveated_rendering_savings' in stats:
                print(f"  Foveated Rendering Savings: {stats['foveated_rendering_savings']:.1f}%")
            
            if 'prediction_accuracy' in stats:
                pred_acc = stats['prediction_accuracy']
                if isinstance(pred_acc, dict):
                    print(f"  Prediction Accuracy: {pred_acc.get('average', 0):.3f}")
        
    def _print_final_statistics(self):
        """Print final demo statistics"""
        total_time = time.time() - self.demo_start_time
        
        print("\\n" + "="*50)
        print("AXIOMXR DEMO FINAL STATISTICS")
        print("="*50)
        print(f"Total Demo Time: {total_time:.1f} seconds")
        print(f"Scenes Completed: {len(self.demo_scenes)}")
        
        if hasattr(self.runtime.engine, 'get_performance_metrics'):
            final_stats = self.runtime.engine.get_performance_metrics()
            
            print("\\nFinal Performance Metrics:")
            for key, value in final_stats.items():
                if isinstance(value, (int, float)):
                    if 'time' in key.lower() or 'latency' in key.lower():
                        print(f"  {key}: {value:.2f}ms")
                    elif 'fps' in key.lower():
                        print(f"  {key}: {value:.1f}")
                    elif 'percentage' in key.lower() or 'savings' in key.lower() or 'effectiveness' in key.lower():
                        print(f"  {key}: {value:.1f}%")
                    else:
                        print(f"  {key}: {value:.3f}")
        
        print("\\nDemo completed successfully!")

# Custom scene objects for demo

class ComplexRotatingCube:
    """Complex rotating cube with multiple motion patterns"""
    
    def __init__(self, mesh, index):
        self.mesh = mesh
        self.index = index
        self.position = Vector3(0, 0, 0)
        self.rotation = Quaternion()
        self.scale = Vector3(1, 1, 1)
        
        # Complex motion parameters
        self.rotation_speeds = [1.0 + index * 0.1, 0.7 + index * 0.05, 0.3 + index * 0.02]
        self.orbit_radius = 1.0 + index * 0.2
        self.start_time = time.time()
        
    def get_transform_matrix(self):
        """Get transformation matrix"""
        from core.math.fixed_point import Matrix4
        matrix = Matrix4()
        matrix.m[0][3] = self.position.x
        matrix.m[1][3] = self.position.y
        matrix.m[2][3] = self.position.z
        return matrix
        
    def update(self, delta_time):
        """Complex update with multiple rotation axes"""
        current_time = time.time() - self.start_time
        
        # Multi-axis rotation
        rx = current_time * self.rotation_speeds[0]
        ry = current_time * self.rotation_speeds[1]
        rz = current_time * self.rotation_speeds[2]
        
        qx = Quaternion(math.cos(rx/2), math.sin(rx/2), 0, 0)
        qy = Quaternion(math.cos(ry/2), 0, math.sin(ry/2), 0)
        qz = Quaternion(math.cos(rz/2), 0, 0, math.sin(rz/2))
        
        self.rotation = (qx * qy * qz).normalize()
        
        # Orbital motion
        orbit_angle = current_time * 0.5
        self.position = Vector3(
            self.position.x + math.sin(orbit_angle) * 0.1,
            self.position.y + math.cos(current_time * 0.3) * 0.05,
            self.position.z
        )

class DetailedCube(ComplexRotatingCube):
    """Cube with detail level based on distance"""
    
    def __init__(self, mesh, detail_level):
        super().__init__(mesh, detail_level)
        self.detail_level = detail_level

class FastMovingCube(ComplexRotatingCube):
    """Fast moving cube for motion prediction testing"""
    
    def update(self, delta_time):
        super().update(delta_time)
        
        # Add rapid movement
        current_time = time.time() - self.start_time
        self.position = Vector3(
            self.position.x + math.sin(current_time * 5) * 0.5,
            self.position.y,
            self.position.z + math.cos(current_time * 3) * 0.3
        )

class HighContrastCube(ComplexRotatingCube):
    """High contrast cube for timewarp testing"""
    
    def __init__(self, mesh, index):
        super().__init__(mesh, index)
        # Modify mesh colors for high contrast
        if hasattr(mesh, 'triangles'):
            for triangle in mesh.triangles:
                for vertex in triangle.vertices:
                    if index % 2 == 0:
                        vertex.color = (255, 255, 255, 255)  # White
                    else:
                        vertex.color = (0, 0, 0, 255)  # Black

def main():
    """Main demo function"""
    print("AxiomXR - Pure Python VR/AR Runtime Demo")
    print("=========================================")
    print("This demo showcases all VR runtime capabilities:")
    print("- High-performance software rendering")
    print("- Foveated rendering with eye tracking")
    print("- Async timewarp for latency reduction")
    print("- Motion prediction and tracking")
    print("- Cross-platform display support")
    print("- Real-time performance monitoring")
    print()
    
    demo = VRDemo()
    demo.run_demo()

if __name__ == "__main__":
    main()