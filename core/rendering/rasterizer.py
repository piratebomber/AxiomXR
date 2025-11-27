"""
Software rasterizer for VR rendering
Implements triangle rasterization, depth testing, and pixel shading
"""

from core.math.fixed_point import FixedPoint, Vector3

class Vertex:
    """Vertex data structure"""
    def __init__(self, position, normal=None, uv=None, color=None):
        self.position = position  # Vector3
        self.normal = normal or Vector3(0, 1, 0)
        self.uv = uv or (0, 0)
        self.color = color or (255, 255, 255, 255)

class Triangle:
    """Triangle primitive"""
    def __init__(self, v0, v1, v2):
        self.vertices = [v0, v1, v2]

class FrameBuffer:
    """Frame buffer with color and depth"""
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.color_buffer = [[(0, 0, 0, 255) for _ in range(width)] for _ in range(height)]
        self.depth_buffer = [[float('inf') for _ in range(width)] for _ in range(height)]
        
    def clear(self, color=(0, 0, 0, 255)):
        """Clear buffers"""
        for y in range(self.height):
            for x in range(self.width):
                self.color_buffer[y][x] = color
                self.depth_buffer[y][x] = float('inf')
                
    def set_pixel(self, x, y, color, depth):
        """Set pixel with depth test"""
        if 0 <= x < self.width and 0 <= y < self.height:
            if depth < self.depth_buffer[y][x]:
                self.depth_buffer[y][x] = depth
                self.color_buffer[y][x] = color
                return True
        return False

class SoftwareRasterizer:
    """Software rasterizer implementation"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.framebuffer = FrameBuffer(width, height)
        
    def clear(self, color=(0, 0, 0, 255)):
        """Clear the framebuffer"""
        self.framebuffer.clear(color)
        
    def draw_triangle(self, triangle):
        """Rasterize a triangle"""
        # Get screen coordinates
        v0 = self._to_screen_coords(triangle.vertices[0])
        v1 = self._to_screen_coords(triangle.vertices[1])
        v2 = self._to_screen_coords(triangle.vertices[2])
        
        # Bounding box
        min_x = max(0, int(min(v0[0], v1[0], v2[0])))
        max_x = min(self.width - 1, int(max(v0[0], v1[0], v2[0])))
        min_y = max(0, int(min(v0[1], v1[1], v2[1])))
        max_y = min(self.height - 1, int(max(v0[1], v1[1], v2[1])))
        
        # Rasterize pixels in bounding box
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                # Barycentric coordinates
                bary = self._barycentric(x, y, v0, v1, v2)
                
                if bary[0] >= 0 and bary[1] >= 0 and bary[2] >= 0:
                    # Interpolate depth
                    depth = bary[0] * v0[2] + bary[1] * v1[2] + bary[2] * v2[2]
                    
                    # Interpolate color
                    color = self._interpolate_color(bary, triangle.vertices)
                    
                    # Set pixel
                    self.framebuffer.set_pixel(x, y, color, depth)
                    
    def _to_screen_coords(self, vertex):
        """Convert vertex to screen coordinates"""
        # Assume vertex.position is already in NDC (-1 to 1)
        x = (float(vertex.position.x) + 1.0) * 0.5 * self.width
        y = (1.0 - float(vertex.position.y)) * 0.5 * self.height
        z = float(vertex.position.z)
        return (x, y, z)
        
    def _barycentric(self, x, y, v0, v1, v2):
        """Calculate barycentric coordinates"""
        denom = (v1[1] - v2[1]) * (v0[0] - v2[0]) + (v2[0] - v1[0]) * (v0[1] - v2[1])
        
        if abs(denom) < 1e-10:
            return (-1, -1, -1)  # Degenerate triangle
            
        a = ((v1[1] - v2[1]) * (x - v2[0]) + (v2[0] - v1[0]) * (y - v2[1])) / denom
        b = ((v2[1] - v0[1]) * (x - v2[0]) + (v0[0] - v2[0]) * (y - v2[1])) / denom
        c = 1 - a - b
        
        return (a, b, c)
        
    def _interpolate_color(self, bary, vertices):
        """Interpolate vertex colors using barycentric coordinates"""
        r = int(bary[0] * vertices[0].color[0] + bary[1] * vertices[1].color[0] + bary[2] * vertices[2].color[0])
        g = int(bary[0] * vertices[0].color[1] + bary[1] * vertices[1].color[1] + bary[2] * vertices[2].color[1])
        b = int(bary[0] * vertices[0].color[2] + bary[1] * vertices[1].color[2] + bary[2] * vertices[2].color[2])
        a = int(bary[0] * vertices[0].color[3] + bary[1] * vertices[1].color[3] + bary[2] * vertices[2].color[3])
        
        return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), max(0, min(255, a)))
        
    def get_framebuffer(self):
        """Get the current framebuffer"""
        return self.framebuffer

class Mesh:
    """3D Mesh containing triangles"""
    def __init__(self):
        self.triangles = []
        
    def add_triangle(self, triangle):
        """Add a triangle to the mesh"""
        self.triangles.append(triangle)
        
    @staticmethod
    def create_cube():
        """Create a simple cube mesh"""
        mesh = Mesh()
        
        # Cube vertices
        vertices = [
            Vector3(-1, -1, -1), Vector3(1, -1, -1), Vector3(1, 1, -1), Vector3(-1, 1, -1),  # Back
            Vector3(-1, -1, 1), Vector3(1, -1, 1), Vector3(1, 1, 1), Vector3(-1, 1, 1)       # Front
        ]
        
        # Cube faces (triangles)
        faces = [
            # Back face
            (0, 1, 2), (0, 2, 3),
            # Front face
            (4, 6, 5), (4, 7, 6),
            # Left face
            (0, 3, 7), (0, 7, 4),
            # Right face
            (1, 5, 6), (1, 6, 2),
            # Bottom face
            (0, 4, 5), (0, 5, 1),
            # Top face
            (3, 2, 6), (3, 6, 7)
        ]
        
        colors = [
            (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255),
            (255, 255, 0, 255), (255, 0, 255, 255), (0, 255, 255, 255)
        ]
        
        for i, face in enumerate(faces):
            color = colors[i // 2]  # Two triangles per face
            v0 = Vertex(vertices[face[0]], color=color)
            v1 = Vertex(vertices[face[1]], color=color)
            v2 = Vertex(vertices[face[2]], color=color)
            mesh.add_triangle(Triangle(v0, v1, v2))
            
        return mesh