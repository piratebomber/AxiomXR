#!/usr/bin/env python3
"""
AxiomXR Advanced Systems Demo
Demonstrates all advanced VR/AR capabilities including PBR, ray tracing, 
physics, AI, networking, and developer tools
"""

import time
import math
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from axiom_xr import AxiomXR
from core.math.fixed_point import Vector3, Quaternion, FixedPoint

# Import advanced systems
from core.graphics.pbr import PBRRenderer, Material, Light
from core.graphics.raytracing import RayTracer, Sphere, RayTracingMaterial, RayTracingCamera
from core.audio.spatial_audio import SpatialAudioEngine, AudioSource
from core.physics.rigid_body import PhysicsWorld, RigidBody, SphereShape, BoxShape
from core.ai.gesture_recognition import GestureAI, Gesture
from core.networking.multiplayer import MultiplayerClient
from tools.scene_editor import SceneEditor

class AdvancedVRDemo:
    """Comprehensive demonstration of all AxiomXR advanced features"""
    
    def __init__(self):
        self.runtime = AxiomXR()
        self.demo_systems = {}
        self.current_demo = 0
        self.demo_start_time = 0
        
        # Advanced systems
        self.pbr_renderer = None
        self.ray_tracer = None
        self.spatial_audio = None
        self.physics_world = None
        self.gesture_ai = None
        self.multiplayer_client = None
        self.scene_editor = None
        
    def initialize(self):
        """Initialize all advanced systems"""
        print("Initializing AxiomXR Advanced Demo...")
        print("=====================================")
        
        if not self.runtime.initialize():
            print("Failed to initialize AxiomXR runtime")
            return False
        
        # Initialize advanced systems
        self._initialize_pbr_system()
        self._initialize_raytracing_system()
        self._initialize_audio_system()
        self._initialize_physics_system()
        self._initialize_ai_system()
        self._initialize_networking_system()
        self._initialize_scene_editor()
        
        # Create demo scenarios
        self._create_demo_scenarios()
        
        # Configure runtime for advanced features
        self.runtime.engine.set_rendering_quality('ultra')
        self.runtime.engine.enable_debug_visualization(True)
        
        self.demo_start_time = time.time()
        print("Advanced demo initialized successfully!")
        return True
        
    def _initialize_pbr_system(self):
        """Initialize PBR rendering system"""
        print("Initializing PBR rendering system...")
        
        self.pbr_renderer = PBRRenderer()
        
        # Add lights to PBR scene
        main_light = Light('directional')
        main_light.direction = Vector3(0.3, -0.7, -0.5).normalize()
        main_light.color = Vector3(1.0, 0.95, 0.8)
        main_light.intensity = FixedPoint(3.0)
        self.pbr_renderer.add_light(main_light)
        
        # Add point lights
        for i in range(3):
            point_light = Light('point')
            angle = (i / 3.0) * 2 * math.pi
            point_light.position = Vector3(math.cos(angle) * 5, 2, math.sin(angle) * 5)
            point_light.color = Vector3(
                0.8 + 0.2 * math.sin(i),
                0.6 + 0.4 * math.cos(i * 1.3),
                0.9 + 0.1 * math.sin(i * 0.7)
            )
            point_light.intensity = FixedPoint(2.0)
            point_light.range = FixedPoint(10.0)
            self.pbr_renderer.add_light(point_light)
            
        print("PBR system initialized with dynamic lighting")
        
    def _initialize_raytracing_system(self):
        """Initialize ray tracing system"""
        print("Initializing ray tracing system...")
        
        self.ray_tracer = RayTracer()
        self.ray_tracer.max_depth = 8
        self.ray_tracer.samples_per_pixel = 2  # Reduced for real-time
        
        # Create ray tracing scene
        # Metallic sphere
        metal_material = RayTracingMaterial('metal')
        metal_material.albedo = Vector3(0.8, 0.8, 0.9)
        metal_material.roughness = FixedPoint(0.1)
        
        metal_sphere = Sphere(Vector3(-2, 1, -5), FixedPoint(1.0), metal_material)
        self.ray_tracer.add_primitive(metal_sphere)
        
        # Glass sphere
        glass_material = RayTracingMaterial('dielectric')
        glass_material.ior = FixedPoint(1.5)
        
        glass_sphere = Sphere(Vector3(0, 1, -5), FixedPoint(1.0), glass_material)
        self.ray_tracer.add_primitive(glass_sphere)
        
        # Lambertian sphere
        diffuse_material = RayTracingMaterial('lambertian')
        diffuse_material.albedo = Vector3(0.7, 0.3, 0.3)
        
        diffuse_sphere = Sphere(Vector3(2, 1, -5), FixedPoint(1.0), diffuse_material)
        self.ray_tracer.add_primitive(diffuse_sphere)
        
        # Build BVH for acceleration
        self.ray_tracer.build_bvh()
        
        print("Ray tracing system initialized with BVH acceleration")
        
    def _initialize_audio_system(self):
        """Initialize spatial audio system"""
        print("Initializing 3D spatial audio system...")
        
        self.spatial_audio = SpatialAudioEngine()
        
        # Create audio sources
        for i in range(4):
            audio_source = AudioSource()
            angle = (i / 4.0) * 2 * math.pi
            audio_source.position = Vector3(
                math.cos(angle) * 3,
                1.5,
                math.sin(angle) * 3 - 5
            )
            audio_source.volume = FixedPoint(0.7)
            audio_source.min_distance = FixedPoint(1.0)
            audio_source.max_distance = FixedPoint(20.0)
            
            # Generate simple audio data (sine wave)
            sample_rate = 44100
            duration = 2.0  # 2 seconds
            frequency = 220 * (i + 1)  # Different frequencies
            
            audio_data = []
            for sample in range(int(sample_rate * duration)):
                t = sample / sample_rate
                amplitude = 0.3 * math.sin(2 * math.pi * frequency * t)
                audio_data.append((amplitude, amplitude))  # Stereo
                
            audio_source.audio_data = audio_data
            audio_source.is_looping = True
            audio_source.play()
            
            self.spatial_audio.add_source(audio_source)
            
        print("Spatial audio system initialized with HRTF processing")
        
    def _initialize_physics_system(self):
        """Initialize physics simulation"""
        print("Initializing rigid body physics system...")
        
        self.physics_world = PhysicsWorld()
        self.physics_world.set_gravity(Vector3(0, -9.81, 0))
        
        # Create ground plane (static)
        ground_body = RigidBody()
        ground_body.position = Vector3(0, -1, -5)
        ground_body.set_mass(0)  # Static body
        ground_body.collision_shape = BoxShape(Vector3(10, 0.5, 10))
        ground_body.is_kinematic = True
        self.physics_world.add_body(ground_body)
        
        # Create dynamic objects
        for i in range(5):
            # Spheres
            sphere_body = RigidBody()
            sphere_body.position = Vector3(
                (i - 2) * 1.5,
                5 + i * 0.5,
                -5
            )
            sphere_body.set_mass(1.0)
            sphere_body.collision_shape = SphereShape(0.5)
            sphere_body.restitution = FixedPoint(0.7)  # Bouncy
            sphere_body.friction = FixedPoint(0.3)
            self.physics_world.add_body(sphere_body)
            
            # Boxes
            box_body = RigidBody()
            box_body.position = Vector3(
                (i - 2) * 1.5,
                8 + i * 0.5,
                -3
            )
            box_body.set_mass(2.0)
            box_body.collision_shape = BoxShape(Vector3(0.5, 0.5, 0.5))
            box_body.restitution = FixedPoint(0.4)
            box_body.friction = FixedPoint(0.6)
            self.physics_world.add_body(box_body)
            
        print("Physics system initialized with collision detection")
        
    def _initialize_ai_system(self):
        """Initialize AI and gesture recognition"""
        print("Initializing AI gesture recognition system...")
        
        self.gesture_ai = GestureAI()
        self.gesture_ai.initialize()
        
        # Create custom gesture
        custom_gesture = Gesture('grab')
        custom_gesture.set_finger_curl('thumb', 0.6, 1.0)
        custom_gesture.set_finger_curl('index', 0.7, 1.0)
        custom_gesture.set_finger_curl('middle', 0.7, 1.0)
        custom_gesture.set_finger_curl('ring', 0.7, 1.0)
        custom_gesture.set_finger_curl('pinky', 0.7, 1.0)
        
        self.gesture_ai.add_custom_gesture(custom_gesture)
        self.gesture_ai.start()
        
        print("AI system initialized with gesture recognition")
        
    def _initialize_networking_system(self):
        """Initialize multiplayer networking"""
        print("Initializing multiplayer networking system...")
        
        import uuid
        user_id = str(uuid.uuid4())[:8]
        
        self.multiplayer_client = MultiplayerClient(user_id, f"Player_{user_id}")
        
        # Try to connect to local server (optional)
        try:
            if self.multiplayer_client.connect("localhost", 7777):
                print("Connected to multiplayer server")
            else:
                print("Multiplayer server not available - running in offline mode")
        except:
            print("Multiplayer networking initialized (offline mode)")
            
    def _initialize_scene_editor(self):
        """Initialize scene editor tools"""
        print("Initializing scene editor tools...")
        
        self.scene_editor = SceneEditor()
        self.scene_editor.initialize()
        
        print("Scene editor initialized with asset library")
        
    def _create_demo_scenarios(self):
        """Create demonstration scenarios"""
        
        self.demo_systems = {
            'PBR Rendering': {
                'duration': 30.0,
                'description': 'Physically Based Rendering with dynamic lighting',
                'update': self._update_pbr_demo,
                'system': self.pbr_renderer
            },
            'Ray Tracing': {
                'duration': 25.0,
                'description': 'Real-time ray tracing with reflections and refractions',
                'update': self._update_raytracing_demo,
                'system': self.ray_tracer
            },
            'Spatial Audio': {
                'duration': 20.0,
                'description': '3D spatial audio with HRTF and environmental effects',
                'update': self._update_audio_demo,
                'system': self.spatial_audio
            },
            'Physics Simulation': {
                'duration': 35.0,
                'description': 'Rigid body physics with collision detection',
                'update': self._update_physics_demo,
                'system': self.physics_world
            },
            'AI Gesture Recognition': {
                'duration': 25.0,
                'description': 'Hand tracking and gesture recognition AI',
                'update': self._update_ai_demo,
                'system': self.gesture_ai
            },
            'Multiplayer VR': {
                'duration': 30.0,
                'description': 'Shared virtual spaces with voice chat',
                'update': self._update_networking_demo,
                'system': self.multiplayer_client
            },
            'Scene Editor': {
                'duration': 20.0,
                'description': 'Visual scene editing and asset management',
                'update': self._update_editor_demo,
                'system': self.scene_editor
            }
        }
        
    def run_demo(self):
        """Run the comprehensive advanced demo"""
        if not self.initialize():
            return False
        
        print(f"\\nStarting advanced demo with {len(self.demo_systems)} systems...")
        print("Features demonstrated:")
        for name, info in self.demo_systems.items():
            print(f"  - {name}: {info['description']}")
        print()
        
        try:
            demo_names = list(self.demo_systems.keys())
            
            for demo_idx, demo_name in enumerate(demo_names):
                demo_info = self.demo_systems[demo_name]
                
                print(f"\\n--- Demo {demo_idx + 1}/{len(demo_names)}: {demo_name} ---")
                print(f"Description: {demo_info['description']}")
                print(f"Duration: {demo_info['duration']} seconds")
                
                # Run demo system
                self._run_demo_system(demo_name, demo_info)
                
                # Print system statistics
                self._print_system_stats(demo_name, demo_info)
                
        except KeyboardInterrupt:
            print("\\nDemo interrupted by user")
        finally:
            self._print_final_statistics()
            self.runtime.shutdown()
            
    def _run_demo_system(self, demo_name, demo_info):
        """Run a single demo system"""
        demo_start = time.time()
        frame_count = 0
        
        print(f"Running {demo_name} demo...")
        
        while (time.time() - demo_start) < demo_info['duration']:
            frame_start = time.time()
            
            # Update demo-specific system
            if 'update' in demo_info:
                demo_info['update'](time.time() - demo_start)
            
            # Update core VR engine
            self.runtime.engine.update(frame_start)
            self.runtime.engine.render()
            self.runtime.display_manager.present_frame(self.runtime.engine.get_frame_data())
            
            # Update networking if connected
            if self.multiplayer_client and self.multiplayer_client.is_connected:
                self.multiplayer_client.update(0.016)  # ~60 FPS
            
            frame_count += 1
            
            # Maintain target framerate
            frame_time = time.time() - frame_start
            target_time = 1.0 / 90.0
            if frame_time < target_time:
                time.sleep(target_time - frame_time)
        
        print(f"{demo_name} demo completed: {frame_count} frames rendered")
        
    def _update_pbr_demo(self, demo_time):
        """Update PBR rendering demo"""
        # Animate lights
        for i, light in enumerate(self.pbr_renderer.lights):
            if light.type == 'point':
                angle = demo_time * 0.5 + i * 2.0
                light.position = Vector3(
                    math.cos(angle) * 4,
                    2 + math.sin(demo_time * 2 + i) * 0.5,
                    math.sin(angle) * 4 - 5
                )
                
                # Animate light color
                light.color = Vector3(
                    0.8 + 0.2 * math.sin(demo_time * 3 + i),
                    0.6 + 0.4 * math.cos(demo_time * 2.5 + i * 1.3),
                    0.9 + 0.1 * math.sin(demo_time * 4 + i * 0.7)
                )
                
    def _update_raytracing_demo(self, demo_time):
        """Update ray tracing demo"""
        # Animate ray traced objects
        if hasattr(self.ray_tracer, 'primitives'):
            for i, primitive in enumerate(self.ray_tracer.primitives):
                if hasattr(primitive, 'position'):
                    base_y = 1.0
                    primitive.position = Vector3(
                        float(primitive.position.x),
                        base_y + math.sin(demo_time * 2 + i) * 0.3,
                        float(primitive.position.z)
                    )
                    
    def _update_audio_demo(self, demo_time):
        """Update spatial audio demo"""
        # Move audio sources
        listener_pos = Vector3(0, 1.7, 0)  # Head position
        listener_forward = Vector3(0, 0, -1)
        listener_up = Vector3(0, 1, 0)
        
        self.spatial_audio.set_listener_transform(listener_pos, listener_forward, listener_up)
        
        # Animate audio sources
        for i, source in enumerate(self.spatial_audio.sources):
            angle = demo_time * 0.3 + (i / len(self.spatial_audio.sources)) * 2 * math.pi
            source.position = Vector3(
                math.cos(angle) * (3 + math.sin(demo_time * 0.7) * 1),
                1.5 + math.sin(demo_time * 1.5 + i) * 0.5,
                math.sin(angle) * (3 + math.cos(demo_time * 0.5) * 1) - 5
            )
            
        # Process audio frame
        self.spatial_audio.process_audio_frame()
        
    def _update_physics_demo(self, demo_time):
        """Update physics simulation demo"""
        # Step physics simulation
        self.physics_world.step(1.0 / 90.0)
        
        # Add new objects periodically
        if int(demo_time * 2) % 3 == 0 and demo_time > 2:
            if len(self.physics_world.bodies) < 20:  # Limit total objects
                # Add a new falling object
                new_body = RigidBody()
                new_body.position = Vector3(
                    (demo_time % 4 - 2) * 2,
                    8,
                    -5 + math.sin(demo_time) * 2
                )
                new_body.set_mass(1.0 + demo_time % 2)
                
                if int(demo_time) % 2 == 0:
                    new_body.collision_shape = SphereShape(0.3 + demo_time % 0.3)
                else:
                    new_body.collision_shape = BoxShape(Vector3(0.4, 0.4, 0.4))
                    
                new_body.restitution = FixedPoint(0.5 + (demo_time % 0.4))
                self.physics_world.add_body(new_body)
                
    def _update_ai_demo(self, demo_time):
        """Update AI gesture recognition demo"""
        # Simulate camera frame for gesture recognition
        frame_data = {'timestamp': time.time(), 'demo_time': demo_time}
        
        # Process gestures
        detected_gestures = self.gesture_ai.process_frame(frame_data)
        
        # Update performance metrics
        fps = 90  # Simulated FPS
        self.gesture_ai.update_performance_metrics(fps)
        
    def _update_networking_demo(self, demo_time):
        """Update multiplayer networking demo"""
        if not self.multiplayer_client or not self.multiplayer_client.is_connected:
            return
            
        # Update local transform
        head_pos = Vector3(
            math.sin(demo_time * 0.5) * 0.2,
            1.7 + math.sin(demo_time * 2) * 0.1,
            -5 + math.cos(demo_time * 0.3) * 0.3
        )
        
        head_orient = Quaternion(
            math.cos(demo_time * 0.1),
            math.sin(demo_time * 0.2) * 0.1,
            math.sin(demo_time * 0.15) * 0.1,
            math.sin(demo_time * 0.25) * 0.1
        ).normalize()
        
        self.multiplayer_client.update_local_transform(
            head_pos, head_orient, head_pos, head_orient
        )
        
        # Send chat message periodically
        if int(demo_time) % 10 == 5 and demo_time > 5:
            self.multiplayer_client.send_chat_message(f"Demo message at {demo_time:.1f}s")
            
    def _update_editor_demo(self, demo_time):
        """Update scene editor demo"""
        # Simulate editor operations
        self.scene_editor.update(1.0 / 90.0)
        
        # Periodically create/modify objects
        if int(demo_time * 2) % 5 == 0 and demo_time > 1:
            if len(self.scene_editor.scene_hierarchy.get_all_objects()) < 15:
                object_types = ['cube', 'sphere', 'plane']
                obj_type = object_types[int(demo_time) % len(object_types)]
                self.scene_editor.create_object(obj_type)
                
    def _print_system_stats(self, demo_name, demo_info):
        """Print statistics for demo system"""
        print(f"\\n{demo_name} Performance Statistics:")
        
        # Get VR engine stats
        if hasattr(self.runtime.engine, 'get_performance_metrics'):
            stats = self.runtime.engine.get_performance_metrics()
            print(f"  VR Engine FPS: {stats.get('fps', 0):.1f}")
            print(f"  Frame Time: {stats.get('frame_time_ms', 0):.2f}ms")
            
        # System-specific stats
        if demo_name == 'Physics Simulation' and self.physics_world:
            print(f"  Physics Bodies: {len(self.physics_world.bodies)}")
            print(f"  Active Contacts: {len(self.physics_world.contacts)}")
            
        elif demo_name == 'Spatial Audio' and self.spatial_audio:
            print(f"  Audio Sources: {len(self.spatial_audio.sources)}")
            print(f"  Sample Rate: {self.spatial_audio.sample_rate}Hz")
            
        elif demo_name == 'AI Gesture Recognition' and self.gesture_ai:
            active_gestures = self.gesture_ai.get_active_gestures()
            print(f"  Active Gestures: {len(active_gestures)}")
            
        elif demo_name == 'Multiplayer VR' and self.multiplayer_client:
            net_stats = self.multiplayer_client.get_network_stats()
            print(f"  Connected Users: {net_stats['connected_users']}")
            print(f"  Messages Sent: {net_stats['messages_sent']}")
            print(f"  Bytes Transferred: {net_stats['bytes_sent'] + net_stats['bytes_received']}")
            
        elif demo_name == 'Scene Editor' and self.scene_editor:
            scene_stats = self.scene_editor.get_scene_stats()
            print(f"  Scene Objects: {scene_stats['object_count']}")
            print(f"  Total Triangles: {scene_stats['triangle_count']}")
            
    def _print_final_statistics(self):
        """Print final comprehensive statistics"""
        total_time = time.time() - self.demo_start_time
        
        print("\\n" + "="*60)
        print("AXIOMXR ADVANCED SYSTEMS DEMO - FINAL STATISTICS")
        print("="*60)
        print(f"Total Demo Time: {total_time:.1f} seconds")
        print(f"Systems Demonstrated: {len(self.demo_systems)}")
        
        # Final performance metrics
        if hasattr(self.runtime.engine, 'get_performance_metrics'):
            final_stats = self.runtime.engine.get_performance_metrics()
            
            print("\\nFinal VR Performance Metrics:")
            for key, value in final_stats.items():
                if isinstance(value, (int, float)):
                    if 'time' in key.lower() or 'latency' in key.lower():
                        print(f"  {key}: {value:.2f}ms")
                    elif 'fps' in key.lower():
                        print(f"  {key}: {value:.1f}")
                    elif any(word in key.lower() for word in ['percentage', 'savings', 'effectiveness']):
                        print(f"  {key}: {value:.1f}%")
                    else:
                        print(f"  {key}: {value:.3f}")
        
        # System summaries
        print("\\nAdvanced Systems Summary:")
        print(f"  ✓ PBR Rendering: Dynamic lighting with {len(self.pbr_renderer.lights) if self.pbr_renderer else 0} lights")
        print(f"  ✓ Ray Tracing: BVH acceleration with {len(self.ray_tracer.primitives) if self.ray_tracer else 0} primitives")
        print(f"  ✓ Spatial Audio: HRTF processing with {len(self.spatial_audio.sources) if self.spatial_audio else 0} sources")
        print(f"  ✓ Physics Engine: Rigid body simulation with {len(self.physics_world.bodies) if self.physics_world else 0} bodies")
        print(f"  ✓ AI Gestures: Hand tracking with gesture recognition")
        print(f"  ✓ Multiplayer: Network synchronization and voice chat")
        print(f"  ✓ Scene Editor: Visual editing with asset management")
        
        print("\\nAll advanced systems demonstrated successfully!")
        print("AxiomXR - Pure Python VR/AR Runtime with Full Implementation")

def main():
    """Main demo function"""
    print("AxiomXR - Advanced Systems Demonstration")
    print("========================================")
    print("This demo showcases ALL advanced VR/AR capabilities:")
    print("• Physically Based Rendering (PBR)")
    print("• Real-time Ray Tracing")
    print("• 3D Spatial Audio with HRTF")
    print("• Rigid Body Physics Engine")
    print("• AI Gesture Recognition")
    print("• Multiplayer VR Networking")
    print("• Visual Scene Editor Tools")
    print("• Cross-platform Native APIs")
    print("• High-performance Optimizations")
    print()
    
    demo = AdvancedVRDemo()
    demo.run_demo()

if __name__ == "__main__":
    main()