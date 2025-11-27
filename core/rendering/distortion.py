"""
Lens distortion correction for VR displays
Implements barrel distortion correction and chromatic aberration compensation
"""

import math

class DistortionCorrection:
    """Handles lens distortion correction for VR optics"""
    
    def __init__(self):
        # Distortion coefficients (typical values for VR lenses)
        self.k1 = 0.22  # Barrel distortion
        self.k2 = 0.24  # Additional barrel distortion
        self.chromatic_aberration = 0.004  # Chromatic aberration offset
        
        # Lens center (normalized coordinates)
        self.lens_center_x = 0.5
        self.lens_center_y = 0.5
        
        # Scale factor
        self.scale = 1.0
        
        self.width = 0
        self.height = 0
        
    def initialize(self, width, height):
        """Initialize distortion correction for given resolution"""
        self.width = width
        self.height = height
        
    def apply_distortion(self, framebuffer):
        """Apply barrel distortion correction to framebuffer"""
        corrected_buffer = [[(0, 0, 0, 255) for _ in range(self.width)] for _ in range(self.height)]
        
        for y in range(self.height):
            for x in range(self.width):
                # Normalize coordinates to [-1, 1]
                nx = (x / self.width - 0.5) * 2.0
                ny = (y / self.height - 0.5) * 2.0
                
                # Calculate distance from lens center
                dx = nx - (self.lens_center_x - 0.5) * 2.0
                dy = ny - (self.lens_center_y - 0.5) * 2.0
                r_squared = dx * dx + dy * dy
                
                # Apply barrel distortion
                distortion_factor = 1.0 + self.k1 * r_squared + self.k2 * r_squared * r_squared
                
                # Distort coordinates
                distorted_x = dx * distortion_factor
                distorted_y = dy * distortion_factor
                
                # Convert back to pixel coordinates
                source_x = int((distorted_x / 2.0 + 0.5) * self.width)
                source_y = int((distorted_y / 2.0 + 0.5) * self.height)
                
                # Sample from source if within bounds
                if 0 <= source_x < self.width and 0 <= source_y < self.height:
                    # Apply chromatic aberration correction
                    color = self._sample_with_chromatic_aberration(
                        framebuffer, source_x, source_y, dx, dy, r_squared
                    )
                    corrected_buffer[y][x] = color
                    
        return corrected_buffer
        
    def _sample_with_chromatic_aberration(self, framebuffer, x, y, dx, dy, r_squared):
        """Sample color with chromatic aberration correction"""
        # Different distortion for RGB channels
        red_offset = self.chromatic_aberration * r_squared
        blue_offset = -self.chromatic_aberration * r_squared
        
        # Sample red channel with offset
        red_x = int(x + dx * red_offset)
        red_y = int(y + dy * red_offset)
        red = framebuffer.color_buffer[y][x][0] if 0 <= red_x < self.width and 0 <= red_y < self.height else 0
        
        # Sample green channel (no offset)
        green = framebuffer.color_buffer[y][x][1]
        
        # Sample blue channel with offset
        blue_x = int(x + dx * blue_offset)
        blue_y = int(y + dy * blue_offset)
        blue = framebuffer.color_buffer[y][x][2] if 0 <= blue_x < self.width and 0 <= blue_y < self.height else 0
        
        # Alpha channel
        alpha = framebuffer.color_buffer[y][x][3]
        
        return (red, green, blue, alpha)
        
    def set_distortion_parameters(self, k1, k2, chromatic_aberration):
        """Set distortion correction parameters"""
        self.k1 = k1
        self.k2 = k2
        self.chromatic_aberration = chromatic_aberration
        
    def set_lens_center(self, x, y):
        """Set lens center position (normalized coordinates)"""
        self.lens_center_x = x
        self.lens_center_y = y

class WarpMesh:
    """Pre-computed warp mesh for efficient distortion correction"""
    
    def __init__(self, width, height, mesh_resolution=32):
        self.width = width
        self.height = height
        self.mesh_resolution = mesh_resolution
        self.vertices = []
        self.indices = []
        
    def generate_mesh(self, distortion):
        """Generate warp mesh based on distortion parameters"""
        self.vertices = []
        self.indices = []
        
        # Generate vertices
        for v in range(self.mesh_resolution + 1):
            for u in range(self.mesh_resolution + 1):
                # Normalized coordinates
                x = u / self.mesh_resolution
                y = v / self.mesh_resolution
                
                # Apply inverse distortion to get source coordinates
                source_x, source_y = self._apply_inverse_distortion(x, y, distortion)
                
                # Store vertex (screen pos, texture pos)
                vertex = {
                    'screen_x': x * self.width,
                    'screen_y': y * self.height,
                    'texture_x': source_x,
                    'texture_y': source_y
                }
                self.vertices.append(vertex)
                
        # Generate indices for triangles
        for v in range(self.mesh_resolution):
            for u in range(self.mesh_resolution):
                # Quad indices
                i0 = v * (self.mesh_resolution + 1) + u
                i1 = i0 + 1
                i2 = i0 + (self.mesh_resolution + 1)
                i3 = i2 + 1
                
                # Two triangles per quad
                self.indices.extend([i0, i1, i2, i1, i3, i2])
                
    def _apply_inverse_distortion(self, x, y, distortion):
        """Apply inverse distortion to get source texture coordinates"""
        # Convert to centered coordinates
        dx = (x - 0.5) * 2.0
        dy = (y - 0.5) * 2.0
        
        # Calculate radius
        r_squared = dx * dx + dy * dy
        
        # Apply inverse barrel distortion (approximation)
        inv_distortion = 1.0 / (1.0 + distortion.k1 * r_squared + distortion.k2 * r_squared * r_squared)
        
        # Apply inverse distortion
        source_dx = dx * inv_distortion
        source_dy = dy * inv_distortion
        
        # Convert back to normalized coordinates
        source_x = source_dx / 2.0 + 0.5
        source_y = source_dy / 2.0 + 0.5
        
        return source_x, source_y