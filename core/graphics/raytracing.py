"""
Software Ray Tracing Engine
Implements real-time ray tracing for reflections, shadows, and global illumination
"""

import math
from core.math.fixed_point import Vector3, FixedPoint

class Ray:
    """Ray with origin and direction"""
    
    def __init__(self, origin, direction):
        self.origin = origin
        self.direction = direction.normalize()
        self.t_min = FixedPoint(0.001)
        self.t_max = FixedPoint(1000.0)
        
    def at(self, t):
        """Get point along ray at parameter t"""
        return self.origin + self.direction * t

class HitRecord:
    """Ray-surface intersection record"""
    
    def __init__(self):
        self.point = Vector3(0, 0, 0)
        self.normal = Vector3(0, 1, 0)
        self.t = FixedPoint(0)
        self.front_face = True
        self.material = None
        self.u = FixedPoint(0)
        self.v = FixedPoint(0)
        
    def set_face_normal(self, ray, outward_normal):
        """Set face normal based on ray direction"""
        self.front_face = float(ray.direction.dot(outward_normal)) < 0
        self.normal = outward_normal if self.front_face else outward_normal * -1.0

class Sphere:
    """Ray-traceable sphere primitive"""
    
    def __init__(self, center, radius, material):
        self.center = center
        self.radius = radius
        self.material = material
        
    def hit(self, ray, t_min, t_max):
        """Test ray-sphere intersection"""
        oc = ray.origin - self.center
        a = ray.direction.dot(ray.direction)
        half_b = oc.dot(ray.direction)
        c = oc.dot(oc) - self.radius * self.radius
        
        discriminant = half_b * half_b - a * c
        
        if float(discriminant) < 0:
            return None
            
        sqrtd = FixedPoint(math.sqrt(float(discriminant)))
        
        # Find nearest root in acceptable range
        root = (half_b * -1.0 - sqrtd) / a
        if float(root) < float(t_min) or float(t_max) < float(root):
            root = (half_b * -1.0 + sqrtd) / a
            if float(root) < float(t_min) or float(t_max) < float(root):
                return None
                
        # Create hit record
        hit_rec = HitRecord()
        hit_rec.t = root
        hit_rec.point = ray.at(root)
        
        outward_normal = (hit_rec.point - self.center) / self.radius
        hit_rec.set_face_normal(ray, outward_normal)
        hit_rec.material = self.material
        
        # Calculate UV coordinates
        self._get_sphere_uv(outward_normal, hit_rec)
        
        return hit_rec
        
    def _get_sphere_uv(self, point, hit_rec):
        """Calculate UV coordinates for sphere"""
        theta = math.acos(-float(point.y))
        phi = math.atan2(-float(point.z), float(point.x)) + math.pi
        
        hit_rec.u = FixedPoint(phi / (2 * math.pi))
        hit_rec.v = FixedPoint(theta / math.pi)

class Plane:
    """Ray-traceable plane primitive"""
    
    def __init__(self, point, normal, material):
        self.point = point
        self.normal = normal.normalize()
        self.material = material
        
    def hit(self, ray, t_min, t_max):
        """Test ray-plane intersection"""
        denom = self.normal.dot(ray.direction)
        
        if abs(float(denom)) < 1e-6:  # Ray parallel to plane
            return None
            
        t = (self.point - ray.origin).dot(self.normal) / denom
        
        if float(t) < float(t_min) or float(t) > float(t_max):
            return None
            
        hit_rec = HitRecord()
        hit_rec.t = t
        hit_rec.point = ray.at(t)
        hit_rec.set_face_normal(ray, self.normal)
        hit_rec.material = self.material
        
        return hit_rec

class Triangle:
    """Ray-traceable triangle primitive"""
    
    def __init__(self, v0, v1, v2, material):
        self.v0 = v0
        self.v1 = v1
        self.v2 = v2
        self.material = material
        
        # Precompute normal
        edge1 = v1 - v0
        edge2 = v2 - v0
        self.normal = edge1.cross(edge2).normalize()
        
    def hit(self, ray, t_min, t_max):
        """Möller-Trumbore ray-triangle intersection"""
        edge1 = self.v1 - self.v0
        edge2 = self.v2 - self.v0
        
        h = ray.direction.cross(edge2)
        a = edge1.dot(h)
        
        if abs(float(a)) < 1e-6:  # Ray parallel to triangle
            return None
            
        f = FixedPoint(1.0 / float(a))
        s = ray.origin - self.v0
        u = f * s.dot(h)
        
        if float(u) < 0.0 or float(u) > 1.0:
            return None
            
        q = s.cross(edge1)
        v = f * ray.direction.dot(q)
        
        if float(v) < 0.0 or float(u) + float(v) > 1.0:
            return None
            
        t = f * edge2.dot(q)
        
        if float(t) < float(t_min) or float(t) > float(t_max):
            return None
            
        hit_rec = HitRecord()
        hit_rec.t = t
        hit_rec.point = ray.at(t)
        hit_rec.set_face_normal(ray, self.normal)
        hit_rec.material = self.material
        hit_rec.u = u
        hit_rec.v = FixedPoint(float(v))
        
        return hit_rec

class BVHNode:
    """Bounding Volume Hierarchy node for acceleration"""
    
    def __init__(self):
        self.left = None
        self.right = None
        self.bbox = None
        self.primitive = None
        
    def hit(self, ray, t_min, t_max):
        """Test BVH node intersection"""
        if not self.bbox.hit(ray, t_min, t_max):
            return None
            
        if self.primitive:  # Leaf node
            return self.primitive.hit(ray, t_min, t_max)
            
        # Internal node - test children
        hit_left = self.left.hit(ray, t_min, t_max) if self.left else None
        hit_right = self.right.hit(ray, t_min, t_max) if self.right else None
        
        if hit_left and hit_right:
            return hit_left if float(hit_left.t) < float(hit_right.t) else hit_right
        elif hit_left:
            return hit_left
        else:
            return hit_right

class AABB:
    """Axis-Aligned Bounding Box"""
    
    def __init__(self, min_point=None, max_point=None):
        self.min = min_point or Vector3(0, 0, 0)
        self.max = max_point or Vector3(0, 0, 0)
        
    def hit(self, ray, t_min, t_max):
        """Ray-AABB intersection test"""
        for axis in range(3):
            ray_dir = getattr(ray.direction, ['x', 'y', 'z'][axis])
            ray_orig = getattr(ray.origin, ['x', 'y', 'z'][axis])
            box_min = getattr(self.min, ['x', 'y', 'z'][axis])
            box_max = getattr(self.max, ['x', 'y', 'z'][axis])
            
            if abs(float(ray_dir)) < 1e-6:  # Ray parallel to slab
                if float(ray_orig) < float(box_min) or float(ray_orig) > float(box_max):
                    return False
            else:
                inv_dir = FixedPoint(1.0 / float(ray_dir))
                t0 = (box_min - ray_orig) * inv_dir
                t1 = (box_max - ray_orig) * inv_dir
                
                if float(inv_dir) < 0:
                    t0, t1 = t1, t0
                    
                t_min = max(float(t_min), float(t0))
                t_max = min(float(t_max), float(t1))
                
                if t_min > t_max:
                    return False
                    
        return True
        
    def expand(self, point):
        """Expand bounding box to include point"""
        self.min = Vector3(
            min(float(self.min.x), float(point.x)),
            min(float(self.min.y), float(point.y)),
            min(float(self.min.z), float(point.z))
        )
        self.max = Vector3(
            max(float(self.max.x), float(point.x)),
            max(float(self.max.y), float(point.y)),
            max(float(self.max.z), float(point.z))
        )

class RayTracingMaterial:
    """Material for ray tracing"""
    
    def __init__(self, material_type='lambertian'):
        self.type = material_type
        self.albedo = Vector3(0.5, 0.5, 0.5)
        self.roughness = FixedPoint(0.0)
        self.ior = FixedPoint(1.5)  # Index of refraction
        self.emission = Vector3(0, 0, 0)
        
    def scatter(self, ray_in, hit_rec):
        """Calculate scattered ray and attenuation"""
        if self.type == 'lambertian':
            return self._scatter_lambertian(ray_in, hit_rec)
        elif self.type == 'metal':
            return self._scatter_metal(ray_in, hit_rec)
        elif self.type == 'dielectric':
            return self._scatter_dielectric(ray_in, hit_rec)
        elif self.type == 'emissive':
            return self._scatter_emissive(ray_in, hit_rec)
        else:
            return None, Vector3(0, 0, 0)
            
    def _scatter_lambertian(self, ray_in, hit_rec):
        """Lambertian (diffuse) scattering"""
        scatter_direction = hit_rec.normal + self._random_unit_vector()
        
        # Catch degenerate scatter direction
        if self._near_zero(scatter_direction):
            scatter_direction = hit_rec.normal
            
        scattered = Ray(hit_rec.point, scatter_direction)
        attenuation = self.albedo
        
        return scattered, attenuation
        
    def _scatter_metal(self, ray_in, hit_rec):
        """Metal reflection scattering"""
        reflected = self._reflect(ray_in.direction, hit_rec.normal)
        reflected = reflected + self._random_unit_vector() * float(self.roughness)
        
        scattered = Ray(hit_rec.point, reflected)
        attenuation = self.albedo
        
        # Only scatter if reflection is above surface
        if float(scattered.direction.dot(hit_rec.normal)) > 0:
            return scattered, attenuation
        else:
            return None, Vector3(0, 0, 0)
            
    def _scatter_dielectric(self, ray_in, hit_rec):
        """Dielectric (glass) scattering with refraction"""
        attenuation = Vector3(1, 1, 1)  # Glass doesn't absorb
        
        refraction_ratio = 1.0 / float(self.ior) if hit_rec.front_face else float(self.ior)
        
        unit_direction = ray_in.direction.normalize()
        cos_theta = min(float(unit_direction * -1.0).dot(hit_rec.normal), 1.0)
        sin_theta = math.sqrt(1.0 - cos_theta * cos_theta)
        
        cannot_refract = refraction_ratio * sin_theta > 1.0
        
        if cannot_refract or self._reflectance(cos_theta, refraction_ratio) > self._random_float():
            direction = self._reflect(unit_direction, hit_rec.normal)
        else:
            direction = self._refract(unit_direction, hit_rec.normal, refraction_ratio)
            
        scattered = Ray(hit_rec.point, direction)
        return scattered, attenuation
        
    def _scatter_emissive(self, ray_in, hit_rec):
        """Emissive material (light source)"""
        return None, self.emission
        
    def _reflect(self, v, n):
        """Reflect vector v about normal n"""
        return v - n * (2 * v.dot(n))
        
    def _refract(self, uv, n, etai_over_etat):
        """Refract vector using Snell's law"""
        cos_theta = min(float((uv * -1.0).dot(n)), 1.0)
        r_out_perp = (uv + n * cos_theta) * etai_over_etat
        r_out_parallel = n * (-math.sqrt(abs(1.0 - float(r_out_perp.magnitude_squared()))))
        return r_out_perp + r_out_parallel
        
    def _reflectance(self, cosine, ref_idx):
        """Schlick's approximation for reflectance"""
        r0 = (1 - ref_idx) / (1 + ref_idx)
        r0 = r0 * r0
        return r0 + (1 - r0) * ((1 - cosine) ** 5)
        
    def _random_unit_vector(self):
        """Generate random unit vector"""
        # Simplified random vector generation
        import random
        theta = random.uniform(0, 2 * math.pi)
        phi = random.uniform(0, math.pi)
        
        x = math.sin(phi) * math.cos(theta)
        y = math.sin(phi) * math.sin(theta)
        z = math.cos(phi)
        
        return Vector3(x, y, z)
        
    def _random_float(self):
        """Generate random float [0,1)"""
        import random
        return random.random()
        
    def _near_zero(self, v):
        """Check if vector is near zero"""
        s = 1e-8
        return abs(float(v.x)) < s and abs(float(v.y)) < s and abs(float(v.z)) < s

class RayTracer:
    """Main ray tracing engine"""
    
    def __init__(self):
        self.primitives = []
        self.lights = []
        self.bvh_root = None
        self.max_depth = 10
        self.samples_per_pixel = 4
        self.background_color = Vector3(0.1, 0.1, 0.2)
        
    def add_primitive(self, primitive):
        """Add primitive to scene"""
        self.primitives.append(primitive)
        
    def add_light(self, light):
        """Add light to scene"""
        self.lights.append(light)
        
    def build_bvh(self):
        """Build BVH acceleration structure"""
        if not self.primitives:
            return
            
        self.bvh_root = self._build_bvh_recursive(self.primitives, 0)
        
    def _build_bvh_recursive(self, primitives, depth):
        """Recursively build BVH"""
        node = BVHNode()
        
        # Calculate bounding box for all primitives
        bbox = AABB()
        for primitive in primitives:
            prim_bbox = self._get_primitive_bbox(primitive)
            if prim_bbox:
                bbox.expand(prim_bbox.min)
                bbox.expand(prim_bbox.max)
        node.bbox = bbox
        
        # Leaf node condition
        if len(primitives) == 1:
            node.primitive = primitives[0]
            return node
            
        # Split primitives
        axis = depth % 3  # Cycle through x, y, z axes
        primitives.sort(key=lambda p: self._get_primitive_center(p, axis))
        
        mid = len(primitives) // 2
        node.left = self._build_bvh_recursive(primitives[:mid], depth + 1)
        node.right = self._build_bvh_recursive(primitives[mid:], depth + 1)
        
        return node
        
    def _get_primitive_bbox(self, primitive):
        """Get bounding box for primitive"""
        if isinstance(primitive, Sphere):
            r = primitive.radius
            return AABB(
                primitive.center - Vector3(float(r), float(r), float(r)),
                primitive.center + Vector3(float(r), float(r), float(r))
            )
        # Add other primitive types as needed
        return None
        
    def _get_primitive_center(self, primitive, axis):
        """Get primitive center coordinate for sorting"""
        if isinstance(primitive, Sphere):
            return getattr(primitive.center, ['x', 'y', 'z'][axis])
        return 0
        
    def trace_ray(self, ray, depth=0):
        """Trace a ray through the scene"""
        if depth >= self.max_depth:
            return Vector3(0, 0, 0)
            
        # Find closest intersection
        hit_rec = self._hit_scene(ray, FixedPoint(0.001), FixedPoint(1000.0))
        
        if hit_rec:
            # Handle emissive materials
            if hit_rec.material.type == 'emissive':
                return hit_rec.material.emission
                
            # Scatter ray
            scattered, attenuation = hit_rec.material.scatter(ray, hit_rec)
            
            if scattered:
                # Recursive ray tracing
                scattered_color = self.trace_ray(scattered, depth + 1)
                return Vector3(
                    float(attenuation.x) * float(scattered_color.x),
                    float(attenuation.y) * float(scattered_color.y),
                    float(attenuation.z) * float(scattered_color.z)
                )
            else:
                return Vector3(0, 0, 0)
        else:
            # Background color
            return self.background_color
            
    def _hit_scene(self, ray, t_min, t_max):
        """Find closest ray intersection in scene"""
        if self.bvh_root:
            return self.bvh_root.hit(ray, t_min, t_max)
        else:
            # Brute force intersection testing
            closest_hit = None
            closest_t = float(t_max)
            
            for primitive in self.primitives:
                hit = primitive.hit(ray, t_min, FixedPoint(closest_t))
                if hit and float(hit.t) < closest_t:
                    closest_hit = hit
                    closest_t = float(hit.t)
                    
            return closest_hit
            
    def render_pixel(self, x, y, camera):
        """Render a single pixel with anti-aliasing"""
        color = Vector3(0, 0, 0)
        
        for _ in range(self.samples_per_pixel):
            # Add random offset for anti-aliasing
            u = (x + self._random_float()) / camera.width
            v = (y + self._random_float()) / camera.height
            
            ray = camera.get_ray(u, v)
            pixel_color = self.trace_ray(ray)
            
            color = color + pixel_color
            
        # Average samples
        scale = 1.0 / self.samples_per_pixel
        color = color * scale
        
        # Gamma correction
        color = Vector3(
            math.sqrt(max(0, float(color.x))),
            math.sqrt(max(0, float(color.y))),
            math.sqrt(max(0, float(color.z)))
        )
        
        return color
        
    def _random_float(self):
        """Generate random float [0,1)"""
        import random
        return random.random()

class RayTracingCamera:
    """Camera for ray tracing"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.position = Vector3(0, 0, 0)
        self.target = Vector3(0, 0, -1)
        self.up = Vector3(0, 1, 0)
        self.fov = 45.0
        self.aspect_ratio = width / height
        
        self._update_camera_vectors()
        
    def _update_camera_vectors(self):
        """Update camera coordinate system"""
        self.forward = (self.target - self.position).normalize()
        self.right = self.forward.cross(self.up).normalize()
        self.camera_up = self.right.cross(self.forward)
        
        # Calculate viewport dimensions
        theta = math.radians(self.fov)
        half_height = math.tan(theta / 2)
        half_width = self.aspect_ratio * half_height
        
        self.viewport_u = self.right * (2 * half_width)
        self.viewport_v = self.camera_up * (2 * half_height)
        self.viewport_lower_left = (self.position - 
                                   self.viewport_u * 0.5 - 
                                   self.viewport_v * 0.5 - 
                                   self.forward)
        
    def get_ray(self, u, v):
        """Get ray for screen coordinates (u,v) in [0,1]"""
        direction = (self.viewport_lower_left + 
                    self.viewport_u * u + 
                    self.viewport_v * v - 
                    self.position).normalize()
        
        return Ray(self.position, direction)