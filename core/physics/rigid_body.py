"""
Rigid Body Physics Engine
Implements collision detection, response, and dynamics simulation
"""

import math
from core.math.fixed_point import Vector3, Quaternion, Matrix4, FixedPoint

class RigidBody:
    """Rigid body with physics properties"""
    
    def __init__(self):
        # Transform
        self.position = Vector3(0, 0, 0)
        self.orientation = Quaternion()
        self.scale = Vector3(1, 1, 1)
        
        # Linear motion
        self.velocity = Vector3(0, 0, 0)
        self.acceleration = Vector3(0, 0, 0)
        self.force_accumulator = Vector3(0, 0, 0)
        
        # Angular motion
        self.angular_velocity = Vector3(0, 0, 0)
        self.angular_acceleration = Vector3(0, 0, 0)
        self.torque_accumulator = Vector3(0, 0, 0)
        
        # Physical properties
        self.mass = FixedPoint(1.0)
        self.inverse_mass = FixedPoint(1.0)
        self.inertia_tensor = Matrix4()  # Local space inertia tensor
        self.inverse_inertia_tensor = Matrix4()
        self.inverse_inertia_tensor_world = Matrix4()
        
        # Material properties
        self.restitution = FixedPoint(0.5)  # Bounciness
        self.friction = FixedPoint(0.5)
        self.drag = FixedPoint(0.01)
        self.angular_drag = FixedPoint(0.01)
        
        # State
        self.is_kinematic = False  # Kinematic bodies don't respond to forces
        self.is_sleeping = False
        self.sleep_threshold = FixedPoint(0.01)
        
        # Collision shape
        self.collision_shape = None
        
        self._calculate_derived_data()
        
    def set_mass(self, mass):
        """Set mass and calculate inverse mass"""
        self.mass = FixedPoint(mass)
        if float(mass) > 0:
            self.inverse_mass = FixedPoint(1.0 / float(mass))
        else:
            self.inverse_mass = FixedPoint(0)  # Infinite mass
            
    def set_inertia_tensor(self, tensor):
        """Set inertia tensor and calculate inverse"""
        self.inertia_tensor = tensor
        self.inverse_inertia_tensor = self._invert_matrix(tensor)
        self._calculate_derived_data()
        
    def _calculate_derived_data(self):
        """Calculate derived data like world-space inertia tensor"""
        # Transform inertia tensor to world space
        rotation_matrix = self.orientation.to_matrix()
        rotation_transpose = self._transpose_matrix(rotation_matrix)
        
        # I_world = R * I_local * R^T
        temp = rotation_matrix * self.inverse_inertia_tensor
        self.inverse_inertia_tensor_world = temp * rotation_transpose
        
    def add_force(self, force):
        """Add force to force accumulator"""
        self.force_accumulator = self.force_accumulator + force
        
    def add_force_at_point(self, force, point):
        """Add force at specific world point"""
        self.force_accumulator = self.force_accumulator + force
        
        # Calculate torque: τ = r × F
        relative_pos = point - self.position
        torque = relative_pos.cross(force)
        self.torque_accumulator = self.torque_accumulator + torque
        
    def add_torque(self, torque):
        """Add torque to torque accumulator"""
        self.torque_accumulator = self.torque_accumulator + torque
        
    def integrate(self, dt):
        """Integrate physics for one time step"""
        if self.is_kinematic or self.is_sleeping:
            return
            
        dt_fixed = FixedPoint(dt)
        
        # Linear integration
        # a = F / m
        if float(self.inverse_mass) > 0:
            self.acceleration = self.force_accumulator * self.inverse_mass
        else:
            self.acceleration = Vector3(0, 0, 0)
            
        # Apply drag
        drag_force = self.velocity * (float(self.drag) * -1.0)
        self.acceleration = self.acceleration + drag_force * self.inverse_mass
        
        # v = v + a * dt
        self.velocity = self.velocity + self.acceleration * dt_fixed
        
        # x = x + v * dt
        self.position = self.position + self.velocity * dt_fixed
        
        # Angular integration
        # α = I^-1 * τ
        self.angular_acceleration = self.inverse_inertia_tensor_world.transform_vector(self.torque_accumulator)
        
        # Apply angular drag
        angular_drag_torque = self.angular_velocity * (float(self.angular_drag) * -1.0)
        angular_drag_acceleration = self.inverse_inertia_tensor_world.transform_vector(angular_drag_torque)
        self.angular_acceleration = self.angular_acceleration + angular_drag_acceleration
        
        # ω = ω + α * dt
        self.angular_velocity = self.angular_velocity + self.angular_acceleration * dt_fixed
        
        # Update orientation using quaternion integration
        # q' = q + 0.5 * ω * q * dt
        angular_quat = Quaternion(0, float(self.angular_velocity.x), float(self.angular_velocity.y), float(self.angular_velocity.z))
        orientation_derivative = angular_quat * self.orientation * 0.5
        
        self.orientation = Quaternion(
            float(self.orientation.w) + float(orientation_derivative.w) * dt,
            float(self.orientation.x) + float(orientation_derivative.x) * dt,
            float(self.orientation.y) + float(orientation_derivative.y) * dt,
            float(self.orientation.z) + float(orientation_derivative.z) * dt
        ).normalize()
        
        # Update derived data
        self._calculate_derived_data()
        
        # Clear force and torque accumulators
        self.force_accumulator = Vector3(0, 0, 0)
        self.torque_accumulator = Vector3(0, 0, 0)
        
        # Check for sleep
        self._check_sleep()
        
    def _check_sleep(self):
        """Check if body should go to sleep"""
        kinetic_energy = (float(self.velocity.magnitude_squared()) * float(self.mass) * 0.5 +
                         float(self.angular_velocity.magnitude_squared()) * 0.5)  # Simplified rotational KE
        
        if kinetic_energy < float(self.sleep_threshold):
            self.is_sleeping = True
            self.velocity = Vector3(0, 0, 0)
            self.angular_velocity = Vector3(0, 0, 0)
        else:
            self.is_sleeping = False
            
    def wake_up(self):
        """Wake up sleeping body"""
        self.is_sleeping = False
        
    def get_point_velocity(self, world_point):
        """Get velocity of a point on the rigid body"""
        relative_pos = world_point - self.position
        return self.velocity + self.angular_velocity.cross(relative_pos)
        
    def _invert_matrix(self, matrix):
        """Invert 4x4 matrix (simplified for 3x3 inertia tensor)"""
        # Simplified matrix inversion - real implementation would use proper algorithm
        result = Matrix4()
        
        # For identity matrix, return identity
        for i in range(3):
            for j in range(3):
                if i == j:
                    result.m[i][j] = FixedPoint(1.0 / max(0.001, float(matrix.m[i][j])))
                else:
                    result.m[i][j] = FixedPoint(0)
                    
        return result
        
    def _transpose_matrix(self, matrix):
        """Transpose 4x4 matrix"""
        result = Matrix4()
        
        for i in range(4):
            for j in range(4):
                result.m[i][j] = matrix.m[j][i]
                
        return result

class CollisionShape:
    """Base class for collision shapes"""
    
    def __init__(self):
        self.type = "base"
        
    def get_support_point(self, direction):
        """Get support point in given direction (for GJK)"""
        return Vector3(0, 0, 0)
        
    def get_aabb(self, transform):
        """Get axis-aligned bounding box"""
        return AABB(Vector3(-1, -1, -1), Vector3(1, 1, 1))

class SphereShape(CollisionShape):
    """Sphere collision shape"""
    
    def __init__(self, radius):
        super().__init__()
        self.type = "sphere"
        self.radius = FixedPoint(radius)
        
    def get_support_point(self, direction):
        """Get support point for sphere"""
        return direction.normalize() * self.radius
        
    def get_aabb(self, transform):
        """Get AABB for sphere"""
        r = float(self.radius)
        center = transform.position
        
        return AABB(
            Vector3(float(center.x) - r, float(center.y) - r, float(center.z) - r),
            Vector3(float(center.x) + r, float(center.y) + r, float(center.z) + r)
        )

class BoxShape(CollisionShape):
    """Box collision shape"""
    
    def __init__(self, half_extents):
        super().__init__()
        self.type = "box"
        self.half_extents = half_extents
        
    def get_support_point(self, direction):
        """Get support point for box"""
        return Vector3(
            float(self.half_extents.x) if float(direction.x) > 0 else -float(self.half_extents.x),
            float(self.half_extents.y) if float(direction.y) > 0 else -float(self.half_extents.y),
            float(self.half_extents.z) if float(direction.z) > 0 else -float(self.half_extents.z)
        )
        
    def get_aabb(self, transform):
        """Get AABB for box"""
        # Simplified - doesn't account for rotation
        center = transform.position
        extents = self.half_extents
        
        return AABB(
            center - extents,
            center + extents
        )

class AABB:
    """Axis-Aligned Bounding Box"""
    
    def __init__(self, min_point, max_point):
        self.min = min_point
        self.max = max_point
        
    def intersects(self, other):
        """Test AABB intersection"""
        return (float(self.min.x) <= float(other.max.x) and float(self.max.x) >= float(other.min.x) and
                float(self.min.y) <= float(other.max.y) and float(self.max.y) >= float(other.min.y) and
                float(self.min.z) <= float(other.max.z) and float(self.max.z) >= float(other.min.z))

class Contact:
    """Contact point between two bodies"""
    
    def __init__(self):
        self.body_a = None
        self.body_b = None
        self.point = Vector3(0, 0, 0)
        self.normal = Vector3(0, 1, 0)
        self.penetration = FixedPoint(0)
        self.restitution = FixedPoint(0.5)
        self.friction = FixedPoint(0.5)

class CollisionDetector:
    """Collision detection system"""
    
    def __init__(self):
        pass
        
    def detect_collision(self, body_a, body_b):
        """Detect collision between two bodies"""
        # Broad phase - AABB test
        aabb_a = body_a.collision_shape.get_aabb(body_a)
        aabb_b = body_b.collision_shape.get_aabb(body_b)
        
        if not aabb_a.intersects(aabb_b):
            return None
            
        # Narrow phase - shape-specific tests
        if body_a.collision_shape.type == "sphere" and body_b.collision_shape.type == "sphere":
            return self._sphere_sphere_collision(body_a, body_b)
        elif body_a.collision_shape.type == "box" and body_b.collision_shape.type == "box":
            return self._box_box_collision(body_a, body_b)
        else:
            # Use GJK for general case
            return self._gjk_collision(body_a, body_b)
            
    def _sphere_sphere_collision(self, body_a, body_b):
        """Sphere-sphere collision detection"""
        shape_a = body_a.collision_shape
        shape_b = body_b.collision_shape
        
        distance_vector = body_b.position - body_a.position
        distance = math.sqrt(float(distance_vector.magnitude_squared()))
        
        radius_sum = float(shape_a.radius) + float(shape_b.radius)
        
        if distance < radius_sum:
            contact = Contact()
            contact.body_a = body_a
            contact.body_b = body_b
            
            if distance > 0:
                contact.normal = distance_vector.normalize()
            else:
                contact.normal = Vector3(1, 0, 0)  # Arbitrary separation direction
                
            contact.penetration = FixedPoint(radius_sum - distance)
            contact.point = body_a.position + contact.normal * float(shape_a.radius)
            
            # Combine material properties
            contact.restitution = FixedPoint((float(body_a.restitution) + float(body_b.restitution)) * 0.5)
            contact.friction = FixedPoint((float(body_a.friction) + float(body_b.friction)) * 0.5)
            
            return contact
            
        return None
        
    def _box_box_collision(self, body_a, body_b):
        """Box-box collision detection (simplified SAT)"""
        # Simplified box-box collision - real implementation would use full SAT
        aabb_a = body_a.collision_shape.get_aabb(body_a)
        aabb_b = body_b.collision_shape.get_aabb(body_b)
        
        if aabb_a.intersects(aabb_b):
            contact = Contact()
            contact.body_a = body_a
            contact.body_b = body_b
            
            # Calculate overlap on each axis
            overlap_x = min(float(aabb_a.max.x), float(aabb_b.max.x)) - max(float(aabb_a.min.x), float(aabb_b.min.x))
            overlap_y = min(float(aabb_a.max.y), float(aabb_b.max.y)) - max(float(aabb_a.min.y), float(aabb_b.min.y))
            overlap_z = min(float(aabb_a.max.z), float(aabb_b.max.z)) - max(float(aabb_a.min.z), float(aabb_b.min.z))
            
            # Find minimum overlap axis
            if overlap_x <= overlap_y and overlap_x <= overlap_z:
                contact.normal = Vector3(1 if float(body_b.position.x) > float(body_a.position.x) else -1, 0, 0)
                contact.penetration = FixedPoint(overlap_x)
            elif overlap_y <= overlap_z:
                contact.normal = Vector3(0, 1 if float(body_b.position.y) > float(body_a.position.y) else -1, 0)
                contact.penetration = FixedPoint(overlap_y)
            else:
                contact.normal = Vector3(0, 0, 1 if float(body_b.position.z) > float(body_a.position.z) else -1)
                contact.penetration = FixedPoint(overlap_z)
                
            contact.point = (body_a.position + body_b.position) * 0.5
            contact.restitution = FixedPoint((float(body_a.restitution) + float(body_b.restitution)) * 0.5)
            contact.friction = FixedPoint((float(body_a.friction) + float(body_b.friction)) * 0.5)
            
            return contact
            
        return None
        
    def _gjk_collision(self, body_a, body_b):
        """GJK collision detection algorithm"""
        # Simplified GJK implementation
        # Real implementation would be more robust
        
        # Initial direction
        direction = (body_b.position - body_a.position).normalize()
        
        # Get initial support point
        support_a = self._get_world_support_point(body_a, direction)
        support_b = self._get_world_support_point(body_b, direction * -1.0)
        simplex_point = support_a - support_b
        
        # Simple distance check as fallback
        distance = math.sqrt(float(simplex_point.magnitude_squared()))
        
        if distance < 0.1:  # Collision threshold
            contact = Contact()
            contact.body_a = body_a
            contact.body_b = body_b
            contact.normal = direction
            contact.penetration = FixedPoint(0.1 - distance)
            contact.point = (body_a.position + body_b.position) * 0.5
            contact.restitution = FixedPoint((float(body_a.restitution) + float(body_b.restitution)) * 0.5)
            contact.friction = FixedPoint((float(body_a.friction) + float(body_b.friction)) * 0.5)
            
            return contact
            
        return None
        
    def _get_world_support_point(self, body, direction):
        """Get support point in world space"""
        # Transform direction to local space
        local_direction = self._transform_direction_to_local(direction, body.orientation)
        
        # Get local support point
        local_support = body.collision_shape.get_support_point(local_direction)
        
        # Transform to world space
        world_support = self._transform_point_to_world(local_support, body.position, body.orientation)
        
        return world_support
        
    def _transform_direction_to_local(self, direction, orientation):
        """Transform direction from world to local space"""
        # Use conjugate of quaternion to transform to local space
        conjugate = Quaternion(orientation.w, -orientation.x, -orientation.y, -orientation.z)
        
        # Convert direction to quaternion
        dir_quat = Quaternion(0, float(direction.x), float(direction.y), float(direction.z))
        
        # Transform: local = q* * world * q
        result_quat = conjugate * dir_quat * orientation
        
        return Vector3(result_quat.x, result_quat.y, result_quat.z)
        
    def _transform_point_to_world(self, point, position, orientation):
        """Transform point from local to world space"""
        # Rotate point
        point_quat = Quaternion(0, float(point.x), float(point.y), float(point.z))
        rotated_quat = orientation * point_quat * Quaternion(orientation.w, -orientation.x, -orientation.y, -orientation.z)
        
        rotated_point = Vector3(rotated_quat.x, rotated_quat.y, rotated_quat.z)
        
        # Translate
        return rotated_point + position

class CollisionResolver:
    """Collision response and resolution"""
    
    def __init__(self):
        self.position_iterations = 4
        self.velocity_iterations = 8
        
    def resolve_collision(self, contact):
        """Resolve collision contact"""
        if not contact or not contact.body_a or not contact.body_b:
            return
            
        # Wake up sleeping bodies
        contact.body_a.wake_up()
        contact.body_b.wake_up()
        
        # Resolve interpenetration
        self._resolve_interpenetration(contact)
        
        # Resolve collision impulse
        self._resolve_collision_impulse(contact)
        
    def _resolve_interpenetration(self, contact):
        """Resolve interpenetration by separating bodies"""
        if float(contact.penetration) <= 0:
            return
            
        # Calculate total inverse mass
        total_inverse_mass = float(contact.body_a.inverse_mass) + float(contact.body_b.inverse_mass)
        
        if total_inverse_mass <= 0:
            return  # Both bodies have infinite mass
            
        # Calculate separation per unit of inverse mass
        separation_per_mass = contact.penetration * (1.0 / total_inverse_mass)
        
        # Calculate separation vectors
        separation_a = contact.normal * (float(contact.body_a.inverse_mass) * float(separation_per_mass) * -1.0)
        separation_b = contact.normal * (float(contact.body_b.inverse_mass) * float(separation_per_mass))
        
        # Apply separations
        contact.body_a.position = contact.body_a.position + separation_a
        contact.body_b.position = contact.body_b.position + separation_b
        
    def _resolve_collision_impulse(self, contact):
        """Resolve collision using impulse-based method"""
        # Calculate relative velocity at contact point
        relative_pos_a = contact.point - contact.body_a.position
        relative_pos_b = contact.point - contact.body_b.position
        
        velocity_a = contact.body_a.velocity + contact.body_a.angular_velocity.cross(relative_pos_a)
        velocity_b = contact.body_b.velocity + contact.body_b.angular_velocity.cross(relative_pos_b)
        
        relative_velocity = velocity_a - velocity_b
        
        # Calculate relative velocity along normal
        velocity_along_normal = float(relative_velocity.dot(contact.normal))
        
        # Don't resolve if velocities are separating
        if velocity_along_normal > 0:
            return
            
        # Calculate impulse magnitude
        impulse_magnitude = self._calculate_impulse_magnitude(contact, relative_velocity, relative_pos_a, relative_pos_b)
        
        # Apply impulse
        impulse = contact.normal * impulse_magnitude
        
        contact.body_a.velocity = contact.body_a.velocity - impulse * float(contact.body_a.inverse_mass)
        contact.body_b.velocity = contact.body_b.velocity + impulse * float(contact.body_b.inverse_mass)
        
        # Apply angular impulse
        angular_impulse_a = relative_pos_a.cross(impulse * -1.0)
        angular_impulse_b = relative_pos_b.cross(impulse)
        
        contact.body_a.angular_velocity = contact.body_a.angular_velocity + contact.body_a.inverse_inertia_tensor_world.transform_vector(angular_impulse_a)
        contact.body_b.angular_velocity = contact.body_b.angular_velocity + contact.body_b.inverse_inertia_tensor_world.transform_vector(angular_impulse_b)
        
        # Apply friction impulse
        self._apply_friction_impulse(contact, relative_velocity, relative_pos_a, relative_pos_b, impulse_magnitude)
        
    def _calculate_impulse_magnitude(self, contact, relative_velocity, relative_pos_a, relative_pos_b):
        """Calculate collision impulse magnitude"""
        # Relative velocity along normal
        velocity_along_normal = float(relative_velocity.dot(contact.normal))
        
        # Calculate denominator for impulse equation
        # j = -(1 + e) * v_rel_n / (1/m_a + 1/m_b + (I_a^-1 * (r_a × n) × r_a + I_b^-1 * (r_b × n) × r_b) · n)
        
        inverse_mass_sum = float(contact.body_a.inverse_mass) + float(contact.body_b.inverse_mass)
        
        # Angular components
        angular_a = relative_pos_a.cross(contact.normal)
        angular_a = contact.body_a.inverse_inertia_tensor_world.transform_vector(angular_a)
        angular_a = angular_a.cross(relative_pos_a)
        
        angular_b = relative_pos_b.cross(contact.normal)
        angular_b = contact.body_b.inverse_inertia_tensor_world.transform_vector(angular_b)
        angular_b = angular_b.cross(relative_pos_b)
        
        angular_effect = float((angular_a + angular_b).dot(contact.normal))
        
        denominator = inverse_mass_sum + angular_effect
        
        if denominator <= 0:
            return 0
            
        # Calculate impulse magnitude
        restitution = float(contact.restitution)
        impulse_magnitude = -(1 + restitution) * velocity_along_normal / denominator
        
        return max(0, impulse_magnitude)
        
    def _apply_friction_impulse(self, contact, relative_velocity, relative_pos_a, relative_pos_b, normal_impulse):
        """Apply friction impulse"""
        # Calculate tangent vector (friction direction)
        normal_velocity = contact.normal * float(relative_velocity.dot(contact.normal))
        tangent_velocity = relative_velocity - normal_velocity
        
        tangent_magnitude = math.sqrt(float(tangent_velocity.magnitude_squared()))
        
        if tangent_magnitude < 0.001:
            return  # No tangential velocity
            
        tangent = tangent_velocity.normalize()
        
        # Calculate friction impulse magnitude
        friction_coefficient = float(contact.friction)
        
        # Calculate denominator (same as normal impulse but with tangent)
        inverse_mass_sum = float(contact.body_a.inverse_mass) + float(contact.body_b.inverse_mass)
        
        angular_a = relative_pos_a.cross(tangent)
        angular_a = contact.body_a.inverse_inertia_tensor_world.transform_vector(angular_a)
        angular_a = angular_a.cross(relative_pos_a)
        
        angular_b = relative_pos_b.cross(tangent)
        angular_b = contact.body_b.inverse_inertia_tensor_world.transform_vector(angular_b)
        angular_b = angular_b.cross(relative_pos_b)
        
        angular_effect = float((angular_a + angular_b).dot(tangent))
        denominator = inverse_mass_sum + angular_effect
        
        if denominator <= 0:
            return
            
        friction_impulse_magnitude = -float(relative_velocity.dot(tangent)) / denominator
        
        # Clamp friction impulse (Coulomb friction)
        max_friction = friction_coefficient * normal_impulse
        
        if abs(friction_impulse_magnitude) > max_friction:
            friction_impulse_magnitude = max_friction if friction_impulse_magnitude > 0 else -max_friction
            
        # Apply friction impulse
        friction_impulse = tangent * friction_impulse_magnitude
        
        contact.body_a.velocity = contact.body_a.velocity - friction_impulse * float(contact.body_a.inverse_mass)
        contact.body_b.velocity = contact.body_b.velocity + friction_impulse * float(contact.body_b.inverse_mass)
        
        # Apply angular friction impulse
        angular_friction_a = relative_pos_a.cross(friction_impulse * -1.0)
        angular_friction_b = relative_pos_b.cross(friction_impulse)
        
        contact.body_a.angular_velocity = contact.body_a.angular_velocity + contact.body_a.inverse_inertia_tensor_world.transform_vector(angular_friction_a)
        contact.body_b.angular_velocity = contact.body_b.angular_velocity + contact.body_b.inverse_inertia_tensor_world.transform_vector(angular_friction_b)

class PhysicsWorld:
    """Physics simulation world"""
    
    def __init__(self):
        self.bodies = []
        self.gravity = Vector3(0, -9.81, 0)
        self.collision_detector = CollisionDetector()
        self.collision_resolver = CollisionResolver()
        self.contacts = []
        
    def add_body(self, body):
        """Add rigid body to world"""
        self.bodies.append(body)
        
    def remove_body(self, body):
        """Remove rigid body from world"""
        if body in self.bodies:
            self.bodies.remove(body)
            
    def step(self, dt):
        """Step physics simulation"""
        # Apply gravity
        gravity_force = self.gravity * float(body.mass) if hasattr(body, 'mass') else self.gravity
        
        for body in self.bodies:
            if not body.is_kinematic and float(body.inverse_mass) > 0:
                body.add_force(gravity_force)
                
        # Integrate bodies
        for body in self.bodies:
            body.integrate(dt)
            
        # Detect collisions
        self.contacts.clear()
        
        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                contact = self.collision_detector.detect_collision(self.bodies[i], self.bodies[j])
                if contact:
                    self.contacts.append(contact)
                    
        # Resolve collisions
        for contact in self.contacts:
            self.collision_resolver.resolve_collision(contact)
            
    def set_gravity(self, gravity):
        """Set world gravity"""
        self.gravity = gravity