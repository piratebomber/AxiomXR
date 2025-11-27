"""
Performance monitoring and optimization utilities
Provides frame timing, profiling, and optimization tools for VR
"""

import time
import threading
import ctypes
from ctypes import wintypes
import sys
from collections import deque

class PerformanceMonitor:
    """Real-time performance monitoring system"""
    
    def __init__(self, history_size=1000):
        self.history_size = history_size
        self.frame_times = deque(maxlen=history_size)
        self.render_times = deque(maxlen=history_size)
        self.present_times = deque(maxlen=history_size)
        
        self.current_frame_start = 0
        self.current_render_start = 0
        self.current_present_start = 0
        
        self.target_frame_time = 1.0 / 90.0  # 90 Hz target
        self.dropped_frames = 0
        self.total_frames = 0
        
        # High-resolution timer
        self.timer = HighResolutionTimer()
        
    def begin_frame(self):
        """Mark the beginning of a frame"""
        self.current_frame_start = self.timer.get_time()
        self.total_frames += 1
        
    def end_frame(self):
        """Mark the end of a frame"""
        frame_time = self.timer.get_time() - self.current_frame_start
        self.frame_times.append(frame_time)
        
        # Check for dropped frame
        if frame_time > self.target_frame_time * 1.5:
            self.dropped_frames += 1
            
    def begin_render(self):
        """Mark the beginning of rendering"""
        self.current_render_start = self.timer.get_time()
        
    def end_render(self):
        """Mark the end of rendering"""
        render_time = self.timer.get_time() - self.current_render_start
        self.render_times.append(render_time)
        
    def begin_present(self):
        """Mark the beginning of frame presentation"""
        self.current_present_start = self.timer.get_time()
        
    def end_present(self):
        """Mark the end of frame presentation"""
        present_time = self.timer.get_time() - self.current_present_start
        self.present_times.append(present_time)
        
    def get_fps(self):
        """Get current FPS"""
        if not self.frame_times:
            return 0.0
        
        recent_times = list(self.frame_times)[-60:]  # Last 60 frames
        if len(recent_times) < 2:
            return 0.0
        
        avg_frame_time = sum(recent_times) / len(recent_times)
        return 1.0 / avg_frame_time if avg_frame_time > 0 else 0.0
        
    def get_frame_time_ms(self):
        """Get average frame time in milliseconds"""
        if not self.frame_times:
            return 0.0
        
        recent_times = list(self.frame_times)[-60:]
        return (sum(recent_times) / len(recent_times)) * 1000.0
        
    def get_render_time_ms(self):
        """Get average render time in milliseconds"""
        if not self.render_times:
            return 0.0
        
        recent_times = list(self.render_times)[-60:]
        return (sum(recent_times) / len(recent_times)) * 1000.0
        
    def get_present_time_ms(self):
        """Get average present time in milliseconds"""
        if not self.present_times:
            return 0.0
        
        recent_times = list(self.present_times)[-60:]
        return (sum(recent_times) / len(recent_times)) * 1000.0
        
    def get_dropped_frame_percentage(self):
        """Get percentage of dropped frames"""
        if self.total_frames == 0:
            return 0.0
        return (self.dropped_frames / self.total_frames) * 100.0
        
    def get_performance_stats(self):
        """Get comprehensive performance statistics"""
        return {
            'fps': self.get_fps(),
            'frame_time_ms': self.get_frame_time_ms(),
            'render_time_ms': self.get_render_time_ms(),
            'present_time_ms': self.get_present_time_ms(),
            'dropped_frames': self.dropped_frames,
            'total_frames': self.total_frames,
            'dropped_percentage': self.get_dropped_frame_percentage()
        }

class HighResolutionTimer:
    """High-resolution timer for precise timing measurements"""
    
    def __init__(self):
        if sys.platform.startswith('win'):
            self._init_windows_timer()
        else:
            self._init_posix_timer()
            
    def _init_windows_timer(self):
        """Initialize Windows high-resolution timer"""
        self.kernel32 = ctypes.windll.kernel32
        
        # Get performance counter frequency
        self.frequency = wintypes.LARGE_INTEGER()
        self.kernel32.QueryPerformanceFrequency(ctypes.byref(self.frequency))
        self.freq_float = float(self.frequency.value)
        
        # Function prototypes
        self.kernel32.QueryPerformanceCounter.argtypes = [ctypes.POINTER(wintypes.LARGE_INTEGER)]
        self.kernel32.QueryPerformanceCounter.restype = wintypes.BOOL
        
    def _init_posix_timer(self):
        """Initialize POSIX timer"""
        # Use time.perf_counter for high resolution
        pass
        
    def get_time(self):
        """Get current high-resolution time"""
        if sys.platform.startswith('win'):
            counter = wintypes.LARGE_INTEGER()
            self.kernel32.QueryPerformanceCounter(ctypes.byref(counter))
            return float(counter.value) / self.freq_float
        else:
            return time.perf_counter()

class FramePacer:
    """Frame pacing system for consistent frame delivery"""
    
    def __init__(self, target_fps=90):
        self.target_fps = target_fps
        self.target_frame_time = 1.0 / target_fps
        self.timer = HighResolutionTimer()
        self.last_frame_time = 0
        self.frame_debt = 0.0  # Accumulated timing debt
        
    def wait_for_next_frame(self):
        """Wait for the next frame to maintain target FPS"""
        current_time = self.timer.get_time()
        
        if self.last_frame_time > 0:
            elapsed = current_time - self.last_frame_time
            sleep_time = self.target_frame_time - elapsed - self.frame_debt
            
            if sleep_time > 0:
                # High-precision sleep
                self._precise_sleep(sleep_time)
                
                # Update debt for next frame
                actual_elapsed = self.timer.get_time() - self.last_frame_time
                self.frame_debt = actual_elapsed - self.target_frame_time
            else:
                # We're behind, accumulate debt
                self.frame_debt = -sleep_time
                
        self.last_frame_time = self.timer.get_time()
        
    def _precise_sleep(self, sleep_time):
        """High-precision sleep implementation"""
        if sys.platform.startswith('win'):
            self._windows_precise_sleep(sleep_time)
        else:
            self._posix_precise_sleep(sleep_time)
            
    def _windows_precise_sleep(self, sleep_time):
        """Windows high-precision sleep using multimedia timers"""
        try:
            # Use timeBeginPeriod/timeEndPeriod for higher resolution
            winmm = ctypes.windll.winmm
            winmm.timeBeginPeriod(1)  # 1ms resolution
            
            # Sleep for most of the time
            if sleep_time > 0.002:  # 2ms
                time.sleep(sleep_time - 0.001)
            
            # Busy wait for the remainder
            target_time = self.timer.get_time() + sleep_time
            while self.timer.get_time() < target_time:
                pass
                
            winmm.timeEndPeriod(1)
            
        except Exception:
            # Fallback to regular sleep
            time.sleep(sleep_time)
            
    def _posix_precise_sleep(self, sleep_time):
        """POSIX high-precision sleep"""
        # Use nanosleep for better precision
        if sleep_time > 0.001:  # 1ms
            time.sleep(sleep_time - 0.0005)
        
        # Busy wait for remainder
        target_time = self.timer.get_time() + sleep_time
        while self.timer.get_time() < target_time:
            pass

class CPUProfiler:
    """CPU profiling utilities"""
    
    def __init__(self):
        self.profiles = {}
        self.active_profiles = {}
        
    def begin_profile(self, name):
        """Begin profiling a section"""
        self.active_profiles[name] = time.perf_counter()
        
    def end_profile(self, name):
        """End profiling a section"""
        if name in self.active_profiles:
            elapsed = time.perf_counter() - self.active_profiles[name]
            
            if name not in self.profiles:
                self.profiles[name] = deque(maxlen=100)
            
            self.profiles[name].append(elapsed)
            del self.active_profiles[name]
            
    def get_profile_stats(self, name):
        """Get statistics for a profile"""
        if name not in self.profiles or not self.profiles[name]:
            return None
        
        times = list(self.profiles[name])
        return {
            'avg_ms': (sum(times) / len(times)) * 1000.0,
            'min_ms': min(times) * 1000.0,
            'max_ms': max(times) * 1000.0,
            'samples': len(times)
        }
        
    def get_all_profiles(self):
        """Get all profile statistics"""
        return {name: self.get_profile_stats(name) 
                for name in self.profiles.keys()}

class MemoryProfiler:
    """Memory usage profiling"""
    
    def __init__(self):
        self.baseline_memory = self._get_memory_usage()
        
    def _get_memory_usage(self):
        """Get current memory usage"""
        if sys.platform.startswith('win'):
            return self._get_windows_memory()
        else:
            return self._get_posix_memory()
            
    def _get_windows_memory(self):
        """Get Windows process memory usage"""
        try:
            import psutil
            process = psutil.Process()
            return process.memory_info().rss
        except ImportError:
            # Fallback using Windows API
            try:
                kernel32 = ctypes.windll.kernel32
                psapi = ctypes.windll.psapi
                
                process = kernel32.GetCurrentProcess()
                
                class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                    _fields_ = [
                        ('cb', wintypes.DWORD),
                        ('PageFaultCount', wintypes.DWORD),
                        ('PeakWorkingSetSize', ctypes.c_size_t),
                        ('WorkingSetSize', ctypes.c_size_t),
                        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                        ('PagefileUsage', ctypes.c_size_t),
                        ('PeakPagefileUsage', ctypes.c_size_t)
                    ]
                
                counters = PROCESS_MEMORY_COUNTERS()
                counters.cb = ctypes.sizeof(counters)
                
                psapi.GetProcessMemoryInfo(
                    process, ctypes.byref(counters), counters.cb
                )
                
                return counters.WorkingSetSize
            except Exception:
                return 0
                
    def _get_posix_memory(self):
        """Get POSIX process memory usage"""
        try:
            import resource
            return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        except Exception:
            return 0
            
    def get_memory_usage_mb(self):
        """Get current memory usage in MB"""
        return self._get_memory_usage() / (1024 * 1024)
        
    def get_memory_delta_mb(self):
        """Get memory usage delta from baseline in MB"""
        current = self._get_memory_usage()
        return (current - self.baseline_memory) / (1024 * 1024)

class ProfileContext:
    """Context manager for profiling"""
    
    def __init__(self, profiler, name):
        self.profiler = profiler
        self.name = name
        
    def __enter__(self):
        self.profiler.begin_profile(self.name)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.profiler.end_profile(self.name)

# Global profiler instances
cpu_profiler = CPUProfiler()
memory_profiler = MemoryProfiler()

def profile(name):
    """Decorator for profiling functions"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            with ProfileContext(cpu_profiler, name):
                return func(*args, **kwargs)
        return wrapper
    return decorator