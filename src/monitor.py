# # src\monitor.py - UPDATED WITH CHANGE DETECTION
# import os
# import sys
# import time
# import json
# import requests
# from pathlib import Path
# from watchdog.observers import Observer
# from watchdog.events import FileSystemEventHandler
# import hashlib
# import uuid
# import socket
# import platform
# import subprocess

# class FileMonitor:
#     def __init__(self, config_path=None):
#         # If no config path provided, search for it
#         self.config_path = config_path if config_path else self.find_config_file()
#         self.config = self.load_config()
#         self.observer = None
#         self.sent_files = self.load_sent_files()
#         self.file_hashes = {}  # NEW: Store file hashes to detect changes
    
#     def get_system_machine_id(self):
#         """Get the actual system machine ID from hardware"""
#         try:
#             # Primary: Use MAC address (most reliable)
#             mac_address = uuid.getnode()
#             if mac_address != uuid.getnode.__doc__:  # Ensure it's not a fake UUID
#                 return f"{mac_address:012x}"
#         except Exception as e:
#             print(f"⚠️ Could not get MAC address: {e}")
        
#         try:
#             # Fallback: Use system UUID (Windows)
#             if platform.system() == "Windows":
#                 import subprocess
#                 result = subprocess.run(
#                     ["wmic", "csproduct", "get", "uuid"],
#                     capture_output=True,
#                     text=True,
#                     timeout=5
#                 )
#                 if result.returncode == 0:
#                     uuid_value = result.stdout.split("\n")[1].strip()
#                     if uuid_value:
#                         return uuid_value
#         except Exception as e:
#             print(f"⚠️ Could not get Windows UUID: {e}")
        
#         try:
#             # Fallback: Use machine's serial number
#             import subprocess
#             result = subprocess.run(
#                 ["wmic", "bios", "get", "serialnumber"],
#                 capture_output=True,
#                 text=True,
#                 timeout=5
#             )
#             if result.returncode == 0:
#                 serial = result.stdout.split("\n")[1].strip()
#                 if serial:
#                     return serial
#         except Exception as e:
#             print(f"⚠️ Could not get serial number: {e}")
        
#         # Last fallback: hostname
#         try:
#             return socket.gethostname()
#         except Exception as e:
#             print(f"⚠️ Could not get hostname: {e}")
#             return "unknown_machine"
    
#     def find_config_file(self):
#         """Search for config file in multiple locations"""
#         possible_paths = []
        
#         # 1. Check if running as EXE or script
#         if getattr(sys, 'frozen', False):
#             # Running as EXE - check EXE directory
#             exe_dir = Path(sys.executable).parent
#             possible_paths.append(exe_dir / "config.json")
#         else:
#             # Running as script - check script directory
#             script_dir = Path(os.path.dirname(os.path.abspath(__file__)))
#             possible_paths.append(script_dir / "config.json")
        
#         # 2. Current working directory
#         possible_paths.append(Path.cwd() / "config.json")
        
#         # 3. AppData directory - CORRECTED TO MATCH INSTALLER
#         appdata = os.environ.get('APPDATA', '')
#         if appdata:
#             # CORRECTION: This MUST match installer.py's config_dir
#             # Installer uses: Path(appdata) / "LogMonitor" / "LogMonitorAgent"
#             possible_paths.append(Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "config.json")
            
#             # Also check old location for backward compatibility
#             possible_paths.append(Path(appdata) / "LogMonitorAgent" / "config.json")
        
#         # 4. User's home directory
#         home_dir = Path.home()
#         possible_paths.append(home_dir / ".logmonitor" / "config.json")
        
#         # Debug: print search locations
#         print("🔍 Searching for config file in:")
#         for path in possible_paths:
#             if path:
#                 exists = "✅" if path.exists() else "❌"
#                 print(f"  {exists} {path}")
#             else:
#                 print(f"  ❌ None (invalid path)")
        
#         # Find first existing config
#         for config_path in possible_paths:
#             if config_path and config_path.exists():
#                 print(f"📁 Found config at: {config_path}")
#                 return str(config_path)
        
#         print("⚠️ No config file found in any location")
#         return "config.json"  # Default fallback
    
#     def load_config(self):
#         """Load configuration from JSON file"""
#         try:
#             config_path = Path(self.config_path)
#             if config_path.exists():
#                 with open(config_path, 'r') as f:
#                     config = json.load(f)
#                     print(f"✅ Loaded config from: {config_path}")
                    
#                     # Remove the machine_id saving logic - fetch at runtime only
#                     if config.get('machine_id'):
#                         print(f"🆔 Machine ID from config: {config['machine_id']}")
                    
#                     # Debug: show important config values
#                     if config:
#                         # Handle both old format (monitor_path) and new format (monitor_paths)
#                         monitor_paths = config.get('monitor_paths', [])
#                         if not monitor_paths and 'monitor_path' in config:
#                             # Backward compatibility: convert old format to new
#                             monitor_paths = [config.get('monitor_path', '')]
#                             config['monitor_paths'] = monitor_paths
                        
#                         print(f"   → Monitor Paths: {monitor_paths}")
#                         print(f"   → Backend URL: {config.get('backend_url', 'Not set')}")
#                         print(f"   → Config Location: {config_path}")
                    
#                     return config
#             else:
#                 print(f"❌ Config file not found: {config_path}")
#                 # Try to find where config might be
#                 appdata = os.environ.get('APPDATA', '')
#                 if appdata:
#                     expected_path = Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "config.json"
#                     print(f"💡 Expected path: {expected_path}")
#                     print(f"   Does it exist? {'Yes' if expected_path.exists() else 'No'}")
#         except json.JSONDecodeError as e:
#             print(f"❌ Error parsing config file: {e}")
#             print(f"   File might be corrupted: {self.config_path}")
#         except Exception as e:
#             print(f"❌ Error loading config: {e}")
        
#         return None
    
#     def find_sent_files_path(self):
#         """Find where sent_files.json should be located"""
#         # Try same directory as config
#         if hasattr(self, 'config_path') and self.config_path:
#             config_dir = Path(self.config_path).parent
#             sent_path = config_dir / "sent_files.json"
#             if config_dir.exists():
#                 return sent_path
        
#         # Try AppData directory
#         appdata = os.environ.get('APPDATA', '')
#         if appdata:
#             appdata_path = Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "sent_files.json"
#             return appdata_path
        
#         # Fallback to current directory
#         return Path("sent_files.json")
    
#     def load_sent_files(self):
#         """Load list of already processed files"""
#         sent_file = self.find_sent_files_path()
#         try:
#             if sent_file.exists():
#                 with open(sent_file, 'r') as f:
#                     files = json.load(f)
#                     print(f"📋 Loaded {len(files)} previously sent files from: {sent_file}")
#                     return files
#         except (json.JSONDecodeError, Exception) as e:
#             print(f"⚠️ Could not load sent files: {e}")
#             # Return empty list and recreate file
#             with open(sent_file, 'w') as f:
#                 json.dump([], f)
        
#         return []
    
#     def save_sent_file(self, file_path, file_hash=None):
#         """Save processed file to avoid duplicates"""
#         try:
#             # Store file path and its hash
#             file_info = {
#                 "path": file_path,
#                 "last_hash": file_hash,
#                 "last_modified": time.time()
#             }
            
#             # Check if file already in list
#             file_exists = False
#             for i, info in enumerate(self.sent_files):
#                 if isinstance(info, dict) and info.get("path") == file_path:
#                     self.sent_files[i] = file_info
#                     file_exists = True
#                     break
            
#             if not file_exists:
#                 self.sent_files.append(file_info)
            
#             sent_file = self.find_sent_files_path()
            
#             # Only create directory if it already exists (don't create AppData after uninstall)
#             if sent_file.parent.exists():
#                 with open(sent_file, 'w') as f:
#                     json.dump(self.sent_files, f, indent=2)
#                 print(f"💾 Updated sent files list: {len(self.sent_files)} files")
#             else:
#                 print(f"⚠️ Sent files directory doesn't exist, skipping save: {sent_file.parent}")
#         except Exception as e:
#             print(f"⚠️ Could not save sent files: {e}")
    
#     def calculate_file_hash(self, file_path):
#         """Calculate file hash to detect changes"""
#         try:
#             if not os.path.exists(file_path):
#                 return None
                
#             hasher = hashlib.md5()
#             with open(file_path, 'rb') as f:
#                 # Read in chunks for large files
#                 for chunk in iter(lambda: f.read(4096), b""):
#                     hasher.update(chunk)
#             return hasher.hexdigest()
#         except Exception as e:
#             print(f"⚠️ Could not calculate hash for {file_path}: {e}")
#             return None
    
#     def is_file_changed(self, file_path):
#         """Check if file has changed since last send"""
#         current_hash = self.calculate_file_hash(file_path)
#         if not current_hash:
#             return True  # If can't calculate hash, assume changed
        
#         # Check if we have previous hash for this file
#         for file_info in self.sent_files:
#             if isinstance(file_info, dict) and file_info.get("path") == file_path:
#                 previous_hash = file_info.get("last_hash")
#                 if previous_hash and previous_hash == current_hash:
#                     return False  # File hasn't changed
#                 else:
#                     return True  # File has changed or no previous hash
        
#         return True  # File not in sent_files list yet
    
#     def get_real_machine_id(self):
#         """Get real machine ID from Windows registry at runtime"""
#         try:
#             if platform.system() == "Windows":
#                 # Get Computer Name and Machine GUID
#                 powershell_cmd = (
#                     "$computerName = $env:COMPUTERNAME; "
#                     "$machineGuid = (Get-ItemProperty -Path "
#                     "'HKLM:\\SOFTWARE\\Microsoft\\Cryptography' -Name MachineGuid).MachineGuid; "
#                     "Write-Host \"${computerName}_${machineGuid}\""
#                 )
                
#                 result = subprocess.run(
#                     ["powershell", "-Command", powershell_cmd],
#                     capture_output=True,
#                     text=True,
#                     timeout=10
#                 )
                
#                 if result.returncode == 0:
#                     machine_id = result.stdout.strip()
#                     if machine_id:
#                         return machine_id
#         except Exception as e:
#             print(f"⚠️ Could not get machine ID: {e}")
        
#         # Fallback: use hostname
#         try:
#             return socket.gethostname()
#         except Exception as e:
#             return "unknown_machine"
    
#     def send_to_backend(self, file_path):
#         """Send file content to backend"""
#         try:
#             file_path_obj = Path(file_path)
            
#             if not file_path_obj.exists():
#                 print(f"⚠️ File no longer exists: {file_path}")
#                 return False
            
#             # Calculate current hash
#             current_hash = self.calculate_file_hash(file_path)
            
#             # Read file content
#             with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
#                 content = f.read()
            
#             # Get real machine ID at runtime (not from config)
#             real_machine_id = self.get_real_machine_id()
            
#             # Prepare data
#             data = {
#                 "machine_id": real_machine_id,
#                 "file_path": str(file_path),
#                 "file_name": file_path_obj.name,
#                 "file_size": os.path.getsize(file_path),
#                 "content": content,
#                 "timestamp": time.time()
#             }
            
#             # Send to backend
#             headers = {"Content-Type": "application/json"}
            
#             # if self.config.get("auth_token"):
#             #     headers["Authorization"] = f"Bearer {self.config['auth_token']}"
            
#             backend_url = self.config.get("backend_url")
#             if not backend_url:
#                 print("❌ Backend URL not configured")
#                 return False
            
#             print(f"📤 Sending {file_path_obj.name} to {backend_url}...")
#             response = requests.post(
#                 backend_url,
#                 json=data,
#                 headers=headers,
#                 timeout=30
#             )
            
#             if response.status_code in [200, 201]:
#                 print(f"✅ Successfully sent: {file_path_obj.name}")
#                 # Save with current hash
#                 self.save_sent_file(file_path, current_hash)
#                 return True
#             else:
#                 print(f"❌ Failed to send {file_path_obj.name}: HTTP {response.status_code}")
#                 print(f"   Response: {response.text[:200]}...")
#                 return False
                
#         except requests.exceptions.ConnectionError:
#             print(f"❌ Could not connect to backend: {self.config.get('backend_url')}")
#             return False
#         except requests.exceptions.Timeout:
#             print(f"❌ Request timeout for {file_path}")
#             return False
#         except Exception as e:
#             print(f"❌ Error sending {file_path}: {str(e)}")
#             return False
    
#     def process_file(self, file_path, force_send=False):
#         """Process a single file - UPDATED TO DETECT CHANGES"""
#         if not self.config:
#             print("❌ No configuration available")
#             return
        
#         # Check if file should be monitored
#         file_ext = Path(file_path).suffix.lower()
#         monitored_exts = self.config.get("file_extensions", [".log", ".txt", ".json", ".xml", ".csv"])
        
#         if file_ext not in monitored_exts:
#             return
        
#         # Check if file has changed since last send
#         has_changed = self.is_file_changed(file_path)
        
#         if not has_changed and not force_send:
#             print(f"⏭️ No changes detected: {Path(file_path).name}")
#             return
        
#         # Send to backend (with changes or forced)
#         if self.send_to_backend(file_path):
#             reason = "changes detected" if has_changed else "forced send"
#             print(f"📝 Processed ({reason}): {Path(file_path).name}")
    
#     def start(self):
#         """Start monitoring the directories"""
#         if not self.config:
#             print("❌ No configuration found. Please run installer first.")
#             return False
        
#         # Get monitor paths (handle both old and new format)
#         monitor_paths = self.config.get("monitor_paths", [])
#         if not monitor_paths and 'monitor_path' in self.config:
#             # Backward compatibility: convert old format to new
#             monitor_paths = [self.config.get("monitor_path")]
        
#         if not monitor_paths:
#             print("❌ No monitor paths configured")
#             return False
        
#         # Validate all paths exist
#         for path in monitor_paths:
#             monitor_path_obj = Path(path)
#             if not monitor_path_obj.exists():
#                 print(f"❌ Monitor path does not exist: {path}")
#                 print(f"   Please create the directory or update the configuration")
#                 return False
        
#         print(f"🚀 Starting monitor...")
#         print(f"📁 Paths: {', '.join(monitor_paths)}")
#         print(f"🌐 Backend: {self.config.get('backend_url')}")
#         print(f"🆔 Machine ID: {self.config.get('machine_id')}")
#         print(f"📄 Extensions: {', '.join(self.config.get('file_extensions', []))}")
        
#         # Create event handler
#         class LogHandler(FileSystemEventHandler):
#             def __init__(self, callback):
#                 self.callback = callback
#                 self.last_processed = {}  # Track last modification times
            
#             def on_created(self, event):
#                 if not event.is_directory:
#                     print(f"➕ New file detected: {Path(event.src_path).name}")
#                     self.callback(event.src_path, force_send=True)
            
#             def on_modified(self, event):
#                 if not event.is_directory:
#                     # Avoid rapid-fire modifications
#                     file_path = event.src_path
#                     current_time = time.time()
#                     last_time = self.last_processed.get(file_path, 0)
                    
#                     # Only process if at least 1 second has passed since last modification
#                     if current_time - last_time > 1.0:
#                         print(f"✏️ File modified: {Path(event.src_path).name}")
#                         self.callback(event.src_path, force_send=False)
#                         self.last_processed[file_path] = current_time
#                     else:
#                         print(f"⏱️  Skipping rapid modification: {Path(event.src_path).name}")
        
#         # Set up observer
#         try:
#             self.observer = Observer()
#             event_handler = LogHandler(self.process_file)
            
#             # Schedule monitoring for all paths
#             for monitor_path in monitor_paths:
#                 self.observer.schedule(event_handler, monitor_path, recursive=True)
#                 print(f"✅ Watching directory: {monitor_path}")
            
#             self.observer.start()
#             print("ℹ️  Will send file updates when content changes")
#             print("=" * 50)
            
#             # Process existing files (force send for initial processing)
#             self.process_existing_files(monitor_paths)
            
#             return True
            
#         except Exception as e:
#             print(f"❌ Failed to start observer: {e}")
#             return False
    
#     def process_existing_files(self, monitor_paths=None):
#         """Process files that already exist in the directories"""
#         if not self.config:
#             return
        
#         # Use provided paths or get from config
#         if monitor_paths is None:
#             monitor_paths = self.config.get("monitor_paths", [])
#             if not monitor_paths and 'monitor_path' in self.config:
#                 monitor_paths = [self.config.get("monitor_path")]
        
#         if not monitor_paths:
#             return
        
#         monitored_exts = self.config.get("file_extensions", [".log", ".txt", ".json", ".xml", ".csv"])
        
#         print(f"🔍 Scanning existing files...")
#         file_count = 0
        
#         for monitor_path in monitor_paths:
#             print(f"   Scanning: {monitor_path}")
#             for ext in monitored_exts:
#                 try:
#                     for file in Path(monitor_path).rglob(f"*{ext}"):
#                         if file.is_file():
#                             # Force send existing files on startup
#                             self.process_file(str(file), force_send=True)
#                             file_count += 1
#                 except Exception as e:
#                     print(f"⚠️ Error scanning for {ext} files in {monitor_path}: {e}")
        
#         print(f"📊 Found {file_count} existing files to process")
    
#     def stop(self):
#         """Stop monitoring"""
#         if self.observer:
#             print("🛑 Stopping monitor...")
#             self.observer.stop()
#             self.observer.join()
#             print("✅ Monitoring stopped")



# src\monitor.py - UPDATED WITH INCREMENTAL SENDING
import os
import sys
import time
import json
import requests
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import hashlib
import uuid
import socket
import platform
import subprocess

class FileMonitor:
    def __init__(self, config_path=None):
        # If no config path provided, search for it
        self.config_path = config_path if config_path else self.find_config_file()
        self.config = self.load_config()
        self.observer = None
        self.sent_files = self.load_sent_files()
        self.file_hashes = {}  # NEW: Store file hashes to detect changes
    
    def get_system_machine_id(self):
        """Get the actual system machine ID from hardware"""
        try:
            # Primary: Use MAC address (most reliable)
            mac_address = uuid.getnode()
            if mac_address != uuid.getnode.__doc__:  # Ensure it's not a fake UUID
                return f"{mac_address:012x}"
        except Exception as e:
            print(f"⚠️ Could not get MAC address: {e}")
        
        try:
            # Fallback: Use system UUID (Windows)
            if platform.system() == "Windows":
                import subprocess
                result = subprocess.run(
                    ["wmic", "csproduct", "get", "uuid"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    uuid_value = result.stdout.split("\n")[1].strip()
                    if uuid_value:
                        return uuid_value
        except Exception as e:
            print(f"⚠️ Could not get Windows UUID: {e}")
        
        try:
            # Fallback: Use machine's serial number
            import subprocess
            result = subprocess.run(
                ["wmic", "bios", "get", "serialnumber"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                serial = result.stdout.split("\n")[1].strip()
                if serial:
                    return serial
        except Exception as e:
            print(f"⚠️ Could not get serial number: {e}")
        
        # Last fallback: hostname
        try:
            return socket.gethostname()
        except Exception as e:
            print(f"⚠️ Could not get hostname: {e}")
            return "unknown_machine"
    
    def find_config_file(self):
        """Search for config file in multiple locations"""
        possible_paths = []
        
        # 1. Check if running as EXE or script
        if getattr(sys, 'frozen', False):
            # Running as EXE - check EXE directory
            exe_dir = Path(sys.executable).parent
            possible_paths.append(exe_dir / "config.json")
        else:
            # Running as script - check script directory
            script_dir = Path(os.path.dirname(os.path.abspath(__file__)))
            possible_paths.append(script_dir / "config.json")
        
        # 2. Current working directory
        possible_paths.append(Path.cwd() / "config.json")
        
        # 3. AppData directory - CORRECTED TO MATCH INSTALLER
        appdata = os.environ.get('APPDATA', '')
        if appdata:
            # CORRECTION: This MUST match installer.py's config_dir
            # Installer uses: Path(appdata) / "LogMonitor" / "LogMonitorAgent"
            possible_paths.append(Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "config.json")
            
            # Also check old location for backward compatibility
            possible_paths.append(Path(appdata) / "LogMonitorAgent" / "config.json")
        
        # 4. User's home directory
        home_dir = Path.home()
        possible_paths.append(home_dir / ".logmonitor" / "config.json")
        
        # Debug: print search locations
        print("🔍 Searching for config file in:")
        for path in possible_paths:
            if path:
                exists = "✅" if path.exists() else "❌"
                print(f"  {exists} {path}")
            else:
                print(f"  ❌ None (invalid path)")
        
        # Find first existing config
        for config_path in possible_paths:
            if config_path and config_path.exists():
                print(f"📁 Found config at: {config_path}")
                return str(config_path)
        
        print("⚠️ No config file found in any location")
        return "config.json"  # Default fallback
    
    def load_config(self):
        """Load configuration from JSON file"""
        try:
            config_path = Path(self.config_path)
            if config_path.exists():
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    print(f"✅ Loaded config from: {config_path}")
                    
                    # Remove the machine_id saving logic - fetch at runtime only
                    if config.get('machine_id'):
                        print(f"🆔 Machine ID from config: {config['machine_id']}")
                    
                    # Debug: show important config values
                    if config:
                        # Handle both old format (monitor_path) and new format (monitor_paths)
                        monitor_paths = config.get('monitor_paths', [])
                        if not monitor_paths and 'monitor_path' in config:
                            # Backward compatibility: convert old format to new
                            monitor_paths = [config.get('monitor_path', '')]
                            config['monitor_paths'] = monitor_paths
                        
                        print(f"   → Monitor Paths: {monitor_paths}")
                        print(f"   → Backend URL: {config.get('backend_url', 'Not set')}")
                        print(f"   → Config Location: {config_path}")
                    
                    return config
            else:
                print(f"❌ Config file not found: {config_path}")
                # Try to find where config might be
                appdata = os.environ.get('APPDATA', '')
                if appdata:
                    expected_path = Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "config.json"
                    print(f"💡 Expected path: {expected_path}")
                    print(f"   Does it exist? {'Yes' if expected_path.exists() else 'No'}")
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing config file: {e}")
            print(f"   File might be corrupted: {self.config_path}")
        except Exception as e:
            print(f"❌ Error loading config: {e}")
        
        return None
    
    def find_sent_files_path(self):
        """Find where sent_files.json should be located"""
        # Try same directory as config
        if hasattr(self, 'config_path') and self.config_path:
            config_dir = Path(self.config_path).parent
            sent_path = config_dir / "sent_files.json"
            if config_dir.exists():
                return sent_path
        
        # Try AppData directory
        appdata = os.environ.get('APPDATA', '')
        if appdata:
            appdata_path = Path(appdata) / "LogMonitor" / "LogMonitorAgent" / "sent_files.json"
            return appdata_path
        
        # Fallback to current directory
        return Path("sent_files.json")
    
    def load_sent_files(self):
        """Load list of already processed files"""
        sent_file = self.find_sent_files_path()
        try:
            if sent_file.exists():
                with open(sent_file, 'r') as f:
                    files = json.load(f)
                    print(f"📋 Loaded {len(files)} previously sent files from: {sent_file}")
                    return files
        except (json.JSONDecodeError, Exception) as e:
            print(f"⚠️ Could not load sent files: {e}")
            # Return empty list and recreate file
            with open(sent_file, 'w') as f:
                json.dump([], f)
        
        return []
    
    def save_sent_file(self, file_path, file_hash=None, file_position=None, send_type="full"):
        """Save processed file to avoid duplicates"""
        try:
            # Store file path, hash, and position
            file_info = {
                "path": file_path,
                "last_hash": file_hash,
                "last_position": file_position,  # NEW: Store position
                "last_modified": time.time(),
                "send_type": send_type  # NEW: Track if we sent full or incremental
            }
            
            # Check if file already in list
            file_exists = False
            for i, info in enumerate(self.sent_files):
                if isinstance(info, dict) and info.get("path") == file_path:
                    self.sent_files[i] = file_info
                    file_exists = True
                    break
            
            if not file_exists:
                self.sent_files.append(file_info)
            
            sent_file = self.find_sent_files_path()
            
            # Only create directory if it already exists (don't create AppData after uninstall)
            if sent_file.parent.exists():
                with open(sent_file, 'w') as f:
                    json.dump(self.sent_files, f, indent=2)
                print(f"💾 Updated sent files list: {len(self.sent_files)} files")
            else:
                print(f"⚠️ Sent files directory doesn't exist, skipping save: {sent_file.parent}")
        except Exception as e:
            print(f"⚠️ Could not save sent files: {e}")
    
    def calculate_file_hash(self, file_path):
        """Calculate file hash to detect changes"""
        try:
            if not os.path.exists(file_path):
                return None
                
            hasher = hashlib.md5()
            with open(file_path, 'rb') as f:
                # Read in chunks for large files
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            print(f"⚠️ Could not calculate hash for {file_path}: {e}")
            return None
    
    def is_file_changed(self, file_path):
        """Check if file has changed since last send"""
        current_hash = self.calculate_file_hash(file_path)
        if not current_hash:
            return True  # If can't calculate hash, assume changed
        
        # Check if we have previous hash for this file
        for file_info in self.sent_files:
            if isinstance(file_info, dict) and file_info.get("path") == file_path:
                previous_hash = file_info.get("last_hash")
                if previous_hash and previous_hash == current_hash:
                    return False  # File hasn't changed
                else:
                    return True  # File has changed or no previous hash
        
        return True  # File not in sent_files list yet
    
    def get_file_info(self, file_path):
        """Get stored info for a file"""
        for file_info in self.sent_files:
            if isinstance(file_info, dict) and file_info.get("path") == file_path:
                return file_info
        return None
    
    def get_last_sent_position(self, file_path):
        """Get last sent position for incremental reading"""
        file_info = self.get_file_info(file_path)
        if file_info:
            return file_info.get("last_position", 0)
        return 0
    
    def get_incremental_content(self, file_path, last_position):
        """Read only new content from file since last position"""
        try:
            if not os.path.exists(file_path):
                return None, 0
            
            current_size = os.path.getsize(file_path)
            
            # If file was truncated or last_position is invalid, send full file
            if last_position > current_size or last_position < 0:
                print(f"⚠️ File truncated or invalid position, sending full file: {file_path}")
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                return content, current_size, "full"
            
            # If no new content, return empty
            if last_position == current_size:
                return "", current_size, "no_change"
            
            # Read only new content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(last_position)
                content = f.read()
            
            return content, current_size, "incremental"
            
        except Exception as e:
            print(f"⚠️ Error reading incremental content from {file_path}: {e}")
            # Fallback to full read
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            return content, os.path.getsize(file_path), "full"
    
    def get_real_machine_id(self):
        """Get real machine ID from Windows registry at runtime"""
        try:
            if platform.system() == "Windows":
                # Get Computer Name and Machine GUID
                powershell_cmd = (
                    "$computerName = $env:COMPUTERNAME; "
                    "$machineGuid = (Get-ItemProperty -Path "
                    "'HKLM:\\SOFTWARE\\Microsoft\\Cryptography' -Name MachineGuid).MachineGuid; "
                    "Write-Host \"${computerName}_${machineGuid}\""
                )
                
                result = subprocess.run(
                    ["powershell", "-Command", powershell_cmd],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    machine_id = result.stdout.strip()
                    if machine_id:
                        return machine_id
        except Exception as e:
            print(f"⚠️ Could not get machine ID: {e}")
        
        # Fallback: use hostname
        try:
            return socket.gethostname()
        except Exception as e:
            return "unknown_machine"
    
    def send_to_backend(self, file_path, force_full=False):
        """Send file content to backend - UPDATED with incremental sending"""
        try:
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                print(f"⚠️ File no longer exists: {file_path}")
                return False
            
            # Calculate current hash
            current_hash = self.calculate_file_hash(file_path)
            
            # Get real machine ID at runtime (not from config)
            real_machine_id = self.get_real_machine_id()
            
            # Get last sent position
            last_position = self.get_last_sent_position(file_path)
            
            # Determine if we should send full or incremental content
            send_full = force_full or last_position == 0
            
            if send_full:
                # Send entire file
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                send_type = "full"
                new_position = os.path.getsize(file_path)
                print(f"📤 Sending FULL file: {file_path_obj.name}")
            else:
                # Send only new content since last position
                content, new_position, content_type = self.get_incremental_content(file_path, last_position)
                send_type = content_type
                
                if content_type == "no_change":
                    print(f"⏭️ No new content: {file_path_obj.name}")
                    return True  # Nothing to send but still success
                elif content_type == "incremental":
                    bytes_sent = new_position - last_position
                    print(f"📤 Sending INCREMENTAL ({bytes_sent} bytes): {file_path_obj.name}")
                else:
                    print(f"📤 Sending FULL (fallback): {file_path_obj.name}")
            
            # Prepare data
            data = {
                "machine_id": real_machine_id,
                "file_path": str(file_path),
                "file_name": file_path_obj.name,
                "file_size": os.path.getsize(file_path),
                "content": content,
                "timestamp": time.time(),
                "send_type": send_type,  # NEW: Tell backend if this is full or incremental
                "position": new_position  # NEW: Current position after this send
            }
            
            # Send to backend
            headers = {"Content-Type": "application/json"}
            
            # if self.config.get("auth_token"):
            #     headers["Authorization"] = f"Bearer {self.config['auth_token']}"
            
            backend_url = self.config.get("backend_url")
            if not backend_url:
                print("❌ Backend URL not configured")
                return False
            
            response = requests.post(
                backend_url,
                json=data,
                headers=headers,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                print(f"✅ Successfully sent ({send_type}): {file_path_obj.name}")
                # Save with current hash and position
                self.save_sent_file(file_path, current_hash, new_position, send_type)
                return True
            else:
                print(f"❌ Failed to send {file_path_obj.name}: HTTP {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                return False
                
        except requests.exceptions.ConnectionError:
            print(f"❌ Could not connect to backend: {self.config.get('backend_url')}")
            return False
        except requests.exceptions.Timeout:
            print(f"❌ Request timeout for {file_path}")
            return False
        except Exception as e:
            print(f"❌ Error sending {file_path}: {str(e)}")
            return False
    
    def process_file(self, file_path, force_send=False):
        """Process a single file - UPDATED TO DETECT CHANGES"""
        if not self.config:
            print("❌ No configuration available")
            return
        
        # Check if file should be monitored
        file_ext = Path(file_path).suffix.lower()
        monitored_exts = self.config.get("file_extensions", [".log", ".txt", ".json", ".xml", ".csv"])
        
        if file_ext not in monitored_exts:
            return
        
        # Check if file has changed since last send
        has_changed = self.is_file_changed(file_path)
        
        if not has_changed and not force_send:
            print(f"⏭️ No changes detected: {Path(file_path).name}")
            return
        
        # Send to backend (with changes or forced)
        if self.send_to_backend(file_path, force_full=force_send):
            reason = "changes detected" if has_changed else "forced send"
            print(f"📝 Processed ({reason}): {Path(file_path).name}")
    
    def start(self):
        """Start monitoring the directories"""
        if not self.config:
            print("❌ No configuration found. Please run installer first.")
            return False
        
        # Get monitor paths (handle both old and new format)
        monitor_paths = self.config.get("monitor_paths", [])
        if not monitor_paths and 'monitor_path' in self.config:
            # Backward compatibility: convert old format to new
            monitor_paths = [self.config.get("monitor_path")]
        
        if not monitor_paths:
            print("❌ No monitor paths configured")
            return False
        
        # Validate all paths exist
        for path in monitor_paths:
            monitor_path_obj = Path(path)
            if not monitor_path_obj.exists():
                print(f"❌ Monitor path does not exist: {path}")
                print(f"   Please create the directory or update the configuration")
                return False
        
        print(f"🚀 Starting monitor...")
        print(f"📁 Paths: {', '.join(monitor_paths)}")
        print(f"🌐 Backend: {self.config.get('backend_url')}")
        print(f"🆔 Machine ID: {self.config.get('machine_id')}")
        print(f"📄 Extensions: {', '.join(self.config.get('file_extensions', []))}")
        
        # Create event handler
        class LogHandler(FileSystemEventHandler):
            def __init__(self, callback):
                self.callback = callback
                self.last_processed = {}  # Track last modification times
            
            def on_created(self, event):
                if not event.is_directory:
                    print(f"➕ New file detected: {Path(event.src_path).name}")
                    self.callback(event.src_path, force_send=True)
            
            def on_modified(self, event):
                if not event.is_directory:
                    # Avoid rapid-fire modifications
                    file_path = event.src_path
                    current_time = time.time()
                    last_time = self.last_processed.get(file_path, 0)
                    
                    # Only process if at least 1 second has passed since last modification
                    if current_time - last_time > 1.0:
                        print(f"✏️ File modified: {Path(event.src_path).name}")
                        self.callback(event.src_path, force_send=False)
                        self.last_processed[file_path] = current_time
                    else:
                        print(f"⏱️  Skipping rapid modification: {Path(event.src_path).name}")
        
        # Set up observer
        try:
            self.observer = Observer()
            event_handler = LogHandler(self.process_file)
            
            # Schedule monitoring for all paths
            for monitor_path in monitor_paths:
                self.observer.schedule(event_handler, monitor_path, recursive=True)
                print(f"✅ Watching directory: {monitor_path}")
            
            self.observer.start()
            print("ℹ️  Will send file updates when content changes")
            print("=" * 50)
            
            # Process existing files (force send for initial processing)
            self.process_existing_files(monitor_paths)
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to start observer: {e}")
            return False
    
    def process_existing_files(self, monitor_paths=None):
        """Process files that already exist in the directories"""
        if not self.config:
            return
        
        # Use provided paths or get from config
        if monitor_paths is None:
            monitor_paths = self.config.get("monitor_paths", [])
            if not monitor_paths and 'monitor_path' in self.config:
                monitor_paths = [self.config.get("monitor_path")]
        
        if not monitor_paths:
            return
        
        monitored_exts = self.config.get("file_extensions", [".log", ".txt", ".json", ".xml", ".csv"])
        
        print(f"🔍 Scanning existing files...")
        file_count = 0
        
        for monitor_path in monitor_paths:
            print(f"   Scanning: {monitor_path}")
            for ext in monitored_exts:
                try:
                    for file in Path(monitor_path).rglob(f"*{ext}"):
                        if file.is_file():
                            # Force send existing files on startup
                            self.process_file(str(file), force_send=True)
                            file_count += 1
                except Exception as e:
                    print(f"⚠️ Error scanning for {ext} files in {monitor_path}: {e}")
        
        print(f"📊 Found {file_count} existing files to process")
    
    def stop(self):
        """Stop monitoring"""
        if self.observer:
            print("🛑 Stopping monitor...")
            self.observer.stop()
            self.observer.join()
            print("✅ Monitoring stopped")