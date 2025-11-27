"""
Visual Scene Editor for AxiomXR
GUI-based scene creation and editing tools
"""

import time
import math
from core.math.fixed_point import Vector3, Quaternion, FixedPoint
from core.rendering.rasterizer import Mesh, Triangle, Vertex

class SceneObject:
    """Editable scene object"""
    
    def __init__(self, name="Object", object_type="mesh"):
        self.name = name
        self.type = object_type
        self.id = self._generate_id()
        
        # Transform
        self.position = Vector3(0, 0, 0)
        self.rotation = Vector3(0, 0, 0)  # Euler angles in degrees
        self.scale = Vector3(1, 1, 1)
        
        # Rendering
        self.mesh = None
        self.material = None
        self.visible = True
        self.cast_shadows = True
        self.receive_shadows = True
        
        # Physics
        self.physics_enabled = False
        self.collision_shape = None
        self.mass = FixedPoint(1.0)
        self.is_kinematic = False
        
        # Hierarchy
        self.parent = None
        self.children = []
        
        # Editor properties
        self.selected = False
        self.locked = False
        self.layer = 0
        
    def _generate_id(self):
        """Generate unique object ID"""
        return f"obj_{int(time.time() * 1000000) % 1000000}"
        
    def add_child(self, child):
        """Add child object"""
        if child.parent:
            child.parent.remove_child(child)
        
        child.parent = self
        self.children.append(child)
        
    def remove_child(self, child):
        """Remove child object"""
        if child in self.children:
            self.children.remove(child)
            child.parent = None
            
    def get_world_transform(self):
        """Get world space transform"""
        if self.parent:
            parent_transform = self.parent.get_world_transform()
            # Combine transforms (simplified)
            world_pos = parent_transform['position'] + self.position
            world_rot = self.rotation  # Simplified - should combine rotations
            world_scale = self.scale
        else:
            world_pos = self.position
            world_rot = self.rotation
            world_scale = self.scale
            
        return {
            'position': world_pos,
            'rotation': world_rot,
            'scale': world_scale
        }
        
    def set_mesh(self, mesh):
        """Set object mesh"""
        self.mesh = mesh
        
    def set_material(self, material):
        """Set object material"""
        self.material = material

class SceneCamera:
    """Scene editor camera"""
    
    def __init__(self):
        self.position = Vector3(0, 2, 5)
        self.target = Vector3(0, 0, 0)
        self.up = Vector3(0, 1, 0)
        
        # Camera controls
        self.orbit_distance = 5.0
        self.orbit_angle_h = 0.0  # Horizontal angle
        self.orbit_angle_v = 0.3  # Vertical angle
        
        self.move_speed = 5.0
        self.rotate_speed = 2.0
        self.zoom_speed = 2.0
        
        # Projection
        self.fov = 60.0
        self.near_plane = 0.1
        self.far_plane = 1000.0
        
    def orbit(self, delta_h, delta_v):
        """Orbit camera around target"""
        self.orbit_angle_h += delta_h * self.rotate_speed
        self.orbit_angle_v += delta_v * self.rotate_speed
        
        # Clamp vertical angle
        self.orbit_angle_v = max(-math.pi/2 + 0.1, min(math.pi/2 - 0.1, self.orbit_angle_v))
        
        # Calculate new position
        x = self.orbit_distance * math.cos(self.orbit_angle_v) * math.sin(self.orbit_angle_h)
        y = self.orbit_distance * math.sin(self.orbit_angle_v)
        z = self.orbit_distance * math.cos(self.orbit_angle_v) * math.cos(self.orbit_angle_h)
        
        self.position = self.target + Vector3(x, y, z)
        
    def zoom(self, delta):
        """Zoom camera in/out"""
        self.orbit_distance += delta * self.zoom_speed
        self.orbit_distance = max(0.5, min(100.0, self.orbit_distance))
        
        # Update position
        self.orbit(0, 0)  # Recalculate position
        
    def pan(self, delta_x, delta_y):
        """Pan camera target"""
        # Calculate camera right and up vectors
        forward = (self.target - self.position).normalize()
        right = forward.cross(self.up).normalize()
        up = right.cross(forward).normalize()
        
        # Pan target
        pan_speed = self.orbit_distance * 0.001
        self.target = self.target + right * (delta_x * pan_speed) + up * (delta_y * pan_speed)
        
        # Update position to maintain orbit
        self.orbit(0, 0)

class SelectionManager:
    """Manages object selection in scene editor"""
    
    def __init__(self):
        self.selected_objects = []
        self.selection_callbacks = []
        
    def select_object(self, obj, multi_select=False):
        """Select object"""
        if not multi_select:
            self.clear_selection()
            
        if obj not in self.selected_objects:
            self.selected_objects.append(obj)
            obj.selected = True
            
        self._notify_selection_changed()
        
    def deselect_object(self, obj):
        """Deselect object"""
        if obj in self.selected_objects:
            self.selected_objects.remove(obj)
            obj.selected = False
            
        self._notify_selection_changed()
        
    def clear_selection(self):
        """Clear all selection"""
        for obj in self.selected_objects:
            obj.selected = False
        self.selected_objects.clear()
        
        self._notify_selection_changed()
        
    def is_selected(self, obj):
        """Check if object is selected"""
        return obj in self.selected_objects
        
    def get_selection(self):
        """Get selected objects"""
        return self.selected_objects.copy()
        
    def add_selection_callback(self, callback):
        """Add selection change callback"""
        self.selection_callbacks.append(callback)
        
    def _notify_selection_changed(self):
        """Notify selection change callbacks"""
        for callback in self.selection_callbacks:
            callback(self.selected_objects)

class TransformGizmo:
    """3D transform gizmo for object manipulation"""
    
    def __init__(self):
        self.mode = 'translate'  # translate, rotate, scale
        self.space = 'world'     # world, local
        self.visible = True
        self.size = 1.0
        
        # Gizmo components
        self.axes = ['x', 'y', 'z']
        self.colors = {
            'x': (1.0, 0.0, 0.0),  # Red
            'y': (0.0, 1.0, 0.0),  # Green
            'z': (0.0, 0.0, 1.0)   # Blue
        }
        
        # Interaction
        self.active_axis = None
        self.drag_start_pos = None
        self.drag_start_value = None
        
    def set_mode(self, mode):
        """Set gizmo mode"""
        if mode in ['translate', 'rotate', 'scale']:
            self.mode = mode
            
    def set_space(self, space):
        """Set coordinate space"""
        if space in ['world', 'local']:
            self.space = space
            
    def start_drag(self, axis, mouse_pos, object_transform):
        """Start dragging gizmo axis"""
        self.active_axis = axis
        self.drag_start_pos = mouse_pos
        
        if self.mode == 'translate':
            self.drag_start_value = getattr(object_transform['position'], axis)
        elif self.mode == 'rotate':
            self.drag_start_value = getattr(object_transform['rotation'], axis)
        elif self.mode == 'scale':
            self.drag_start_value = getattr(object_transform['scale'], axis)
            
    def update_drag(self, mouse_pos, obj):
        """Update drag operation"""
        if not self.active_axis or not self.drag_start_pos:
            return
            
        # Calculate drag delta
        delta = mouse_pos[0] - self.drag_start_pos[0]  # Use X movement
        
        if self.mode == 'translate':
            self._update_translation(obj, delta)
        elif self.mode == 'rotate':
            self._update_rotation(obj, delta)
        elif self.mode == 'scale':
            self._update_scale(obj, delta)
            
    def _update_translation(self, obj, delta):
        """Update object translation"""
        sensitivity = 0.01
        new_value = self.drag_start_value + delta * sensitivity
        
        if self.active_axis == 'x':
            obj.position = Vector3(new_value, float(obj.position.y), float(obj.position.z))
        elif self.active_axis == 'y':
            obj.position = Vector3(float(obj.position.x), new_value, float(obj.position.z))
        elif self.active_axis == 'z':
            obj.position = Vector3(float(obj.position.x), float(obj.position.y), new_value)
            
    def _update_rotation(self, obj, delta):
        """Update object rotation"""
        sensitivity = 1.0  # Degrees per pixel
        new_value = self.drag_start_value + delta * sensitivity
        
        if self.active_axis == 'x':
            obj.rotation = Vector3(new_value, float(obj.rotation.y), float(obj.rotation.z))
        elif self.active_axis == 'y':
            obj.rotation = Vector3(float(obj.rotation.x), new_value, float(obj.rotation.z))
        elif self.active_axis == 'z':
            obj.rotation = Vector3(float(obj.rotation.x), float(obj.rotation.y), new_value)
            
    def _update_scale(self, obj, delta):
        """Update object scale"""
        sensitivity = 0.01
        new_value = max(0.1, self.drag_start_value + delta * sensitivity)
        
        if self.active_axis == 'x':
            obj.scale = Vector3(new_value, float(obj.scale.y), float(obj.scale.z))
        elif self.active_axis == 'y':
            obj.scale = Vector3(float(obj.scale.x), new_value, float(obj.scale.z))
        elif self.active_axis == 'z':
            obj.scale = Vector3(float(obj.scale.x), float(obj.scale.y), new_value)
            
    def end_drag(self):
        """End drag operation"""
        self.active_axis = None
        self.drag_start_pos = None
        self.drag_start_value = None

class SceneHierarchy:
    """Scene hierarchy management"""
    
    def __init__(self):
        self.root_objects = []
        self.all_objects = {}  # ID -> Object mapping
        
    def add_object(self, obj, parent=None):
        """Add object to scene"""
        self.all_objects[obj.id] = obj
        
        if parent:
            parent.add_child(obj)
        else:
            self.root_objects.append(obj)
            
    def remove_object(self, obj):
        """Remove object from scene"""
        # Remove from parent or root
        if obj.parent:
            obj.parent.remove_child(obj)
        elif obj in self.root_objects:
            self.root_objects.remove(obj)
            
        # Remove from all objects
        if obj.id in self.all_objects:
            del self.all_objects[obj.id]
            
        # Remove all children
        for child in obj.children.copy():
            self.remove_object(child)
            
    def find_object(self, object_id):
        """Find object by ID"""
        return self.all_objects.get(object_id)
        
    def find_object_by_name(self, name):
        """Find object by name"""
        for obj in self.all_objects.values():
            if obj.name == name:
                return obj
        return None
        
    def get_all_objects(self):
        """Get all objects in scene"""
        return list(self.all_objects.values())
        
    def get_root_objects(self):
        """Get root level objects"""
        return self.root_objects.copy()

class AssetLibrary:
    """Asset library for scene editor"""
    
    def __init__(self):
        self.meshes = {}
        self.materials = {}
        self.textures = {}
        
        # Initialize default assets
        self._create_default_assets()
        
    def _create_default_assets(self):
        """Create default primitive assets"""
        
        # Cube mesh
        cube_mesh = self._create_cube_mesh()
        self.add_mesh('cube', cube_mesh)
        
        # Sphere mesh (simplified)
        sphere_mesh = self._create_sphere_mesh()
        self.add_mesh('sphere', sphere_mesh)
        
        # Plane mesh
        plane_mesh = self._create_plane_mesh()
        self.add_mesh('plane', plane_mesh)
        
    def _create_cube_mesh(self):
        """Create cube mesh"""
        return Mesh.create_cube()  # Use existing cube creation
        
    def _create_sphere_mesh(self):
        """Create sphere mesh (simplified icosphere)"""
        mesh = Mesh()
        
        # Create simplified sphere with triangles
        # This is a very basic implementation
        vertices = []
        
        # Create vertices for a simple octahedron (8 faces)
        vertices.append(Vector3(0, 1, 0))    # Top
        vertices.append(Vector3(1, 0, 0))    # Right
        vertices.append(Vector3(0, 0, 1))    # Front
        vertices.append(Vector3(-1, 0, 0))   # Left
        vertices.append(Vector3(0, 0, -1))   # Back
        vertices.append(Vector3(0, -1, 0))   # Bottom
        
        # Create triangles
        faces = [
            (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),  # Top faces
            (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)   # Bottom faces
        ]
        
        colors = [
            (255, 128, 128, 255), (128, 255, 128, 255), (128, 128, 255, 255),
            (255, 255, 128, 255), (255, 128, 255, 255), (128, 255, 255, 255),
            (192, 192, 192, 255), (64, 64, 64, 255)
        ]
        
        for i, face in enumerate(faces):
            color = colors[i % len(colors)]
            v0 = Vertex(vertices[face[0]], color=color)
            v1 = Vertex(vertices[face[1]], color=color)
            v2 = Vertex(vertices[face[2]], color=color)
            mesh.add_triangle(Triangle(v0, v1, v2))
            
        return mesh
        
    def _create_plane_mesh(self):
        """Create plane mesh"""
        mesh = Mesh()
        
        # Create plane vertices
        v0 = Vertex(Vector3(-1, 0, -1), color=(200, 200, 200, 255))
        v1 = Vertex(Vector3(1, 0, -1), color=(200, 200, 200, 255))
        v2 = Vertex(Vector3(1, 0, 1), color=(200, 200, 200, 255))
        v3 = Vertex(Vector3(-1, 0, 1), color=(200, 200, 200, 255))
        
        # Create triangles
        mesh.add_triangle(Triangle(v0, v1, v2))
        mesh.add_triangle(Triangle(v0, v2, v3))
        
        return mesh
        
    def add_mesh(self, name, mesh):
        """Add mesh to library"""
        self.meshes[name] = mesh
        
    def get_mesh(self, name):
        """Get mesh from library"""
        return self.meshes.get(name)
        
    def get_mesh_names(self):
        """Get all mesh names"""
        return list(self.meshes.keys())

class SceneEditor:
    """Main scene editor class"""
    
    def __init__(self):
        self.scene_hierarchy = SceneHierarchy()
        self.selection_manager = SelectionManager()
        self.transform_gizmo = TransformGizmo()
        self.camera = SceneCamera()
        self.asset_library = AssetLibrary()
        
        # Editor state
        self.is_running = False
        self.viewport_size = (800, 600)
        self.grid_enabled = True
        self.grid_size = 1.0
        
        # Tools
        self.active_tool = 'select'  # select, move, rotate, scale
        
        # Undo/Redo
        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_levels = 50
        
    def initialize(self):
        """Initialize scene editor"""
        self.is_running = True
        
        # Create default scene
        self._create_default_scene()
        
        print("Scene Editor initialized")
        
    def _create_default_scene(self):
        """Create default scene with some objects"""
        
        # Create ground plane
        ground = SceneObject("Ground", "mesh")
        ground.set_mesh(self.asset_library.get_mesh('plane'))
        ground.scale = Vector3(10, 1, 10)
        ground.position = Vector3(0, 0, 0)
        self.scene_hierarchy.add_object(ground)
        
        # Create some cubes
        for i in range(3):
            cube = SceneObject(f"Cube_{i+1}", "mesh")
            cube.set_mesh(self.asset_library.get_mesh('cube'))
            cube.position = Vector3(i * 2 - 2, 1, -2)
            self.scene_hierarchy.add_object(cube)
            
        # Create a sphere
        sphere = SceneObject("Sphere", "mesh")
        sphere.set_mesh(self.asset_library.get_mesh('sphere'))
        sphere.position = Vector3(0, 2, 2)
        self.scene_hierarchy.add_object(sphere)
        
    def update(self, dt):
        """Update scene editor"""
        if not self.is_running:
            return
            
        # Update camera
        self._update_camera(dt)
        
        # Update gizmo
        self._update_gizmo(dt)
        
    def _update_camera(self, dt):
        """Update camera controls"""
        # Camera controls would be handled by input system
        pass
        
    def _update_gizmo(self, dt):
        """Update transform gizmo"""
        # Gizmo updates would be handled by input system
        pass
        
    def create_object(self, object_type, name=None):
        """Create new object"""
        if not name:
            name = f"New_{object_type}"
            
        obj = SceneObject(name, object_type)
        
        # Set default mesh based on type
        if object_type == "cube":
            obj.set_mesh(self.asset_library.get_mesh('cube'))
        elif object_type == "sphere":
            obj.set_mesh(self.asset_library.get_mesh('sphere'))
        elif object_type == "plane":
            obj.set_mesh(self.asset_library.get_mesh('plane'))
            
        # Position at camera target
        obj.position = self.camera.target
        
        self.scene_hierarchy.add_object(obj)
        self.selection_manager.select_object(obj)
        
        # Add to undo stack
        self._add_undo_action('create_object', obj)
        
        return obj
        
    def delete_selected(self):
        """Delete selected objects"""
        selected = self.selection_manager.get_selection()
        
        if not selected:
            return
            
        # Add to undo stack
        self._add_undo_action('delete_objects', selected.copy())
        
        # Remove objects
        for obj in selected:
            self.scene_hierarchy.remove_object(obj)
            
        self.selection_manager.clear_selection()
        
    def duplicate_selected(self):
        """Duplicate selected objects"""
        selected = self.selection_manager.get_selection()
        
        if not selected:
            return
            
        duplicated = []
        
        for obj in selected:
            # Create duplicate
            duplicate = SceneObject(f"{obj.name}_copy", obj.type)
            duplicate.position = obj.position + Vector3(1, 0, 0)  # Offset
            duplicate.rotation = obj.rotation
            duplicate.scale = obj.scale
            duplicate.mesh = obj.mesh  # Share mesh
            duplicate.material = obj.material
            
            self.scene_hierarchy.add_object(duplicate)
            duplicated.append(duplicate)
            
        # Select duplicated objects
        self.selection_manager.clear_selection()
        for obj in duplicated:
            self.selection_manager.select_object(obj, multi_select=True)
            
        # Add to undo stack
        self._add_undo_action('duplicate_objects', duplicated)
        
    def set_tool(self, tool):
        """Set active tool"""
        if tool in ['select', 'move', 'rotate', 'scale']:
            self.active_tool = tool
            
            # Update gizmo mode
            if tool == 'move':
                self.transform_gizmo.set_mode('translate')
            elif tool == 'rotate':
                self.transform_gizmo.set_mode('rotate')
            elif tool == 'scale':
                self.transform_gizmo.set_mode('scale')
                
    def save_scene(self, filepath):
        """Save scene to file"""
        scene_data = {
            'version': '1.0',
            'objects': [],
            'camera': {
                'position': [float(self.camera.position.x), float(self.camera.position.y), float(self.camera.position.z)],
                'target': [float(self.camera.target.x), float(self.camera.target.y), float(self.camera.target.z)],
                'orbit_distance': self.camera.orbit_distance
            }
        }
        
        # Serialize objects
        for obj in self.scene_hierarchy.get_all_objects():
            obj_data = {
                'id': obj.id,
                'name': obj.name,
                'type': obj.type,
                'position': [float(obj.position.x), float(obj.position.y), float(obj.position.z)],
                'rotation': [float(obj.rotation.x), float(obj.rotation.y), float(obj.rotation.z)],
                'scale': [float(obj.scale.x), float(obj.scale.y), float(obj.scale.z)],
                'visible': obj.visible,
                'layer': obj.layer
            }
            
            scene_data['objects'].append(obj_data)
            
        # Write to file
        try:
            import json
            with open(filepath, 'w') as f:
                json.dump(scene_data, f, indent=2)
            print(f"Scene saved to {filepath}")
            return True
        except Exception as e:
            print(f"Failed to save scene: {e}")
            return False
            
    def load_scene(self, filepath):
        """Load scene from file"""
        try:
            import json
            with open(filepath, 'r') as f:
                scene_data = json.load(f)
                
            # Clear current scene
            self.scene_hierarchy = SceneHierarchy()
            self.selection_manager.clear_selection()
            
            # Load camera
            if 'camera' in scene_data:
                cam_data = scene_data['camera']
                self.camera.position = Vector3(*cam_data['position'])
                self.camera.target = Vector3(*cam_data['target'])
                self.camera.orbit_distance = cam_data.get('orbit_distance', 5.0)
                
            # Load objects
            for obj_data in scene_data.get('objects', []):
                obj = SceneObject(obj_data['name'], obj_data['type'])
                obj.id = obj_data['id']
                obj.position = Vector3(*obj_data['position'])
                obj.rotation = Vector3(*obj_data['rotation'])
                obj.scale = Vector3(*obj_data['scale'])
                obj.visible = obj_data.get('visible', True)
                obj.layer = obj_data.get('layer', 0)
                
                # Set mesh based on type
                if obj.type in ['cube', 'sphere', 'plane']:
                    obj.set_mesh(self.asset_library.get_mesh(obj.type))
                    
                self.scene_hierarchy.add_object(obj)
                
            print(f"Scene loaded from {filepath}")
            return True
            
        except Exception as e:
            print(f"Failed to load scene: {e}")
            return False
            
    def _add_undo_action(self, action_type, data):
        """Add action to undo stack"""
        action = {
            'type': action_type,
            'data': data,
            'timestamp': time.time()
        }
        
        self.undo_stack.append(action)
        
        # Limit undo stack size
        if len(self.undo_stack) > self.max_undo_levels:
            self.undo_stack.pop(0)
            
        # Clear redo stack
        self.redo_stack.clear()
        
    def undo(self):
        """Undo last action"""
        if not self.undo_stack:
            return False
            
        action = self.undo_stack.pop()
        
        # Perform undo based on action type
        if action['type'] == 'create_object':
            obj = action['data']
            self.scene_hierarchy.remove_object(obj)
        elif action['type'] == 'delete_objects':
            objects = action['data']
            for obj in objects:
                self.scene_hierarchy.add_object(obj)
                
        # Add to redo stack
        self.redo_stack.append(action)
        
        return True
        
    def redo(self):
        """Redo last undone action"""
        if not self.redo_stack:
            return False
            
        action = self.redo_stack.pop()
        
        # Perform redo (opposite of undo)
        if action['type'] == 'create_object':
            obj = action['data']
            self.scene_hierarchy.add_object(obj)
        elif action['type'] == 'delete_objects':
            objects = action['data']
            for obj in objects:
                self.scene_hierarchy.remove_object(obj)
                
        # Add back to undo stack
        self.undo_stack.append(action)
        
        return True
        
    def get_scene_stats(self):
        """Get scene statistics"""
        objects = self.scene_hierarchy.get_all_objects()
        
        triangle_count = 0
        vertex_count = 0
        
        for obj in objects:
            if obj.mesh and hasattr(obj.mesh, 'triangles'):
                triangle_count += len(obj.mesh.triangles)
                vertex_count += len(obj.mesh.triangles) * 3
                
        return {
            'object_count': len(objects),
            'triangle_count': triangle_count,
            'vertex_count': vertex_count,
            'selected_count': len(self.selection_manager.get_selection())
        }