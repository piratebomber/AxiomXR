"""
Shared memory management for VR frame data
Enables communication between VR runtime and external applications
"""

import time
import struct
import ctypes
from ctypes import wintypes
import sys
import mmap
import os

class SharedMemoryManager:
    """Manages shared memory for frame data exchange"""
    
    def __init__(self):
        self.memory_regions = {}
        self.is_initialized = False
        
    def initialize(self, name, size):
        """Initialize shared memory region"""
        try:
            print(f"Initializing shared memory: {name} ({size} bytes)")
            
            # Create memory region
            region = SharedMemoryRegion(name, size)
            if region.create():
                self.memory_regions[name] = region
                self.is_initialized = True
                return True
            else:
                print(f"Failed to create shared memory region: {name}")
                return False
                
        except Exception as e:
            print(f"Failed to initialize shared memory: {e}")
            return False
            
    def write_frame_data(self, frame_data):
        """Write frame data to shared memory"""
        if not self.is_initialized or not frame_data:
            return False
            
        try:
            # Get the main frame region
            region = self.memory_regions.get("axiomxr_frames")
            if not region:
                return False
                
            # Serialize frame data
            serialized_data = self._serialize_frame(frame_data)
            
            # Write to shared memory
            return region.write(serialized_data)
            
        except Exception as e:
            print(f"Failed to write frame data: {e}")
            return False
            
    def read_frame_data(self, name):
        """Read frame data from shared memory"""
        if not self.is_initialized:
            return None
            
        try:
            region = self.memory_regions.get(name)
            if not region:
                return None
                
            # Read from shared memory
            data = region.read()
            if data:
                return self._deserialize_frame(data)
            return None
            
        except Exception as e:
            print(f"Failed to read frame data: {e}")
            return None
            
    def _serialize_frame(self, frame_data):
        """Serialize frame data to bytes"""
        if not frame_data:
            return b''
            
        height = len(frame_data)
        width = len(frame_data[0]) if height > 0 else 0
        
        # Header: width, height, timestamp
        header = struct.pack('III', width, height, int(time.time() * 1000000))
        
        # Pixel data: RGBA bytes
        pixel_data = bytearray()
        for row in frame_data:
            for pixel in row:
                pixel_data.extend(struct.pack('BBBB', pixel[0], pixel[1], pixel[2], pixel[3]))
                
        return header + pixel_data
        
    def _deserialize_frame(self, data):
        """Deserialize frame data from bytes"""
        if len(data) < 12:  # Minimum header size
            return None
            
        try:
            # Read header
            width, height, timestamp = struct.unpack('III', data[:12])
            
            # Read pixel data
            pixel_data = data[12:]
            expected_size = width * height * 4
            
            if len(pixel_data) < expected_size:
                return None
                
            # Reconstruct frame
            frame = []
            pixel_index = 0
            
            for y in range(height):
                row = []
                for x in range(width):
                    r, g, b, a = struct.unpack('BBBB', pixel_data[pixel_index:pixel_index+4])
                    row.append((r, g, b, a))
                    pixel_index += 4
                frame.append(row)
                
            return frame
            
        except Exception as e:
            print(f"Failed to deserialize frame: {e}")
            return None
            
    def create_region(self, name, size):
        """Create additional shared memory region"""
        if name in self.memory_regions:
            return True
            
        region = SharedMemoryRegion(name, size)
        if region.create():
            self.memory_regions[name] = region
            return True
        return False
        
    def shutdown(self):
        """Shutdown shared memory"""
        for region in self.memory_regions.values():
            region.destroy()
        self.memory_regions.clear()
        self.is_initialized = False
        print("Shared memory shutdown")

class SharedMemoryRegion:
    """Individual shared memory region"""
    
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self.data = None
        self.is_created = False
        
    def create(self):
        """Create shared memory region using platform-specific APIs"""
        try:
            if sys.platform.startswith('win'):
                return self._create_windows_shm()
            else:
                return self._create_posix_shm()
        except Exception as e:
            print(f"Failed to create shared memory region {self.name}: {e}")
            return False
    
    def _create_windows_shm(self):
        """Create Windows shared memory using CreateFileMapping"""
        kernel32 = ctypes.windll.kernel32
        
        # Create file mapping
        self.handle = kernel32.CreateFileMappingW(
            wintypes.HANDLE(-1),  # INVALID_HANDLE_VALUE
            None,  # Security attributes
            0x04,  # PAGE_READWRITE
            0,     # High-order DWORD of size
            self.size,  # Low-order DWORD of size
            self.name  # Name
        )
        
        if not self.handle:
            raise Exception(f"CreateFileMapping failed: {ctypes.get_last_error()}")
        
        # Map view of file
        self.data_ptr = kernel32.MapViewOfFile(
            self.handle,
            0x0006,  # FILE_MAP_ALL_ACCESS
            0, 0,    # Offset
            self.size
        )
        
        if not self.data_ptr:
            kernel32.CloseHandle(self.handle)
            raise Exception(f"MapViewOfFile failed: {ctypes.get_last_error()}")
        
        # Create ctypes array from mapped memory
        self.data = (ctypes.c_ubyte * self.size).from_address(self.data_ptr)
        self.is_created = True
        print(f"Created Windows shared memory: {self.name}")
        return True
    
    def _create_posix_shm(self):
        """Create POSIX shared memory using shm_open/mmap"""
        import tempfile
        
        # Create temporary file for shared memory
        self.temp_file = tempfile.NamedTemporaryFile(delete=False)
        self.temp_file.write(b'\x00' * self.size)
        self.temp_file.flush()
        
        # Memory map the file
        self.mmap_obj = mmap.mmap(self.temp_file.fileno(), self.size)
        self.data = self.mmap_obj
        self.is_created = True
        print(f"Created POSIX shared memory: {self.name}")
        return True
            
    def write(self, data):
        """Write data to shared memory"""
        if not self.is_created or not data:
            return False
            
        try:
            # Write data with bounds checking
            write_size = min(len(data), self.size)
            self.data[:write_size] = data[:write_size]
            return True
            
        except Exception as e:
            print(f"Failed to write to shared memory: {e}")
            return False
            
    def read(self):
        """Read data from shared memory"""
        if not self.is_created:
            return None
            
        try:
            return bytes(self.data)
        except Exception as e:
            print(f"Failed to read from shared memory: {e}")
            return None
            
    def destroy(self):
        """Destroy shared memory region"""
        if self.is_created:
            if sys.platform.startswith('win'):
                self._destroy_windows_shm()
            else:
                self._destroy_posix_shm()
            self.is_created = False
            print(f"Destroyed shared memory region: {self.name}")
    
    def _destroy_windows_shm(self):
        """Destroy Windows shared memory"""
        kernel32 = ctypes.windll.kernel32
        if hasattr(self, 'data_ptr') and self.data_ptr:
            kernel32.UnmapViewOfFile(self.data_ptr)
        if hasattr(self, 'handle') and self.handle:
            kernel32.CloseHandle(self.handle)
        self.data = None
    
    def _destroy_posix_shm(self):
        """Destroy POSIX shared memory"""
        if hasattr(self, 'mmap_obj'):
            self.mmap_obj.close()
        if hasattr(self, 'temp_file'):
            self.temp_file.close()
            os.unlink(self.temp_file.name)
        self.data = None

class FrameMetadata:
    """Metadata for frame synchronization"""
    
    def __init__(self):
        self.frame_number = 0
        self.timestamp = 0.0
        self.eye_data = {}
        self.tracking_data = {}
        
    def serialize(self):
        """Serialize metadata to bytes"""
        # Simple serialization for frame metadata
        data = struct.pack('Qd', self.frame_number, self.timestamp)
        return data
        
    @classmethod
    def deserialize(cls, data):
        """Deserialize metadata from bytes"""
        if len(data) < 16:
            return None
            
        metadata = cls()
        metadata.frame_number, metadata.timestamp = struct.unpack('Qd', data[:16])
        return metadata

class MemoryPool:
    """Memory pool for efficient frame buffer allocation"""
    
    def __init__(self, buffer_size, pool_size=3):
        self.buffer_size = buffer_size
        self.pool_size = pool_size
        self.available_buffers = []
        self.used_buffers = []
        
        # Pre-allocate buffers
        for _ in range(pool_size):
            buffer = bytearray(buffer_size)
            self.available_buffers.append(buffer)
            
    def get_buffer(self):
        """Get an available buffer from the pool"""
        if self.available_buffers:
            buffer = self.available_buffers.pop()
            self.used_buffers.append(buffer)
            return buffer
        else:
            # Pool exhausted, create new buffer
            buffer = bytearray(self.buffer_size)
            self.used_buffers.append(buffer)
            return buffer
            
    def return_buffer(self, buffer):
        """Return buffer to the pool"""
        if buffer in self.used_buffers:
            self.used_buffers.remove(buffer)
            self.available_buffers.append(buffer)
            
    def clear(self):
        """Clear all buffers"""
        self.available_buffers.extend(self.used_buffers)
        self.used_buffers.clear()