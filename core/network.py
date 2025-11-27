"""
Network management for VR/AR data streaming
Handles USB and network connections for VR device communication
"""

import socket
import threading
import time
import struct
import ctypes
from ctypes import wintypes
import sys

class NetworkManager:
    """Main network management system"""
    
    def __init__(self):
        self.usb_manager = USBManager()
        self.tcp_server = TCPServer()
        self.udp_server = UDPServer()
        self.is_initialized = False
        self.running = False
        
    def initialize(self):
        """Initialize network systems"""
        print("Initializing network systems...")
        
        # Initialize USB communication
        if not self.usb_manager.initialize():
            print("Warning: USB manager failed to initialize")
        
        # Start TCP server for control commands
        if not self.tcp_server.start(port=8080):
            print("Warning: TCP server failed to start")
        
        # Start UDP server for real-time data
        if not self.udp_server.start(port=8081):
            print("Warning: UDP server failed to start")
        
        self.is_initialized = True
        self.running = True
        print("Network systems initialized")
        return True
        
    def update(self):
        """Update network communications"""
        if not self.running:
            return
        
        # Process USB data
        self.usb_manager.process_data()
        
        # Process network data
        self.tcp_server.process_connections()
        self.udp_server.process_packets()
        
    def send_frame_data(self, frame_data):
        """Send frame data over network"""
        if not self.running:
            return False
        
        # Send via UDP for low latency
        return self.udp_server.broadcast_frame(frame_data)
        
    def get_tracking_data(self):
        """Get tracking data from network sources"""
        # Combine data from USB and network sources
        usb_data = self.usb_manager.get_latest_data()
        network_data = self.tcp_server.get_latest_tracking()
        
        return self._merge_tracking_data(usb_data, network_data)
        
    def _merge_tracking_data(self, usb_data, network_data):
        """Merge tracking data from multiple sources"""
        # Priority: USB > Network
        if usb_data:
            return usb_data
        return network_data
        
    def shutdown(self):
        """Shutdown network systems"""
        self.running = False
        
        self.udp_server.stop()
        self.tcp_server.stop()
        self.usb_manager.shutdown()
        
        self.is_initialized = False
        print("Network systems shutdown")

class USBManager:
    """USB device communication manager"""
    
    def __init__(self):
        self.devices = []
        self.is_initialized = False
        self.data_buffer = []
        
        # Platform-specific USB libraries
        if sys.platform.startswith('win'):
            self.usb_lib = self._load_windows_usb()
        else:
            self.usb_lib = self._load_libusb()
            
    def _load_windows_usb(self):
        """Load Windows USB APIs"""
        try:
            # Load SetupAPI and WinUSB
            setupapi = ctypes.windll.setupapi
            winusb = ctypes.windll.winusb
            
            # Set up function prototypes
            setupapi.SetupDiGetClassDevsW.argtypes = [
                ctypes.POINTER(wintypes.GUID), wintypes.LPCWSTR, 
                wintypes.HWND, wintypes.DWORD
            ]
            setupapi.SetupDiGetClassDevsW.restype = wintypes.HANDLE
            
            return {'setupapi': setupapi, 'winusb': winusb}
        except Exception as e:
            print(f"Failed to load Windows USB APIs: {e}")
            return None
            
    def _load_libusb(self):
        """Load libusb for Linux/macOS"""
        try:
            if sys.platform.startswith('linux'):
                libusb = ctypes.CDLL("libusb-1.0.so.0")
            elif sys.platform.startswith('darwin'):
                libusb = ctypes.CDLL("/usr/local/lib/libusb-1.0.dylib")
            else:
                return None
            
            # Set up function prototypes
            libusb.libusb_init.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
            libusb.libusb_init.restype = ctypes.c_int
            
            libusb.libusb_get_device_list.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))]
            libusb.libusb_get_device_list.restype = ctypes.c_int
            
            return libusb
        except Exception as e:
            print(f"Failed to load libusb: {e}")
            return None
            
    def initialize(self):
        """Initialize USB system"""
        if not self.usb_lib:
            return False
            
        try:
            if sys.platform.startswith('win'):
                return self._init_windows_usb()
            else:
                return self._init_libusb()
        except Exception as e:
            print(f"Failed to initialize USB: {e}")
            return False
            
    def _init_windows_usb(self):
        """Initialize Windows USB"""
        # Enumerate USB devices
        setupapi = self.usb_lib['setupapi']
        
        # Get device information set
        device_info_set = setupapi.SetupDiGetClassDevsW(
            None, None, None, 0x00000012  # DIGCF_ALLCLASSES | DIGCF_PRESENT
        )
        
        if device_info_set == wintypes.HANDLE(-1).value:
            return False
        
        # Enumerate devices (simplified)
        self.device_info_set = device_info_set
        self.is_initialized = True
        print("Windows USB initialized")
        return True
        
    def _init_libusb(self):
        """Initialize libusb"""
        # Initialize libusb context
        context = ctypes.c_void_p()
        result = self.usb_lib.libusb_init(ctypes.byref(context))
        
        if result != 0:
            return False
        
        self.context = context
        self.is_initialized = True
        print("libusb initialized")
        return True
        
    def scan_devices(self):
        """Scan for VR devices"""
        if not self.is_initialized:
            return []
        
        devices = []
        
        try:
            if sys.platform.startswith('win'):
                devices = self._scan_windows_devices()
            else:
                devices = self._scan_libusb_devices()
        except Exception as e:
            print(f"Failed to scan USB devices: {e}")
        
        self.devices = devices
        return devices
        
    def _scan_windows_devices(self):
        """Scan Windows USB devices"""
        # Simplified device scanning
        # Real implementation would enumerate through device info set
        return [{'vid': 0x1234, 'pid': 0x5678, 'name': 'VR Headset'}]
        
    def _scan_libusb_devices(self):
        """Scan libusb devices"""
        device_list = ctypes.POINTER(ctypes.c_void_p)()
        count = self.usb_lib.libusb_get_device_list(self.context, ctypes.byref(device_list))
        
        devices = []
        for i in range(count):
            # Get device descriptor and check for VR devices
            # Simplified - real implementation would check VID/PID
            devices.append({'vid': 0x1234, 'pid': 0x5678, 'name': 'VR Headset'})
        
        return devices
        
    def connect_device(self, device_info):
        """Connect to a specific VR device"""
        try:
            if sys.platform.startswith('win'):
                return self._connect_windows_device(device_info)
            else:
                return self._connect_libusb_device(device_info)
        except Exception as e:
            print(f"Failed to connect to device: {e}")
            return False
            
    def _connect_windows_device(self, device_info):
        """Connect to Windows USB device"""
        # Open device handle using WinUSB
        # Simplified implementation
        print(f"Connected to Windows USB device: {device_info['name']}")
        return True
        
    def _connect_libusb_device(self, device_info):
        """Connect to libusb device"""
        # Open device handle
        # Simplified implementation
        print(f"Connected to libusb device: {device_info['name']}")
        return True
        
    def process_data(self):
        """Process incoming USB data"""
        if not self.is_initialized:
            return
        
        # Read data from connected devices
        for device in self.devices:
            data = self._read_device_data(device)
            if data:
                self.data_buffer.append({
                    'device': device,
                    'data': data,
                    'timestamp': time.time()
                })
                
    def _read_device_data(self, device):
        """Read data from USB device"""
        # Simulate reading IMU data
        return {
            'type': 'imu',
            'accel': [0.1, -9.8, 0.2],
            'gyro': [0.01, 0.02, -0.01],
            'mag': [25.0, 0.0, 45.0]
        }
        
    def get_latest_data(self):
        """Get latest data from buffer"""
        if self.data_buffer:
            return self.data_buffer.pop(0)
        return None
        
    def shutdown(self):
        """Shutdown USB system"""
        if sys.platform.startswith('win') and hasattr(self, 'device_info_set'):
            setupapi = self.usb_lib['setupapi']
            setupapi.SetupDiDestroyDeviceInfoList(self.device_info_set)
        elif hasattr(self, 'context'):
            self.usb_lib.libusb_exit(self.context)
        
        self.is_initialized = False
        print("USB system shutdown")

class TCPServer:
    """TCP server for control commands"""
    
    def __init__(self):
        self.socket = None
        self.clients = []
        self.running = False
        self.thread = None
        self.tracking_data = None
        
    def start(self, port=8080):
        """Start TCP server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', port))
            self.socket.listen(5)
            
            self.running = True
            self.thread = threading.Thread(target=self._server_loop)
            self.thread.daemon = True
            self.thread.start()
            
            print(f"TCP server started on port {port}")
            return True
        except Exception as e:
            print(f"Failed to start TCP server: {e}")
            return False
            
    def _server_loop(self):
        """Main server loop"""
        while self.running:
            try:
                self.socket.settimeout(1.0)
                client_socket, address = self.socket.accept()
                
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
                self.clients.append({
                    'socket': client_socket,
                    'address': address,
                    'thread': client_thread
                })
                
                print(f"Client connected: {address}")
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"TCP server error: {e}")
                break
                
    def _handle_client(self, client_socket, address):
        """Handle individual client connection"""
        try:
            while self.running:
                data = client_socket.recv(1024)
                if not data:
                    break
                
                # Process command
                response = self._process_command(data)
                if response:
                    client_socket.send(response)
                    
        except Exception as e:
            print(f"Client {address} error: {e}")
        finally:
            client_socket.close()
            self._remove_client(client_socket)
            
    def _process_command(self, data):
        """Process incoming command"""
        try:
            command = data.decode('utf-8').strip()
            
            if command == "GET_STATUS":
                return b"OK\n"
            elif command == "GET_TRACKING":
                if self.tracking_data:
                    return struct.pack('fff', *self.tracking_data) + b"\n"
                return b"NO_DATA\n"
            elif command.startswith("SET_TRACKING"):
                # Parse tracking data
                parts = command.split()
                if len(parts) == 4:
                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                    self.tracking_data = (x, y, z)
                    return b"OK\n"
                    
        except Exception as e:
            print(f"Command processing error: {e}")
        
        return b"ERROR\n"
        
    def _remove_client(self, client_socket):
        """Remove client from list"""
        self.clients = [c for c in self.clients if c['socket'] != client_socket]
        
    def process_connections(self):
        """Process active connections"""
        # Clean up dead connections
        active_clients = []
        for client in self.clients:
            if client['thread'].is_alive():
                active_clients.append(client)
            else:
                try:
                    client['socket'].close()
                except:
                    pass
        self.clients = active_clients
        
    def get_latest_tracking(self):
        """Get latest tracking data"""
        return self.tracking_data
        
    def stop(self):
        """Stop TCP server"""
        self.running = False
        
        # Close all client connections
        for client in self.clients:
            try:
                client['socket'].close()
            except:
                pass
        
        if self.socket:
            self.socket.close()
        
        if self.thread:
            self.thread.join(timeout=2.0)
        
        print("TCP server stopped")

class UDPServer:
    """UDP server for real-time data streaming"""
    
    def __init__(self):
        self.socket = None
        self.running = False
        self.thread = None
        self.clients = set()
        
    def start(self, port=8081):
        """Start UDP server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.bind(('0.0.0.0', port))
            
            self.running = True
            self.thread = threading.Thread(target=self._server_loop)
            self.thread.daemon = True
            self.thread.start()
            
            print(f"UDP server started on port {port}")
            return True
        except Exception as e:
            print(f"Failed to start UDP server: {e}")
            return False
            
    def _server_loop(self):
        """Main UDP server loop"""
        while self.running:
            try:
                self.socket.settimeout(1.0)
                data, address = self.socket.recvfrom(1024)
                
                # Register client
                self.clients.add(address)
                
                # Process packet
                self._process_packet(data, address)
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"UDP server error: {e}")
                break
                
    def _process_packet(self, data, address):
        """Process incoming UDP packet"""
        try:
            if data == b"PING":
                self.socket.sendto(b"PONG", address)
            elif data == b"REGISTER":
                # Client registration
                self.socket.sendto(b"REGISTERED", address)
                
        except Exception as e:
            print(f"UDP packet processing error: {e}")
            
    def broadcast_frame(self, frame_data):
        """Broadcast frame data to all clients"""
        if not self.running or not self.clients:
            return False
        
        try:
            # Serialize frame data (simplified)
            packet = struct.pack('I', len(frame_data)) + b"FRAME_DATA"
            
            # Send to all registered clients
            for client in list(self.clients):
                try:
                    self.socket.sendto(packet, client)
                except Exception as e:
                    # Remove dead clients
                    self.clients.discard(client)
                    
            return True
        except Exception as e:
            print(f"Frame broadcast error: {e}")
            return False
            
    def process_packets(self):
        """Process pending packets"""
        # Packets are processed in the server loop
        pass
        
    def stop(self):
        """Stop UDP server"""
        self.running = False
        
        if self.socket:
            self.socket.close()
        
        if self.thread:
            self.thread.join(timeout=2.0)
        
        print("UDP server stopped")

class NetworkProtocol:
    """Custom network protocol for VR data"""
    
    PACKET_TYPES = {
        'FRAME_DATA': 0x01,
        'TRACKING_DATA': 0x02,
        'CONTROL_CMD': 0x03,
        'STATUS': 0x04
    }
    
    @staticmethod
    def create_packet(packet_type, data):
        """Create network packet"""
        header = struct.pack('BHI', 
                           NetworkProtocol.PACKET_TYPES[packet_type],
                           len(data),
                           int(time.time() * 1000000) & 0xFFFFFFFF)
        return header + data
        
    @staticmethod
    def parse_packet(packet):
        """Parse network packet"""
        if len(packet) < 7:  # Minimum header size
            return None
        
        packet_type, data_len, timestamp = struct.unpack('BHI', packet[:7])
        
        if len(packet) < 7 + data_len:
            return None
        
        data = packet[7:7+data_len]
        
        return {
            'type': packet_type,
            'data': data,
            'timestamp': timestamp
        }