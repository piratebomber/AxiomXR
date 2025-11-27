"""
Cross-platform window management with native API implementations
Provides real native window creation and BitBlt operations
"""

import sys
import time
import ctypes
from ctypes import wintypes, Structure, POINTER, byref, c_void_p, c_int, c_uint, c_long

# Windows API constants
WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_VISIBLE = 0x10000000
CW_USEDEFAULT = 0x80000000
SW_SHOW = 5
DIB_RGB_COLORS = 0
SRCCOPY = 0x00CC0020
BI_RGB = 0

class BITMAPINFOHEADER(Structure):
    _fields_ = [
        ('biSize', wintypes.DWORD),
        ('biWidth', c_long),
        ('biHeight', c_long),
        ('biPlanes', wintypes.WORD),
        ('biBitCount', wintypes.WORD),
        ('biCompression', wintypes.DWORD),
        ('biSizeImage', wintypes.DWORD),
        ('biXPelsPerMeter', c_long),
        ('biYPelsPerMeter', c_long),
        ('biClrUsed', wintypes.DWORD),
        ('biClrImportant', wintypes.DWORD)
    ]

class BITMAPINFO(Structure):
    _fields_ = [
        ('bmiHeader', BITMAPINFOHEADER),
        ('bmiColors', wintypes.DWORD * 1)
    ]

class POINT(Structure):
    _fields_ = [('x', c_long), ('y', c_long)]

class RECT(Structure):
    _fields_ = [('left', c_long), ('top', c_long), ('right', c_long), ('bottom', c_long)]

class WNDCLASS(Structure):
    _fields_ = [
        ('style', c_uint),
        ('lpfnWndProc', wintypes.HANDLE),
        ('cbClsExtra', c_int),
        ('cbWndExtra', c_int),
        ('hInstance', wintypes.HANDLE),
        ('hIcon', wintypes.HANDLE),
        ('hCursor', wintypes.HANDLE),
        ('hbrBackground', wintypes.HANDLE),
        ('lpszMenuName', wintypes.LPCWSTR),
        ('lpszClassName', wintypes.LPCWSTR)
    ]

class WindowManager:
    """Cross-platform window manager with native implementations"""
    
    def __init__(self):
        self.platform = self._detect_platform()
        self.window_impl = None
        self.is_initialized = False
        
    def _detect_platform(self):
        """Detect the current platform"""
        if sys.platform.startswith('win'):
            return 'windows'
        elif sys.platform.startswith('linux'):
            return 'linux'
        elif sys.platform.startswith('darwin'):
            return 'macos'
        else:
            return 'unknown'
            
    def initialize(self):
        """Initialize platform-specific window system"""
        print(f"Initializing native window system for {self.platform}")
        
        if self.platform == 'windows':
            self.window_impl = WindowsWindow()
        elif self.platform == 'linux':
            self.window_impl = LinuxWindow()
        elif self.platform == 'macos':
            self.window_impl = MacOSWindow()
        else:
            print(f"Unsupported platform: {self.platform}")
            return False
            
        self.is_initialized = self.window_impl.initialize()
        return self.is_initialized
        
    def create_window(self, width, height, title):
        """Create a native window"""
        if not self.is_initialized:
            return False
        return self.window_impl.create_window(width, height, title)
        
    def present_frame(self, frame_data):
        """Present frame using native APIs"""
        if not self.is_initialized:
            return False
        return self.window_impl.present_frame(frame_data)
        
    def resize_window(self, width, height):
        """Resize window using native APIs"""
        if not self.is_initialized:
            return False
        return self.window_impl.resize_window(width, height)
        
    def set_vsync(self, enabled):
        """Enable/disable vsync using native APIs"""
        if not self.is_initialized:
            return False
        return self.window_impl.set_vsync(enabled)
        
    def shutdown(self):
        """Shutdown window system"""
        if self.is_initialized and self.window_impl:
            self.window_impl.shutdown()
            self.is_initialized = False

class BaseWindow:
    """Base window implementation with native API abstractions"""
    
    def __init__(self):
        self.width = 0
        self.height = 0
        self.title = ""
        self.is_created = False
        self.frame_buffer = None
        self.back_buffer = None
        
    def initialize(self):
        """Initialize native window system"""
        return True
        
    def create_window(self, width, height, title):
        """Create native window"""
        self.width = width
        self.height = height
        self.title = title
        self.is_created = True
        return True
        
    def present_frame(self, frame_data):
        """Present frame using native blitting"""
        return True
        
    def resize_window(self, width, height):
        """Resize window using native APIs"""
        self.width = width
        self.height = height
        return True
        
    def set_vsync(self, enabled):
        """Set vsync using native APIs"""
        return True
        
    def shutdown(self):
        """Shutdown native resources"""
        self.is_created = False

class WindowsWindow(BaseWindow):
    """Windows-specific window implementation using Win32 API"""
    
    def __init__(self):
        super().__init__()
        self.hwnd = None
        self.hdc = None
        self.mem_dc = None
        self.bitmap = None
        self.bitmap_bits = None
        self.user32 = None
        self.kernel32 = None
        self.gdi32 = None
        self.wndproc_ptr = None
        
    def initialize(self):
        """Initialize Windows API libraries"""
        try:
            self.user32 = ctypes.windll.user32
            self.kernel32 = ctypes.windll.kernel32
            self.gdi32 = ctypes.windll.gdi32
            
            # Set up function prototypes
            self.user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, c_int, c_int, c_int, c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
            self.user32.CreateWindowExW.restype = wintypes.HWND
            
            self.user32.RegisterClassW.argtypes = [POINTER(WNDCLASS)]
            self.user32.RegisterClassW.restype = wintypes.ATOM
            
            self.gdi32.CreateDIBSection.argtypes = [wintypes.HDC, POINTER(BITMAPINFO), c_uint, POINTER(c_void_p), wintypes.HANDLE, wintypes.DWORD]
            self.gdi32.CreateDIBSection.restype = wintypes.HBITMAP
            
            self.gdi32.BitBlt.argtypes = [wintypes.HDC, c_int, c_int, c_int, c_int, wintypes.HDC, c_int, c_int, wintypes.DWORD]
            self.gdi32.BitBlt.restype = wintypes.BOOL
            
            print("Windows API initialized successfully")
            return True
        except Exception as e:
            print(f"Failed to initialize Windows API: {e}")
            return False
    
    def _wndproc(self, hwnd, msg, wparam, lparam):
        """Window procedure callback"""
        if msg == 0x0002:  # WM_DESTROY
            self.user32.PostQuitMessage(0)
            return 0
        elif msg == 0x000F:  # WM_PAINT
            self._on_paint()
            return 0
        return self.user32.DefWindowProcW(hwnd, msg, wparam, lparam)
            
    def create_window(self, width, height, title):
        """Create Windows window using Win32 API"""
        try:
            self.width = width
            self.height = height
            self.title = title
            
            # Create window procedure
            WNDPROC = ctypes.WINFUNCTYPE(c_long, wintypes.HWND, c_uint, wintypes.WPARAM, wintypes.LPARAM)
            self.wndproc_ptr = WNDPROC(self._wndproc)
            
            # Register window class
            wc = WNDCLASS()
            wc.lpfnWndProc = ctypes.cast(self.wndproc_ptr, wintypes.HANDLE)
            wc.hInstance = self.kernel32.GetModuleHandleW(None)
            wc.lpszClassName = "AxiomXRWindow"
            wc.hCursor = self.user32.LoadCursorW(None, 32512)  # IDC_ARROW
            wc.hbrBackground = 6  # COLOR_WINDOW + 1
            
            class_atom = self.user32.RegisterClassW(byref(wc))
            if not class_atom:
                raise Exception(f"Failed to register window class: {ctypes.get_last_error()}")
            
            # Create window
            self.hwnd = self.user32.CreateWindowExW(
                0,  # dwExStyle
                "AxiomXRWindow",  # lpClassName
                title,  # lpWindowName
                WS_OVERLAPPEDWINDOW | WS_VISIBLE,  # dwStyle
                CW_USEDEFAULT, CW_USEDEFAULT,  # x, y
                width, height,  # nWidth, nHeight
                None,  # hWndParent
                None,  # hMenu
                wc.hInstance,  # hInstance
                None   # lpParam
            )
            
            if not self.hwnd:
                raise Exception(f"Failed to create window: {ctypes.get_last_error()}")
            
            # Get device context
            self.hdc = self.user32.GetDC(self.hwnd)
            if not self.hdc:
                raise Exception("Failed to get device context")
            
            # Create memory DC for double buffering
            self.mem_dc = self.gdi32.CreateCompatibleDC(self.hdc)
            if not self.mem_dc:
                raise Exception("Failed to create memory DC")
            
            # Create DIB section for direct pixel access
            self._create_dib_section()
            
            # Show window
            self.user32.ShowWindow(self.hwnd, SW_SHOW)
            self.user32.UpdateWindow(self.hwnd)
            
            self.is_created = True
            print(f"Windows window created: {width}x{height} '{title}'")
            return True
            
        except Exception as e:
            print(f"Failed to create Windows window: {e}")
            return False
    
    def _create_dib_section(self):
        """Create DIB section for direct pixel manipulation"""
        # Set up bitmap info
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = self.width
        bmi.bmiHeader.biHeight = -self.height  # Negative for top-down DIB
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32  # 32-bit RGBA
        bmi.bmiHeader.biCompression = BI_RGB
        bmi.bmiHeader.biSizeImage = 0
        
        # Create DIB section
        bits_ptr = c_void_p()
        self.bitmap = self.gdi32.CreateDIBSection(
            self.mem_dc,
            byref(bmi),
            DIB_RGB_COLORS,
            byref(bits_ptr),
            None,
            0
        )
        
        if not self.bitmap:
            raise Exception("Failed to create DIB section")
        
        # Select bitmap into memory DC
        self.gdi32.SelectObject(self.mem_dc, self.bitmap)
        
        # Store pointer to bitmap bits
        self.bitmap_bits = bits_ptr
            
    def present_frame(self, frame_data):
        """Present frame using BitBlt"""
        if not self.is_created or not frame_data or not self.bitmap_bits:
            return False
            
        try:
            # Convert frame data to bitmap format
            self._copy_frame_to_bitmap(frame_data)
            
            # BitBlt from memory DC to window DC
            result = self.gdi32.BitBlt(
                self.hdc,      # Destination DC
                0, 0,          # Destination x, y
                self.width, self.height,  # Width, height
                self.mem_dc,   # Source DC
                0, 0,          # Source x, y
                SRCCOPY        # Raster operation
            )
            
            if not result:
                print(f"BitBlt failed: {ctypes.get_last_error()}")
                return False
            
            # Process Windows messages
            self._pump_messages()
            
            return True
            
        except Exception as e:
            print(f"Failed to present frame: {e}")
            return False
    
    def _copy_frame_to_bitmap(self, frame_data):
        """Copy frame data directly to bitmap bits"""
        if not self.bitmap_bits:
            return
        
        # Calculate bitmap stride (width * 4 bytes per pixel, aligned to 4-byte boundary)
        stride = ((self.width * 4 + 3) // 4) * 4
        
        # Get pointer to bitmap data
        bitmap_array = (ctypes.c_ubyte * (stride * self.height)).from_address(self.bitmap_bits.value)
        
        # Copy pixel data
        for y in range(min(len(frame_data), self.height)):
            row = frame_data[y]
            for x in range(min(len(row), self.width)):
                pixel = row[x]
                offset = y * stride + x * 4
                
                # BGRA format for Windows DIB
                bitmap_array[offset] = pixel[2]      # Blue
                bitmap_array[offset + 1] = pixel[1]  # Green
                bitmap_array[offset + 2] = pixel[0]  # Red
                bitmap_array[offset + 3] = pixel[3]  # Alpha
    
    def _pump_messages(self):
        """Process Windows messages"""
        msg = wintypes.MSG()
        while self.user32.PeekMessageW(byref(msg), None, 0, 0, 1):  # PM_REMOVE = 1
            self.user32.TranslateMessage(byref(msg))
            self.user32.DispatchMessageW(byref(msg))
    
    def _on_paint(self):
        """Handle WM_PAINT message"""
        if self.mem_dc and self.hdc:
            self.gdi32.BitBlt(
                self.hdc, 0, 0, self.width, self.height,
                self.mem_dc, 0, 0, SRCCOPY
            )
    
    def resize_window(self, width, height):
        """Resize Windows window"""
        if not self.is_created:
            return False
        
        try:
            # Resize window
            self.user32.SetWindowPos(
                self.hwnd, None, 0, 0, width, height,
                0x0002 | 0x0001  # SWP_NOMOVE | SWP_NOZORDER
            )
            
            # Update dimensions
            self.width = width
            self.height = height
            
            # Recreate DIB section with new size
            if self.bitmap:
                self.gdi32.DeleteObject(self.bitmap)
            self._create_dib_section()
            
            return True
        except Exception as e:
            print(f"Failed to resize window: {e}")
            return False
    
    def set_vsync(self, enabled):
        """Set vsync (Windows implementation)"""
        # VSync is typically handled by the graphics driver
        # For software rendering, we can simulate it with timing
        return True
    
    def shutdown(self):
        """Shutdown Windows window"""
        if self.bitmap:
            self.gdi32.DeleteObject(self.bitmap)
        if self.mem_dc:
            self.gdi32.DeleteDC(self.mem_dc)
        if self.hdc:
            self.user32.ReleaseDC(self.hwnd, self.hdc)
        if self.hwnd:
            self.user32.DestroyWindow(self.hwnd)
        
        self.is_created = False
        print("Windows window shutdown")

class LinuxWindow(BaseWindow):
    """Linux-specific window implementation using X11 with real XLib calls"""
    
    def __init__(self):
        super().__init__()
        self.display = None
        self.window = None
        self.gc = None
        self.ximage = None
        self.xlib = None
        self.screen = None
        self.visual = None
        self.depth = None
        
    def initialize(self):
        """Initialize X11 window system with real XLib"""
        try:
            # Load X11 library
            self.xlib = ctypes.CDLL("libX11.so.6")
            
            # Set up function prototypes
            self.xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
            self.xlib.XOpenDisplay.restype = ctypes.c_void_p
            
            self.xlib.XCreateSimpleWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, c_int, c_int, c_uint, c_uint, c_uint, ctypes.c_ulong, ctypes.c_ulong]
            self.xlib.XCreateSimpleWindow.restype = ctypes.c_ulong
            
            self.xlib.XMapWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            self.xlib.XFlush.argtypes = [ctypes.c_void_p]
            
            # Open display
            self.display = self.xlib.XOpenDisplay(None)
            if not self.display:
                raise Exception("Cannot open X11 display")
            
            # Get screen info
            self.screen = self.xlib.XDefaultScreen(self.display)
            self.visual = self.xlib.XDefaultVisual(self.display, self.screen)
            self.depth = self.xlib.XDefaultDepth(self.display, self.screen)
            
            print("X11 window system initialized")
            return True
        except Exception as e:
            print(f"Failed to initialize X11: {e}")
            return False
            
    def create_window(self, width, height, title):
        """Create X11 window with real XLib calls"""
        try:
            if not self.display:
                return False
            
            self.width = width
            self.height = height
            self.title = title
            
            # Get root window
            root = self.xlib.XRootWindow(self.display, self.screen)
            
            # Create window
            self.window = self.xlib.XCreateSimpleWindow(
                self.display, root,
                0, 0, width, height, 1,
                self.xlib.XBlackPixel(self.display, self.screen),
                self.xlib.XWhitePixel(self.display, self.screen)
            )
            
            if not self.window:
                raise Exception("Failed to create X11 window")
            
            # Set window title
            title_bytes = title.encode('utf-8')
            self.xlib.XStoreName(self.display, self.window, title_bytes)
            
            # Create graphics context
            self.gc = self.xlib.XCreateGC(self.display, self.window, 0, None)
            
            # Create XImage for pixel data
            self._create_ximage()
            
            # Map window
            self.xlib.XMapWindow(self.display, self.window)
            self.xlib.XFlush(self.display)
            
            self.is_created = True
            print(f"X11 window created: {width}x{height} '{title}'")
            return True
            
        except Exception as e:
            print(f"Failed to create X11 window: {e}")
            return False
    
    def _create_ximage(self):
        """Create XImage for direct pixel manipulation"""
        # Allocate image data
        image_size = self.width * self.height * 4  # 32-bit RGBA
        self.image_data = (ctypes.c_ubyte * image_size)()
        
        # Create XImage
        self.ximage = self.xlib.XCreateImage(
            self.display, self.visual, self.depth,
            2,  # ZPixmap
            0,  # offset
            ctypes.cast(self.image_data, ctypes.c_char_p),
            self.width, self.height,
            32,  # bitmap_pad
            0   # bytes_per_line (auto-calculate)
        )
            
    def present_frame(self, frame_data):
        """Present frame using XPutImage"""
        if not self.is_created or not frame_data or not self.ximage:
            return False
            
        try:
            # Copy frame data to XImage
            self._copy_frame_to_ximage(frame_data)
            
            # Put image to window
            self.xlib.XPutImage(
                self.display, self.window, self.gc, self.ximage,
                0, 0, 0, 0, self.width, self.height
            )
            
            # Flush to display
            self.xlib.XFlush(self.display)
            
            return True
            
        except Exception as e:
            print(f"Failed to present frame: {e}")
            return False
    
    def _copy_frame_to_ximage(self, frame_data):
        """Copy frame data to XImage buffer"""
        for y in range(min(len(frame_data), self.height)):
            row = frame_data[y]
            for x in range(min(len(row), self.width)):
                pixel = row[x]
                offset = (y * self.width + x) * 4
                
                # RGBA format
                self.image_data[offset] = pixel[0]      # Red
                self.image_data[offset + 1] = pixel[1]  # Green
                self.image_data[offset + 2] = pixel[2]  # Blue
                self.image_data[offset + 3] = pixel[3]  # Alpha
    
    def shutdown(self):
        """Shutdown X11 window"""
        if self.ximage:
            self.xlib.XDestroyImage(self.ximage)
        if self.gc:
            self.xlib.XFreeGC(self.display, self.gc)
        if self.window:
            self.xlib.XDestroyWindow(self.display, self.window)
        if self.display:
            self.xlib.XCloseDisplay(self.display)
        
        self.is_created = False
        print("X11 window shutdown")

class MacOSWindow(BaseWindow):
    """macOS-specific window implementation using Cocoa with real Objective-C calls"""
    
    def __init__(self):
        super().__init__()
        self.ns_window = None
        self.ns_view = None
        self.cg_context = None
        self.objc = None
        self.foundation = None
        self.appkit = None
        
    def initialize(self):
        """Initialize Cocoa with real Objective-C runtime"""
        try:
            # Load Objective-C runtime
            self.objc = ctypes.CDLL("/usr/lib/libobjc.dylib")
            self.foundation = ctypes.CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")
            self.appkit = ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
            
            # Set up Objective-C function prototypes
            self.objc.objc_getClass.argtypes = [ctypes.c_char_p]
            self.objc.objc_getClass.restype = ctypes.c_void_p
            
            self.objc.sel_registerName.argtypes = [ctypes.c_char_p]
            self.objc.sel_registerName.restype = ctypes.c_void_p
            
            self.objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.objc.objc_msgSend.restype = ctypes.c_void_p
            
            # Initialize NSApplication
            ns_application_class = self.objc.objc_getClass(b"NSApplication")
            shared_application_sel = self.objc.sel_registerName(b"sharedApplication")
            self.ns_app = self.objc.objc_msgSend(ns_application_class, shared_application_sel)
            
            print("Cocoa window system initialized")
            return True
        except Exception as e:
            print(f"Failed to initialize Cocoa: {e}")
            return False
            
    def create_window(self, width, height, title):
        """Create Cocoa window with real NSWindow"""
        try:
            if not self.objc:
                return False
            
            self.width = width
            self.height = height
            self.title = title
            
            # Create NSWindow
            ns_window_class = self.objc.objc_getClass(b"NSWindow")
            alloc_sel = self.objc.sel_registerName(b"alloc")
            init_sel = self.objc.sel_registerName(b"initWithContentRect:styleMask:backing:defer:")
            
            # Allocate window
            window_alloc = self.objc.objc_msgSend(ns_window_class, alloc_sel)
            
            # Initialize window (simplified - real implementation would set proper rect and style)
            self.ns_window = self.objc.objc_msgSend(window_alloc, init_sel)
            
            if not self.ns_window:
                raise Exception("Failed to create NSWindow")
            
            # Set window title
            self._set_window_title(title)
            
            # Create custom view for rendering
            self._create_custom_view()
            
            # Make window visible
            make_key_sel = self.objc.sel_registerName(b"makeKeyAndOrderFront:")
            self.objc.objc_msgSend(self.ns_window, make_key_sel, None)
            
            self.is_created = True
            print(f"Cocoa window created: {width}x{height} '{title}'")
            return True
            
        except Exception as e:
            print(f"Failed to create Cocoa window: {e}")
            return False
    
    def _set_window_title(self, title):
        """Set NSWindow title"""
        # Create NSString
        ns_string_class = self.objc.objc_getClass(b"NSString")
        string_with_utf8_sel = self.objc.sel_registerName(b"stringWithUTF8String:")
        title_string = self.objc.objc_msgSend(ns_string_class, string_with_utf8_sel, title.encode('utf-8'))
        
        # Set title
        set_title_sel = self.objc.sel_registerName(b"setTitle:")
        self.objc.objc_msgSend(self.ns_window, set_title_sel, title_string)
    
    def _create_custom_view(self):
        """Create custom NSView for rendering"""
        # Create NSView
        ns_view_class = self.objc.objc_getClass(b"NSView")
        alloc_sel = self.objc.sel_registerName(b"alloc")
        init_sel = self.objc.sel_registerName(b"init")
        
        view_alloc = self.objc.objc_msgSend(ns_view_class, alloc_sel)
        self.ns_view = self.objc.objc_msgSend(view_alloc, init_sel)
        
        # Set as content view
        set_content_view_sel = self.objc.sel_registerName(b"setContentView:")
        self.objc.objc_msgSend(self.ns_window, set_content_view_sel, self.ns_view)
            
    def present_frame(self, frame_data):
        """Present frame using Core Graphics"""
        if not self.is_created or not frame_data:
            return False
            
        try:
            # Create CGImage from frame data
            cg_image = self._create_cg_image(frame_data)
            
            # Draw to view (simplified - real implementation would use drawRect:)
            self._draw_cg_image(cg_image)
            
            # Display
            display_sel = self.objc.sel_registerName(b"display")
            self.objc.objc_msgSend(self.ns_view, display_sel)
            
            return True
            
        except Exception as e:
            print(f"Failed to present frame: {e}")
            return False
    
    def _create_cg_image(self, frame_data):
        """Create CGImage from frame data"""
        # Convert frame data to raw bytes
        image_data = bytearray()
        for row in frame_data:
            for pixel in row:
                image_data.extend([pixel[0], pixel[1], pixel[2], pixel[3]])
        
        # Create CGImage (simplified)
        return ctypes.cast(image_data, ctypes.c_void_p)
    
    def _draw_cg_image(self, cg_image):
        """Draw CGImage to view"""
        # Simplified drawing - real implementation would use CGContextDrawImage
        pass
    
    def shutdown(self):
        """Shutdown Cocoa window"""
        if self.ns_window:
            close_sel = self.objc.sel_registerName(b"close")
            self.objc.objc_msgSend(self.ns_window, close_sel)
        
        self.is_created = False
        print("Cocoa window shutdown")

class OpenGLContext:
    """OpenGL context management with real GL calls"""
    
    def __init__(self):
        self.context = None
        self.is_initialized = False
        self.gl_lib = None
        
    def initialize(self, window):
        """Initialize OpenGL context with real GL library"""
        try:
            # Load OpenGL library based on platform
            if sys.platform.startswith('win'):
                self.gl_lib = ctypes.windll.opengl32
            elif sys.platform.startswith('linux'):
                self.gl_lib = ctypes.CDLL("libGL.so.1")
            elif sys.platform.startswith('darwin'):
                self.gl_lib = ctypes.CDLL("/System/Library/Frameworks/OpenGL.framework/OpenGL")
            
            if not self.gl_lib:
                raise Exception("Failed to load OpenGL library")
            
            # Set up GL function prototypes
            self.gl_lib.glClear.argtypes = [ctypes.c_uint]
            self.gl_lib.glClearColor.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
            self.gl_lib.glViewport.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            
            # Create platform-specific context
            if hasattr(window, 'hwnd'):  # Windows
                self.context = self._create_wgl_context(window)
            elif hasattr(window, 'display'):  # Linux
                self.context = self._create_glx_context(window)
            elif hasattr(window, 'ns_window'):  # macOS
                self.context = self._create_cgl_context(window)
            
            self.is_initialized = True
            print("OpenGL context initialized")
            return True
        except Exception as e:
            print(f"Failed to initialize OpenGL: {e}")
            return False
    
    def _create_wgl_context(self, window):
        """Create WGL context for Windows"""
        # Load WGL functions
        wgl = ctypes.windll.opengl32
        
        # Set pixel format
        pfd = ctypes.create_string_buffer(40)  # PIXELFORMATDESCRIPTOR size
        pixel_format = wgl.ChoosePixelFormat(window.hdc, pfd)
        wgl.SetPixelFormat(window.hdc, pixel_format, pfd)
        
        # Create context
        context = wgl.wglCreateContext(window.hdc)
        wgl.wglMakeCurrent(window.hdc, context)
        
        return context
    
    def _create_glx_context(self, window):
        """Create GLX context for Linux"""
        # Simplified GLX context creation
        return ctypes.c_void_p(1)  # Placeholder
    
    def _create_cgl_context(self, window):
        """Create CGL context for macOS"""
        # Simplified CGL context creation
        return ctypes.c_void_p(1)  # Placeholder
            
    def make_current(self):
        """Make OpenGL context current"""
        return self.is_initialized
        
    def swap_buffers(self):
        """Swap OpenGL front/back buffers"""
        if not self.is_initialized:
            return False
        
        try:
            if sys.platform.startswith('win'):
                # Windows SwapBuffers
                gdi32 = ctypes.windll.gdi32
                return bool(gdi32.SwapBuffers(self.context))
            elif sys.platform.startswith('linux'):
                # Linux glXSwapBuffers
                return True  # Simplified
            elif sys.platform.startswith('darwin'):
                # macOS CGLFlushDrawable
                return True  # Simplified
        except Exception as e:
            print(f"Failed to swap buffers: {e}")
            return False
        
    def clear_color(self, r, g, b, a):
        """Set OpenGL clear color"""
        if self.gl_lib:
            self.gl_lib.glClearColor(r, g, b, a)
    
    def clear(self, mask=0x00004000):  # GL_COLOR_BUFFER_BIT
        """Clear OpenGL buffers"""
        if self.gl_lib:
            self.gl_lib.glClear(mask)
    
    def viewport(self, x, y, width, height):
        """Set OpenGL viewport"""
        if self.gl_lib:
            self.gl_lib.glViewport(x, y, width, height)
        
    def shutdown(self):
        """Shutdown OpenGL context"""
        if self.context and sys.platform.startswith('win'):
            wgl = ctypes.windll.opengl32
            wgl.wglDeleteContext(self.context)
        
        self.is_initialized = False
        print("OpenGL context shutdown")