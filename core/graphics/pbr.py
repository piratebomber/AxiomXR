"""
Physically Based Rendering (PBR) system
Implements metallic-roughness workflow with full BRDF calculations
"""

import math
from core.math.fixed_point import Vector3, FixedPoint

class Material:
    """PBR Material with metallic-roughness workflow"""
    
    def __init__(self):
        self.albedo = Vector3(0.5, 0.5, 0.5)
        self.metallic = FixedPoint(0.0)
        self.roughness = FixedPoint(0.5)
        self.normal = Vector3(0, 1, 0)
        self.emission = Vector3(0, 0, 0)
        self.ao = FixedPoint(1.0)
        
        # Texture maps
        self.albedo_map = None
        self.metallic_map = None
        self.roughness_map = None
        self.normal_map = None
        self.emission_map = None
        self.ao_map = None

class Light:
    """Light source for PBR calculations"""
    
    def __init__(self, light_type='directional'):
        self.type = light_type  # directional, point, spot
        self.position = Vector3(0, 10, 0)
        self.direction = Vector3(0, -1, 0)
        self.color = Vector3(1, 1, 1)
        self.intensity = FixedPoint(1.0)
        self.range = FixedPoint(100.0)
        self.spot_angle = FixedPoint(math.pi / 4)

class PBRRenderer:
    """Physically Based Renderer"""
    
    def __init__(self):
        self.lights = []
        self.environment_map = None
        self.irradiance_map = None
        self.prefiltered_map = None
        self.brdf_lut = None
        
    def add_light(self, light):
        """Add light to scene"""
        self.lights.append(light)
        
    def shade_pixel(self, material, world_pos, view_dir, normal):
        """Calculate PBR shading for a pixel"""
        # Sample material properties
        albedo = self._sample_albedo(material, world_pos)
        metallic = self._sample_metallic(material, world_pos)
        roughness = self._sample_roughness(material, world_pos)
        
        # Calculate F0 (surface reflection at normal incidence)
        f0 = self._calculate_f0(albedo, metallic)
        
        # Initialize output color
        color = Vector3(0, 0, 0)
        
        # Direct lighting
        for light in self.lights:
            light_contribution = self._calculate_direct_lighting(
                light, material, world_pos, view_dir, normal, albedo, metallic, roughness, f0
            )
            color = color + light_contribution
            
        # Indirect lighting (IBL)
        if self.environment_map:
            ibl_contribution = self._calculate_ibl(
                material, world_pos, view_dir, normal, albedo, metallic, roughness, f0
            )
            color = color + ibl_contribution
            
        # Emission
        emission = self._sample_emission(material, world_pos)
        color = color + emission
        
        return color
        
    def _sample_albedo(self, material, world_pos):
        """Sample albedo from material"""
        if material.albedo_map:
            return self._sample_texture(material.albedo_map, world_pos)
        return material.albedo
        
    def _sample_metallic(self, material, world_pos):
        """Sample metallic value from material"""
        if material.metallic_map:
            sampled = self._sample_texture(material.metallic_map, world_pos)
            return FixedPoint(float(sampled.x))  # Use red channel
        return material.metallic
        
    def _sample_roughness(self, material, world_pos):
        """Sample roughness value from material"""
        if material.roughness_map:
            sampled = self._sample_texture(material.roughness_map, world_pos)
            return FixedPoint(float(sampled.y))  # Use green channel
        return material.roughness
        
    def _sample_emission(self, material, world_pos):
        """Sample emission from material"""
        if material.emission_map:
            return self._sample_texture(material.emission_map, world_pos)
        return material.emission
        
    def _sample_texture(self, texture, world_pos):
        """Sample texture at world position (simplified UV mapping)"""
        # Simplified texture sampling - real implementation would use proper UV coordinates
        u = (float(world_pos.x) % 1.0 + 1.0) % 1.0
        v = (float(world_pos.z) % 1.0 + 1.0) % 1.0
        
        if hasattr(texture, 'sample'):
            return texture.sample(u, v)
        
        # Default color if no texture
        return Vector3(0.5, 0.5, 0.5)
        
    def _calculate_f0(self, albedo, metallic):
        """Calculate F0 for PBR"""
        # Dielectric F0 (plastic/non-metal)
        dielectric_f0 = Vector3(0.04, 0.04, 0.04)
        
        # Metallic F0 uses albedo
        metallic_f0 = albedo
        
        # Lerp between dielectric and metallic
        metallic_val = float(metallic)
        return Vector3(
            float(dielectric_f0.x) * (1 - metallic_val) + float(metallic_f0.x) * metallic_val,
            float(dielectric_f0.y) * (1 - metallic_val) + float(metallic_f0.y) * metallic_val,
            float(dielectric_f0.z) * (1 - metallic_val) + float(metallic_f0.z) * metallic_val
        )
        
    def _calculate_direct_lighting(self, light, material, world_pos, view_dir, normal, albedo, metallic, roughness, f0):
        """Calculate direct lighting contribution"""
        # Calculate light direction and attenuation
        light_dir, attenuation = self._calculate_light_params(light, world_pos)
        
        if attenuation <= 0:
            return Vector3(0, 0, 0)
            
        # Calculate half vector
        half_vec = (light_dir + view_dir).normalize()
        
        # Calculate dot products
        n_dot_l = max(0, float(normal.dot(light_dir)))
        n_dot_v = max(0, float(normal.dot(view_dir)))
        n_dot_h = max(0, float(normal.dot(half_vec)))
        v_dot_h = max(0, float(view_dir.dot(half_vec)))
        
        if n_dot_l <= 0:
            return Vector3(0, 0, 0)
            
        # Calculate BRDF components
        D = self._distribution_ggx(n_dot_h, roughness)
        G = self._geometry_smith(n_dot_v, n_dot_l, roughness)
        F = self._fresnel_schlick(v_dot_h, f0)
        
        # Calculate specular BRDF
        numerator = D * G
        denominator = 4.0 * n_dot_v * n_dot_l + 0.0001  # Prevent division by zero
        specular = numerator / denominator
        
        # Calculate diffuse component
        kS = F  # Specular contribution
        kD = Vector3(1, 1, 1) - kS  # Diffuse contribution
        
        # Metallic surfaces don't have diffuse
        metallic_val = float(metallic)
        kD = kD * (1.0 - metallic_val)
        
        # Lambertian diffuse
        diffuse = albedo * (1.0 / math.pi)
        
        # Combine diffuse and specular
        brdf = kD * diffuse + F * specular
        
        # Final color
        radiance = light.color * float(light.intensity) * attenuation
        
        return Vector3(
            float(brdf.x) * float(radiance.x) * n_dot_l,
            float(brdf.y) * float(radiance.y) * n_dot_l,
            float(brdf.z) * float(radiance.z) * n_dot_l
        )
        
    def _calculate_light_params(self, light, world_pos):
        """Calculate light direction and attenuation"""
        if light.type == 'directional':
            light_dir = light.direction * -1.0
            light_dir = light_dir.normalize()
            attenuation = 1.0
            
        elif light.type == 'point':
            light_vec = light.position - world_pos
            distance = math.sqrt(float(light_vec.magnitude_squared()))
            light_dir = light_vec.normalize()
            
            # Inverse square law with linear falloff
            range_val = float(light.range)
            if distance >= range_val:
                attenuation = 0.0
            else:
                attenuation = 1.0 / (1.0 + distance * distance / (range_val * range_val))
                
        elif light.type == 'spot':
            light_vec = light.position - world_pos
            distance = math.sqrt(float(light_vec.magnitude_squared()))
            light_dir = light_vec.normalize()
            
            # Distance attenuation
            range_val = float(light.range)
            if distance >= range_val:
                attenuation = 0.0
            else:
                dist_atten = 1.0 / (1.0 + distance * distance / (range_val * range_val))
                
                # Spot cone attenuation
                spot_dir = light.direction.normalize()
                cos_angle = float(light_dir.dot(spot_dir))
                cos_outer = math.cos(float(light.spot_angle))
                cos_inner = math.cos(float(light.spot_angle) * 0.7)  # Inner cone
                
                if cos_angle < cos_outer:
                    spot_atten = 0.0
                elif cos_angle > cos_inner:
                    spot_atten = 1.0
                else:
                    spot_atten = (cos_angle - cos_outer) / (cos_inner - cos_outer)
                    
                attenuation = dist_atten * spot_atten
        else:
            light_dir = Vector3(0, 1, 0)
            attenuation = 0.0
            
        return light_dir, attenuation
        
    def _distribution_ggx(self, n_dot_h, roughness):
        """GGX/Trowbridge-Reitz normal distribution function"""
        alpha = float(roughness) * float(roughness)
        alpha2 = alpha * alpha
        
        denom = n_dot_h * n_dot_h * (alpha2 - 1.0) + 1.0
        denom = math.pi * denom * denom
        
        return alpha2 / denom
        
    def _geometry_schlick_ggx(self, n_dot_v, roughness):
        """Schlick-GGX geometry function"""
        r = float(roughness) + 1.0
        k = (r * r) / 8.0
        
        denom = n_dot_v * (1.0 - k) + k
        return n_dot_v / denom
        
    def _geometry_smith(self, n_dot_v, n_dot_l, roughness):
        """Smith geometry function"""
        ggx2 = self._geometry_schlick_ggx(n_dot_v, roughness)
        ggx1 = self._geometry_schlick_ggx(n_dot_l, roughness)
        
        return ggx1 * ggx2
        
    def _fresnel_schlick(self, cos_theta, f0):
        """Schlick's approximation for Fresnel reflectance"""
        f0_x, f0_y, f0_z = float(f0.x), float(f0.y), float(f0.z)
        
        fresnel_factor = (1.0 - cos_theta) ** 5
        
        return Vector3(
            f0_x + (1.0 - f0_x) * fresnel_factor,
            f0_y + (1.0 - f0_y) * fresnel_factor,
            f0_z + (1.0 - f0_z) * fresnel_factor
        )
        
    def _calculate_ibl(self, material, world_pos, view_dir, normal, albedo, metallic, roughness, f0):
        """Calculate image-based lighting (IBL)"""
        if not self.irradiance_map or not self.prefiltered_map:
            return Vector3(0, 0, 0)
            
        # Reflection vector for specular IBL
        reflect_vec = self._reflect(view_dir * -1.0, normal)
        
        # Sample irradiance for diffuse
        irradiance = self._sample_irradiance_map(normal)
        
        # Sample prefiltered environment for specular
        n_dot_v = max(0, float(normal.dot(view_dir)))
        prefiltered = self._sample_prefiltered_map(reflect_vec, roughness)
        
        # Sample BRDF LUT
        brdf_sample = self._sample_brdf_lut(n_dot_v, float(roughness))
        
        # Calculate diffuse IBL
        kS = self._fresnel_schlick(n_dot_v, f0)
        kD = Vector3(1, 1, 1) - kS
        kD = kD * (1.0 - float(metallic))
        
        diffuse_ibl = kD * albedo * irradiance
        
        # Calculate specular IBL
        specular_ibl = prefiltered * (kS * brdf_sample.x + Vector3(brdf_sample.y, brdf_sample.y, brdf_sample.y))
        
        # Ambient occlusion
        ao_factor = float(material.ao)
        
        return (diffuse_ibl + specular_ibl) * ao_factor
        
    def _reflect(self, incident, normal):
        """Calculate reflection vector"""
        return incident - normal * (2.0 * incident.dot(normal))
        
    def _sample_irradiance_map(self, normal):
        """Sample irradiance map (simplified)"""
        # Simplified irradiance sampling - real implementation would use spherical harmonics
        return Vector3(0.1, 0.1, 0.1)  # Ambient lighting
        
    def _sample_prefiltered_map(self, reflect_vec, roughness):
        """Sample prefiltered environment map"""
        # Simplified prefiltered sampling
        return Vector3(0.05, 0.05, 0.05)  # Weak specular reflection
        
    def _sample_brdf_lut(self, n_dot_v, roughness):
        """Sample BRDF lookup table"""
        # Simplified BRDF LUT - real implementation would use precomputed texture
        return Vector3(0.5, 0.5, 0.0)  # Scale and bias for Fresnel

class Texture:
    """Texture class for PBR materials"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.data = [[(128, 128, 128, 255) for _ in range(width)] for _ in range(height)]
        
    def sample(self, u, v):
        """Sample texture at UV coordinates"""
        x = int(u * self.width) % self.width
        y = int(v * self.height) % self.height
        
        pixel = self.data[y][x]
        return Vector3(pixel[0] / 255.0, pixel[1] / 255.0, pixel[2] / 255.0)
        
    def set_pixel(self, x, y, color):
        """Set pixel color"""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.data[y][x] = color