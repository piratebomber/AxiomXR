"""
Fixed-point mathematics for high-performance VR calculations
Provides stable, deterministic math operations without floating-point precision issues
"""

class FixedPoint:
    """Fixed-point number representation with 16.16 format"""
    SCALE = 1 << 16  # 65536
    
    def __init__(self, value=0):
        if isinstance(value, float):
            self.raw = int(value * self.SCALE)
        elif isinstance(value, int):
            self.raw = value << 16
        else:
            self.raw = value
            
    def __add__(self, other):
        if isinstance(other, FixedPoint):
            return FixedPoint._from_raw(self.raw + other.raw)
        return FixedPoint._from_raw(self.raw + (other << 16))
        
    def __sub__(self, other):
        if isinstance(other, FixedPoint):
            return FixedPoint._from_raw(self.raw - other.raw)
        return FixedPoint._from_raw(self.raw - (other << 16))
        
    def __mul__(self, other):
        if isinstance(other, FixedPoint):
            return FixedPoint._from_raw((self.raw * other.raw) >> 16)
        return FixedPoint._from_raw(self.raw * other)
        
    def __truediv__(self, other):
        if isinstance(other, FixedPoint):
            return FixedPoint._from_raw((self.raw << 16) // other.raw)
        return FixedPoint._from_raw(self.raw // other)
        
    def __float__(self):
        return self.raw / self.SCALE
        
    def __int__(self):
        return self.raw >> 16
        
    @classmethod
    def _from_raw(cls, raw_value):
        fp = cls()
        fp.raw = raw_value
        return fp

class Vector3:
    """3D Vector with fixed-point components"""
    def __init__(self, x=0, y=0, z=0):
        self.x = FixedPoint(x)
        self.y = FixedPoint(y)
        self.z = FixedPoint(z)
        
    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
        
    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)
        
    def __mul__(self, scalar):
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)
        
    def dot(self, other):
        return self.x * other.x + self.y * other.y + self.z * other.z
        
    def cross(self, other):
        return Vector3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )
        
    def magnitude_squared(self):
        return self.dot(self)
        
    def normalize(self):
        mag_sq = self.magnitude_squared()
        if float(mag_sq) > 0:
            inv_mag = FixedPoint(1.0 / (float(mag_sq) ** 0.5))
            return self * inv_mag
        return Vector3()

class Matrix4:
    """4x4 Matrix for transformations"""
    def __init__(self):
        self.m = [[FixedPoint(0) for _ in range(4)] for _ in range(4)]
        # Identity matrix
        for i in range(4):
            self.m[i][i] = FixedPoint(1)
            
    def __mul__(self, other):
        result = Matrix4()
        for i in range(4):
            for j in range(4):
                result.m[i][j] = FixedPoint(0)
                for k in range(4):
                    result.m[i][j] = result.m[i][j] + self.m[i][k] * other.m[k][j]
        return result
        
    def transform_vector(self, vec):
        """Transform a 3D vector (treating as homogeneous with w=1)"""
        x = self.m[0][0] * vec.x + self.m[0][1] * vec.y + self.m[0][2] * vec.z + self.m[0][3]
        y = self.m[1][0] * vec.x + self.m[1][1] * vec.y + self.m[1][2] * vec.z + self.m[1][3]
        z = self.m[2][0] * vec.x + self.m[2][1] * vec.y + self.m[2][2] * vec.z + self.m[2][3]
        return Vector3(x, y, z)
        
    @staticmethod
    def perspective(fov, aspect, near, far):
        """Create perspective projection matrix"""
        matrix = Matrix4()
        f = FixedPoint(1.0 / (float(fov) * 0.5))
        
        matrix.m[0][0] = f / FixedPoint(aspect)
        matrix.m[1][1] = f
        matrix.m[2][2] = FixedPoint((far + near) / (near - far))
        matrix.m[2][3] = FixedPoint((2 * far * near) / (near - far))
        matrix.m[3][2] = FixedPoint(-1)
        matrix.m[3][3] = FixedPoint(0)
        
        return matrix
        
    @staticmethod
    def look_at(eye, target, up):
        """Create view matrix"""
        forward = (target - eye).normalize()
        right = forward.cross(up).normalize()
        up_new = right.cross(forward)
        
        matrix = Matrix4()
        matrix.m[0][0] = right.x
        matrix.m[0][1] = right.y
        matrix.m[0][2] = right.z
        matrix.m[1][0] = up_new.x
        matrix.m[1][1] = up_new.y
        matrix.m[1][2] = up_new.z
        matrix.m[2][0] = FixedPoint(-1) * forward.x
        matrix.m[2][1] = FixedPoint(-1) * forward.y
        matrix.m[2][2] = FixedPoint(-1) * forward.z
        matrix.m[0][3] = FixedPoint(-1) * right.dot(eye)
        matrix.m[1][3] = FixedPoint(-1) * up_new.dot(eye)
        matrix.m[2][3] = forward.dot(eye)
        
        return matrix

class Quaternion:
    """Quaternion for stable rotations"""
    def __init__(self, w=1, x=0, y=0, z=0):
        self.w = FixedPoint(w)
        self.x = FixedPoint(x)
        self.y = FixedPoint(y)
        self.z = FixedPoint(z)
        
    def __mul__(self, other):
        """Quaternion multiplication"""
        w = self.w * other.w - self.x * other.x - self.y * other.y - self.z * other.z
        x = self.w * other.x + self.x * other.w + self.y * other.z - self.z * other.y
        y = self.w * other.y - self.x * other.z + self.y * other.w + self.z * other.x
        z = self.w * other.z + self.x * other.y - self.y * other.x + self.z * other.w
        return Quaternion(w, x, y, z)
        
    def normalize(self):
        """Normalize quaternion"""
        mag_sq = self.w * self.w + self.x * self.x + self.y * self.y + self.z * self.z
        if float(mag_sq) > 0:
            inv_mag = FixedPoint(1.0 / (float(mag_sq) ** 0.5))
            return Quaternion(self.w * inv_mag, self.x * inv_mag, 
                            self.y * inv_mag, self.z * inv_mag)
        return Quaternion()
        
    def to_matrix(self):
        """Convert to rotation matrix"""
        matrix = Matrix4()
        
        xx = self.x * self.x
        yy = self.y * self.y
        zz = self.z * self.z
        xy = self.x * self.y
        xz = self.x * self.z
        yz = self.y * self.z
        wx = self.w * self.x
        wy = self.w * self.y
        wz = self.w * self.z
        
        matrix.m[0][0] = FixedPoint(1) - FixedPoint(2) * (yy + zz)
        matrix.m[0][1] = FixedPoint(2) * (xy - wz)
        matrix.m[0][2] = FixedPoint(2) * (xz + wy)
        
        matrix.m[1][0] = FixedPoint(2) * (xy + wz)
        matrix.m[1][1] = FixedPoint(1) - FixedPoint(2) * (xx + zz)
        matrix.m[1][2] = FixedPoint(2) * (yz - wx)
        
        matrix.m[2][0] = FixedPoint(2) * (xz - wy)
        matrix.m[2][1] = FixedPoint(2) * (yz + wx)
        matrix.m[2][2] = FixedPoint(1) - FixedPoint(2) * (xx + yy)
        
        return matrix