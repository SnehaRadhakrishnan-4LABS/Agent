"""
Log Monitor Agent Installer

A secure, production-grade installation and configuration utility for the Log Monitor Agent.

Security Features:
- Encrypted storage of authentication tokens
- Input validation for URLs and file paths
- Structured logging with audit trails
- Type hints for better code safety
- Comprehensive error handling
"""

import tkinter as tk
import tkinter.messagebox as messagebox
import tkinter.filedialog as filedialog
import json
import uuid
import os
import sys
import shutil
import time
import subprocess
import logging
import re
from pathlib import Path
from typing import Optional, Dict, List, Tuple, Any
from urllib.parse import urlparse
from datetime import datetime

# Windows registry import
try:
    import winreg
except ImportError:
    import _winreg as winreg

# # Encryption support
# try:
#     from cryptography.fernet import Fernet
#     from cryptography.hazmat.primitives import hashes
#     from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
#     from cryptography.hazmat.backends import default_backend
#     import base64
#     ENCRYPTION_AVAILABLE = True
# except ImportError:
#     ENCRYPTION_AVAILABLE = False
#     print("⚠️  cryptography library not installed. Secrets won't be encrypted.")
#     print("   Install with: pip install cryptography")

# Process management support
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


class ConfigurationEncryptor:
    """Handles encryption/decryption of sensitive configuration data."""
    
    def __init__(self, machine_id: str) -> None:
        """
        Initialize the encryptor with a machine-specific key.
        
        Args:
            machine_id: Unique machine identifier for key derivation
        """
        self.machine_id = machine_id
        self.cipher_suite: Optional[Fernet] = None
        
        if ENCRYPTION_AVAILABLE:
            self._derive_key()
    
    def _derive_key(self) -> None:
        """Derive an encryption key from machine ID using PBKDF2."""
        try:
            # Use system information to derive a key
            salt = self.machine_id.encode()[:16].ljust(16, b'0')
            
            kdf = PBKDF2(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
                backend=default_backend()
            )
            
            # Derive key from machine UUID
            key = base64.urlsafe_b64encode(kdf.derive(self.machine_id.encode()))
            self.cipher_suite = Fernet(key)
        except Exception as e:
            logging.warning(f"Failed to initialize encryption: {e}")
            self.cipher_suite = None
    
    def encrypt(self, data: str) -> str:
        """
        Encrypt a string value.
        
        Args:
            data: Plain text to encrypt
            
        Returns:
            Encrypted string or original data if encryption unavailable
        """
        if not self.cipher_suite:
            return data
        
        try:
            encrypted = self.cipher_suite.encrypt(data.encode())
            return encrypted.decode()
        except Exception as e:
            logging.error(f"Encryption failed: {e}")
            return data
    
    def decrypt(self, data: str) -> str:
        """
        Decrypt an encrypted string value.
        
        Args:
            data: Encrypted string to decrypt
            
        Returns:
            Decrypted plain text or original data if decryption fails
        """
        if not self.cipher_suite:
            return data
        
        try:
            decrypted = self.cipher_suite.decrypt(data.encode())
            return decrypted.decode()
        except Exception as e:
            logging.warning(f"Decryption failed: {e}")
            return data


class InputValidator:
    """Validates user input for security and correctness."""
    
    # Maximum lengths for various fields
    MAX_PATH_LENGTH = 260  # Windows MAX_PATH
    MAX_URL_LENGTH = 2083  # Internet Explorer limit
    # MAX_TOKEN_LENGTH = 1000
    
    # Valid URL schemes
    VALID_SCHEMES = ('http', 'https')
    
    # Regex patterns
    # TOKEN_PATTERN = re.compile(r'^[a-zA-Z0-9._\-]+$')
    
    @staticmethod
    def validate_path(path_str: str) -> Tuple[bool, str]:
        """
        Validate a file system path.
        
        Args:
            path_str: Path to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not path_str:
            return False, "Path cannot be empty"
        
        if len(path_str) > InputValidator.MAX_PATH_LENGTH:
            return False, f"Path exceeds maximum length of {InputValidator.MAX_PATH_LENGTH}"
        
        try:
            path = Path(path_str).resolve()
            
            # Check for suspicious path traversal patterns
            if ".." in path_str:
                return False, "Path traversal patterns not allowed"
            
            # Disallow only critical system paths
            # Note: Allow ProgramData for application logs (e.g., Tosca Testsuite)
            critical_system_paths = [
                '\\windows\\',           # Windows system files
                '\\system32\\',          # System binaries
                'c:\\windows\\',         # Windows root
                'c:\\system32\\',        # System root
            ]
            path_lower = str(path).lower()
            
            # Also check for restricted system directories
            restricted_patterns = [
                'program files\\x86\\',
                'program files (x86)\\',
                'pagefile',
                'hiberfil',
            ]
            
            for critical_path in critical_system_paths:
                if critical_path in path_lower:
                    return False, f"Cannot monitor system directory. Choose a user or application data folder instead."
            
            for pattern in restricted_patterns:
                if pattern in path_lower:
                    return False, f"Cannot monitor protected system directory. Choose a user or application data folder instead."
            
            return True, ""
        
        except (ValueError, OSError) as e:
            return False, f"Invalid path: {str(e)}"
    
    @staticmethod
    def validate_url(url_str: str) -> Tuple[bool, str]:
        """
        Validate a backend API URL.
        
        Args:
            url_str: URL to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not url_str:
            return False, "URL cannot be empty"
        
        if len(url_str) > InputValidator.MAX_URL_LENGTH:
            return False, f"URL exceeds maximum length of {InputValidator.MAX_URL_LENGTH}"
        
        try:
            parsed = urlparse(url_str)
            
            # Check scheme
            if parsed.scheme not in InputValidator.VALID_SCHEMES:
                return False, f"URL must use {' or '.join(InputValidator.VALID_SCHEMES)}"
            
            # Check host
            if not parsed.netloc:
                return False, "URL must include a host"
            
            # Warn about HTTP in production
            if parsed.scheme == 'http':
                logging.warning("Using HTTP instead of HTTPS - recommended only for development")
            
            return True, ""
        
        except Exception as e:
            return False, f"Invalid URL format: {str(e)}"
    
    # @staticmethod
    # def validate_token(token_str: str) -> Tuple[bool, str]:
    #     """
    #     Validate an authentication token.
        
    #     Args:
    #         token_str: Token to validate
            
    #     Returns:
    #         Tuple of (is_valid, error_message)
    #     """
    #     if not token_str:
    #         return True, ""  # Token is optional
        
    #     if len(token_str) > InputValidator.MAX_TOKEN_LENGTH:
    #         return False, f"Token exceeds maximum length of {InputValidator.MAX_TOKEN_LENGTH}"
        
    #     if not InputValidator.TOKEN_PATTERN.match(token_str):
    #         return False, "Token contains invalid characters"
        
    #     return True, ""


class AgentInstaller:
    """Main installer class for the Log Monitor Agent."""
    
    def __init__(self) -> None:
        """Initialize the installer with configuration paths and logging."""
        self.app_name = "LogMonitorAgent"
        self.company_name = "LogMonitor"
        self.display_name = "Log Monitor Agent"
        self.version = "1.0.0"
        self.exe_name = "LogMonitorAgent.exe"
        
        # Define config paths (but DON'T create yet)
        self.config_dir = Path(os.environ.get('APPDATA', '')) / self.company_name / self.app_name
        self.config_file = self.config_dir / "config.json"
        self.sent_files_file = self.config_dir / "sent_files.json"
        self.log_file = self.config_dir / "installer.log"
        
        # Track installation state BEFORE logging setup
        self.is_installed = self.check_if_installed()
        self.encryptor: Optional[ConfigurationEncryptor] = None
        
        # Setup logging to temp location (console only, no file yet)
        self._setup_logging()
        
        logging.info(f"Installer initialized - Installation state: {'INSTALLED' if self.is_installed else 'NOT INSTALLED'}")
    
    def _setup_logging(self) -> None:
        """Configure logging to console ONLY (no file creation yet)."""
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        
        try:
            # Get root logger
            logger = logging.getLogger()
            
            # Remove existing handlers to prevent duplicates
            logger.handlers = []
            
            # Console handler ONLY (no file handler until install)
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(logging.Formatter(log_format))
            
            # Root logger
            logger.setLevel(logging.DEBUG)
            logger.addHandler(console_handler)
            
        except Exception as e:
            print(f"⚠️ Failed to setup logging: {e}")
    
    def _setup_file_logging(self) -> None:
        """Setup file logging AFTER directory is created (called during install only)."""
        try:
            log_format = '%(asctime)s - %(levelname)s - %(message)s'
            
            # Get root logger
            logger = logging.getLogger()
            
            # Add file handler now that directory exists
            file_handler = logging.FileHandler(self.log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(logging.Formatter(log_format))
            
            logger.addHandler(file_handler)
            logging.info(f"File logging started: {self.log_file}")
            
        except Exception as e:
            logging.warning(f"Could not setup file logging: {e}")
    
    def check_if_installed(self) -> bool:
        """
        Check if the agent is already installed.
        
        Returns:
            True if config file exists, False otherwise
        """
        return self.config_file.exists()
    
    def _initialize_encryptor(self, machine_id: str) -> None:
        """Initialize the configuration encryptor."""
        self.encryptor = ConfigurationEncryptor(machine_id)
    
    def stop_agent_process(self) -> bool:
        """
        Stop all running agent processes gracefully.
        
        Returns:
            True if processes were stopped or none running, False on error
        """
        logging.info("Attempting to stop running agent processes...")
        processes_stopped = 0
        
        # Method 1: Using psutil (preferred)
        if PSUTIL_AVAILABLE:
            try:
                for proc in psutil.process_iter(['name', 'pid', 'exe', 'cmdline']):
                    try:
                        proc_info = proc.as_dict(attrs=['name', 'pid', 'exe', 'cmdline'])
                        
                        should_stop = False
                        
                        # Check by executable name
                        if proc_info.get('name') and self.exe_name.lower() in proc_info['name'].lower():
                            should_stop = True
                        
                        # Check by command line
                        if proc_info.get('cmdline'):
                            cmdline_str = ' '.join(proc_info['cmdline']).lower()
                            if any(x in cmdline_str for x in ['logmonitor', 'agent.py', 'monitor.py']):
                                should_stop = True
                        
                        if should_stop:
                            logging.info(f"Found process: {proc_info.get('name')} (PID: {proc_info.get('pid')})")
                            

                            try:
                                if proc.is_running():
                                    proc.terminate()
                                    try:
                                        proc.wait(timeout=3)
                                        logging.info(f"Gracefully terminated PID: {proc_info.get('pid')}")
                                    except psutil.TimeoutExpired:
                                        proc.kill()
                                        logging.warning(f"Force killed PID: {proc_info.get('pid')}")
                            except psutil.NoSuchProcess:
                                pass
                            

                            processes_stopped += 1
                        
                    except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                        continue
                
                if processes_stopped > 0:
                    logging.info(f"Stopped {processes_stopped} agent process(es)")
                    time.sleep(2)
                    return True
                else:
                    logging.info("No running agent processes found")
                    return True
            except Exception as e:
                logging.warning(f"Error using psutil: {e}")
        
        # Method 2: Fallback using taskkill
        try:
            logging.info("Attempting taskkill as fallback...")
            result = subprocess.run(
                ['taskkill', '/F', '/IM', self.exe_name, '/T'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                logging.info("Taskkill executed successfully")
                time.sleep(2)
                return True
        
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logging.debug(f"Taskkill failed: {e}")
        
        logging.info("Process stopping completed")
        return True
    
    def remove_startup_shortcut(self) -> None:
        """Remove startup shortcuts from all possible locations."""
        logging.info("Removing startup shortcuts...")
        
        startup_locations = [
            Path(os.getenv('APPDATA', '')) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup",
        ]
        
        # Add all users startup if available
        program_data = os.getenv('ProgramData')
        if program_data:
            startup_locations.append(
                Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
            )
        
        removed_count = 0
        
        for startup_path in startup_locations:
            try:
                if not startup_path.exists():
                    continue
                
                for ext in ['.vbs', '.lnk', '.bat']:
                    shortcut_file = startup_path / f"{self.app_name}{ext}"
                    if shortcut_file.exists():
                        try:
                            shortcut_file.unlink()
                            logging.info(f"Removed startup shortcut: {shortcut_file}")
                            removed_count += 1
                        except Exception as e:
                            logging.warning(f"Could not remove {shortcut_file}: {e}")
            
            except Exception as e:
                logging.warning(f"Could not access startup directory {startup_path}: {e}")
        
        if removed_count == 0:
            logging.info("No startup shortcuts found to remove")
    
    def clean_up_files(self) -> None:
        """Remove all configuration and data files."""
        logging.info("Cleaning up installation files...")
        
        # CRITICAL: Close all logging handlers FIRST to release file locks
        logger = logging.getLogger()
        for handler in logger.handlers[:]:  # Create a copy of list to iterate
            try:
                handler.close()
                logger.removeHandler(handler)
            except Exception as e:
                logging.debug(f"Could not close handler: {e}")
        
        # Now wait a moment for filesystem to release locks
        time.sleep(1)
        
        # Remove main config directory
        if self.config_dir.exists():
            try:
                # Remove files inside directory first
                for item in self.config_dir.iterdir():
                    try:
                        if item.is_file():
                            item.unlink()
                            logging.info(f"Removed file: {item.name}")
                        elif item.is_dir():
                            shutil.rmtree(item, ignore_errors=True)
                            logging.info(f"Removed directory: {item.name}")
                    except Exception as e:
                        logging.warning(f"Could not remove {item}: {e}")
                
                # Now remove the main directory
                shutil.rmtree(self.config_dir, ignore_errors=True)
                
                # Verify it's gone
                if not self.config_dir.exists():
                    logging.info(f"✅ Successfully removed config directory: {self.config_dir}")
                else:
                    logging.warning(f"⚠️ Config directory still exists: {self.config_dir}")
                    
            except PermissionError:
                logging.warning(f"Permission denied removing {self.config_dir} - may require admin")
            except Exception as e:
                logging.warning(f"Could not remove config directory: {e}")
        
        # Remove local config files
        local_files = [
            "config.json",
            "sent_files.json",
            "config.example.json",
            f"{self.app_name}.spec",
            "agent.spec"
        ]
        
        for file_name in local_files:
            file_path = Path(file_name)
            if file_path.exists():
                try:
                    file_path.unlink()
                    logging.info(f"Removed: {file_name}")
                except Exception as e:
                    logging.warning(f"Could not remove {file_name}: {e}")
        
        # Remove cache files
        cache_patterns = ["*.cache", "*.tmp", "*.bak", "*.old"]
        for pattern in cache_patterns:
            for file_path in Path.cwd().glob(pattern):
                try:
                    file_path.unlink()
                    logging.info(f"Removed cache: {file_path.name}")
                except Exception as e:
                    logging.debug(f"Could not remove {file_path}: {e}")
        
        logging.info("File cleanup completed")
    
    def add_to_programs_and_features(self, install_dir: str, exe_path: str) -> str:
        """
        Add uninstall entry to Windows registry.
        
        Args:
            install_dir: Installation directory path
            exe_path: Path to executable
            
        Returns:
            Registry location where entry was added
        """
        logging.info("Registering in Windows Programs & Features...")
        
        uninstall_key_path = f"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{self.app_name}"
        
        try:
            location = ""
            key = None
            access_flags = winreg.KEY_WRITE
            
            # Try HKEY_LOCAL_MACHINE first (for all users)
            try:
                key = winreg.CreateKeyEx(
                    winreg.HKEY_LOCAL_MACHINE,
                    uninstall_key_path,
                    0,
                    access_flags | winreg.KEY_WOW64_64KEY
                )
                location = "HKEY_LOCAL_MACHINE"
                logging.info("Registered in HKEY_LOCAL_MACHINE")
            
            except PermissionError:
                logging.warning("No admin rights, falling back to HKEY_CURRENT_USER")
                key = winreg.CreateKeyEx(
                    winreg.HKEY_CURRENT_USER,
                    uninstall_key_path,
                    0,
                    access_flags
                )
                location = "HKEY_CURRENT_USER"
                logging.info("Registered in HKEY_CURRENT_USER")
            
            # Set registry values
            registry_values = {
                "DisplayName": (winreg.REG_SZ, self.display_name),
                "DisplayVersion": (winreg.REG_SZ, self.version),
                "Publisher": (winreg.REG_SZ, self.company_name),
                "UninstallString": (winreg.REG_SZ, f'"{exe_path}" --uninstall /S'),
                "QuietUninstallString": (winreg.REG_SZ, f'"{exe_path}" --uninstall /S'),
                "InstallLocation": (winreg.REG_SZ, str(install_dir)),
                "InstallDate": (winreg.REG_SZ, time.strftime("%Y%m%d")),
                "DisplayIcon": (winreg.REG_SZ, exe_path),
                "NoModify": (winreg.REG_DWORD, 1),
                "NoRepair": (winreg.REG_DWORD, 1),
                "URLInfoAbout": (winreg.REG_SZ, "https://logmonitor.example.com"),
            }
            
            for value_name, (value_type, value_data) in registry_values.items():
                try:
                    winreg.SetValueEx(key, value_name, 0, value_type, value_data)
                except Exception as e:
                    logging.warning(f"Could not set registry value {value_name}: {e}")
            
            # Set estimated size
            try:
                if getattr(sys, 'frozen', False):
                    exe_size = os.path.getsize(exe_path)
                    estimated_size = exe_size // 1024
                    winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, estimated_size)
            except Exception as e:
                logging.debug(f"Could not set EstimatedSize: {e}")
            
            winreg.CloseKey(key)
            
            logging.info(f"Successfully registered in {location}")
            return location
        
        except Exception as e:
            logging.error(f"Could not add to Programs and Features: {e}")
            return "FAILED"
    
    def remove_from_programs_and_features(self) -> List[str]:
        """
        Remove uninstall entry from Windows registry.
        
        Returns:
            List of registry locations where entries were removed
        """
        logging.info("Removing from Windows Programs & Features...")
        
        uninstall_key_path = f"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{self.app_name}"
        wow_key_path = f"Software\\Wow6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{self.app_name}"
        
        registry_locations = [
            ("HKEY_LOCAL_MACHINE", uninstall_key_path, winreg.HKEY_LOCAL_MACHINE),
            ("HKEY_LOCAL_MACHINE (Wow6432Node)", wow_key_path, winreg.HKEY_LOCAL_MACHINE),
            ("HKEY_CURRENT_USER", uninstall_key_path, winreg.HKEY_CURRENT_USER),
        ]
        
        removed_from: List[str] = []
        
        for location_name, key_path, hive in registry_locations:
            try:
                winreg.DeleteKey(hive, key_path)
                removed_from.append(location_name)
                logging.info(f"Removed from {location_name}")
            
            except FileNotFoundError:
                logging.debug(f"Registry key not found in {location_name}")
            except PermissionError:
                logging.warning(f"No permission to remove from {location_name}")
            except Exception as e:
                logging.warning(f"Error removing from {location_name}: {e}")
        
        if removed_from:
            logging.info(f"Successfully removed from: {', '.join(removed_from)}")
        else:
            logging.info("No registry entries found to remove")
        
        return removed_from
    
    def verify_uninstall(self) -> bool:
        """
        Verify that the uninstall was successful.
        
        Returns:
            True if uninstall is complete, False if issues remain
        """
        logging.info("Verifying uninstall...")
        
        # Close all handlers before verification
        logger = logging.getLogger()
        for handler in logger.handlers[:]:
            try:
                handler.close()
                logger.removeHandler(handler)
            except Exception as e:
                logging.debug(f"Could not close handler: {e}")
        
        time.sleep(1)
        
        issues: List[str] = []
        
        # Check: Running processes
        if PSUTIL_AVAILABLE:
            try:
                for proc in psutil.process_iter(['name']):
                    try:
                        if self.exe_name.lower() in proc.info['name'].lower():
                            issues.append(f"Agent process still running: {proc.info['name']}")
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            except Exception as e:
                print(f"Could not check running processes: {e}")
        
        # Check: Config directory
        if self.config_dir.exists():
            issues.append(f"Config directory still exists: {self.config_dir}")
            
            # Try to force remove it
            try:
                print(f"Attempting to force remove: {self.config_dir}")
                shutil.rmtree(self.config_dir, ignore_errors=True)
                time.sleep(1)
                
                if self.config_dir.exists():
                    # Try one more time with file removal
                    for item in self.config_dir.iterdir():
                        try:
                            if item.is_file():
                                item.unlink()
                            elif item.is_dir():
                                shutil.rmtree(item, ignore_errors=True)
                        except Exception as e:
                            print(f"Could not remove {item}: {e}")
                    
                    # Try again
                    shutil.rmtree(self.config_dir, ignore_errors=True)
                    
                    if not self.config_dir.exists():
                        issues.remove(f"Config directory still exists: {self.config_dir}")
                        print(f"✅ Successfully force removed: {self.config_dir}")
                    else:
                        print(f"⚠️ Could not remove config directory after retry")
            except Exception as e:
                print(f"Force removal failed: {e}")
        
        # Check: Startup shortcuts
        startup_path = Path(os.getenv('APPDATA', '')) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        for ext in ['.vbs', '.lnk', '.bat']:
            shortcut = startup_path / f"{self.app_name}{ext}"
            if shortcut.exists():
                issues.append(f"Startup shortcut still exists: {shortcut}")
        
        # Check: Local config files
        if Path("config.json").exists():
            issues.append("Local config.json still exists")
        
        if issues:
            print("Uninstall verification found issues:")
            for issue in issues:
                print(f"  - {issue}")
            return False
        else:
            print("Uninstall verification complete - no issues found")
            return True
    
    def create_startup_shortcut(self) -> None:
        """Create a startup shortcut for the Windows startup folder."""
        logging.info("Creating startup shortcut...")
        
        try:
            startup_path = Path(os.getenv('APPDATA', '')) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
            startup_path.mkdir(parents=True, exist_ok=True)
            
            if getattr(sys, 'frozen', False):
                exe_path = sys.executable
            else:
                exe_path = sys.argv[0]
            
            vbs_content = f'''Set WshShell = CreateObject("WScript.Shell")
WshShell.Run chr(34) & "{exe_path}" & chr(34), 0
Set WshShell = Nothing
'''
            
            vbs_file = startup_path / f"{self.app_name}.vbs"
            with open(vbs_file, 'w') as f:
                f.write(vbs_content)
            
            logging.info(f"Created startup shortcut: {vbs_file}")
        
        except Exception as e:
            logging.warning(f"Could not create startup shortcut: {e}")
    
    def create_gui(self) -> None:
        """Create the installation GUI."""
        root = tk.Tk()
        root.title(f"{self.app_name} Setup")
        root.geometry("550x500")
        root.resizable(False, False)
        
        # Center window
        root.update_idletasks()
        width = 550
        height = 500
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')
        
        # Variables
        monitor_path_1 = tk.StringVar()
        monitor_path_2 = tk.StringVar()
        backend_url = tk.StringVar(value="")
        # auth_token = tk.StringVar()
        
        def browse_directory(path_var) -> None:
            """Open directory browser dialog."""
            directory = filedialog.askdirectory(
                title="Select Directory to Monitor",
                initialdir=os.path.expanduser("~")
            )
            if directory:
                path_var.set(directory)
        
        def load_existing_config() -> bool:
            """Load existing configuration if available."""
            if self.config_file.exists():
                try:
                    with open(self.config_file, 'r') as f:
                        config = json.load(f)
                    
                    # Handle both old format (monitor_path) and new format (monitor_paths)
                    monitor_paths = config.get('monitor_paths', [])
                    if not monitor_paths and 'monitor_path' in config:
                        # Backward compatibility: convert old format to new
                        monitor_paths = [config.get('monitor_path', '')]
                    
                    if len(monitor_paths) > 0:
                        monitor_path_1.set(monitor_paths[0])
                    if len(monitor_paths) > 1:
                        monitor_path_2.set(monitor_paths[1])
                    
                    backend_url.set(config.get('backend_url', 'https://localhost:8000/api/logs'))
                    # Don't display the token for security
                    
                    return True
                except Exception as e:
                    logging.warning(f"Could not load existing config: {e}")
            return False
        
        def install() -> None:
            """Install the agent with full validation."""
            # Validate at least one monitor path is provided
            path1 = monitor_path_1.get().strip()
            path2 = monitor_path_2.get().strip()
            
            if not path1 and not path2:
                messagebox.showerror("Missing Path", "Please provide at least one directory to monitor.")
                return
            
            monitor_paths = []
            
            # Validate first path
            if path1:
                path_valid, path_error = InputValidator.validate_path(path1)
                if not path_valid:
                    messagebox.showerror("Invalid Path 1", path_error)
                    return
                
                # Validate directory exists or create it
                monitor_dir = Path(path1)
                if not monitor_dir.exists():
                    create_dir = messagebox.askyesno(
                        "Directory Not Found",
                        f"The directory does not exist:\n{path1}\n\nCreate it?"
                    )
                    if create_dir:
                        try:
                            monitor_dir.mkdir(parents=True, exist_ok=True)
                            logging.info(f"Created directory: {monitor_dir}")
                        except Exception as e:
                            messagebox.showerror("Error", f"Could not create directory:\n{str(e)}")
                            return
                    else:
                        return
                
                monitor_paths.append(str(monitor_dir.resolve()))
            
            # Validate second path
            if path2:
                path_valid, path_error = InputValidator.validate_path(path2)
                if not path_valid:
                    messagebox.showerror("Invalid Path 2", path_error)
                    return
                
                # Validate directory exists or create it
                monitor_dir = Path(path2)
                if not monitor_dir.exists():
                    create_dir = messagebox.askyesno(
                        "Directory Not Found",
                        f"The directory does not exist:\n{path2}\n\nCreate it?"
                    )
                    if create_dir:
                        try:
                            monitor_dir.mkdir(parents=True, exist_ok=True)
                            logging.info(f"Created directory: {monitor_dir}")
                        except Exception as e:
                            messagebox.showerror("Error", f"Could not create directory:\n{str(e)}")
                            return
                    else:
                        return
                
                monitor_paths.append(str(monitor_dir.resolve()))
            
            # Validate backend URL
            url_valid, url_error = InputValidator.validate_url(backend_url.get())
            if not url_valid:
                messagebox.showerror("Invalid URL", url_error)
                return
            
            # # Validate token
            # token_valid, token_error = InputValidator.validate_token(auth_token.get())
            # if not token_valid:
            #     messagebox.showerror("Invalid Token", token_error)
            #     return
            
            try:
                logging.info("=" * 50)
                logging.info("STARTING INSTALLATION")
                logging.info("=" * 50)
                
                # STEP 1: Create config directory NOW (first and only directory creation)
                logging.info(f"Creating config directory: {self.config_dir}")
                self.config_dir.mkdir(parents=True, exist_ok=True)
                logging.info("✅ Config directory created")
                
                # STEP 2: Setup file logging now that directory exists
                self._setup_file_logging()
                
                # STEP 3: Create config
                logging.info("Creating configuration...")
                config: Dict[str, Any] = {
                    "monitor_paths": monitor_paths,
                    "backend_url": backend_url.get(),
                    # "auth_token": self.encryptor.encrypt(auth_token.get()) if auth_token.get() and self.encryptor else auth_token.get(),
                    "file_extensions": [".log", ".txt", ".json", ".xml", ".csv"],
                    "agent_name": self.app_name,
                    "company_name": self.company_name,
                    "version": self.version,
                    "install_timestamp": int(time.time())
                }
                
                # Save config
                with open(self.config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                
                logging.info(f"✅ Config saved to: {self.config_file}")
                
                # Set restrictive file permissions (Windows)
                try:
                    import stat
                    os.chmod(self.config_file, stat.S_IRUSR | stat.S_IWUSR)
                    logging.info("✅ File permissions set")
                except Exception as e:
                    logging.warning(f"Could not set file permissions: {e}")
                
                # Save current directory config for backward compatibility
                logging.info("Creating local config backup...")
                current_config = Path("config.json")
                with open(current_config, 'w') as f:
                    json.dump(config, f, indent=2)
                logging.info("✅ Local config backup created")
                
                # Initialize sent files
                logging.info("Initializing sent files tracker...")
                with open(self.sent_files_file, 'w') as f:
                    json.dump([], f)
                logging.info("✅ Sent files tracker created")
                
                # Create startup shortcut
                logging.info("Creating startup shortcut...")
                self.create_startup_shortcut()
                logging.info("✅ Startup shortcut created")
                
                # Get executable path
                if getattr(sys, 'frozen', False):
                    exe_path = sys.executable
                    install_dir = os.path.dirname(exe_path)
                else:
                    exe_path = sys.argv[0]
                    install_dir = os.path.dirname(os.path.abspath(__file__))
                
                # Register with Windows
                logging.info("Registering with Windows...")
                reg_result = self.add_to_programs_and_features(install_dir, exe_path)
                
                logging.info("=" * 50)
                logging.info("✅ INSTALLATION COMPLETED SUCCESSFULLY")
                logging.info("=" * 50)
                
                # Build success message
                paths_display = "\n".join([f"  • {path}" for path in monitor_paths])
                success_message = (
                    f"{self.app_name} installed successfully!\n\n"
                    f"📁 Monitor Paths:\n{paths_display}\n"
                    f"🌐 Backend URL: {backend_url.get()}\n\n"
                )
                
                if reg_result == "HKEY_LOCAL_MACHINE":
                    success_message += "✅ Will appear in Apps & Features\n\n"
                elif reg_result == "HKEY_CURRENT_USER":
                    success_message += "⚠️  Current user only (run as Admin for all users)\n\n"
                else:
                    success_message += "⚠️  Could not register (run as Admin)\n\n"
                
                success_message += "Agent will start automatically on system startup.\n\n💡 Machine ID will be auto-detected from system."
                
                messagebox.showinfo("Installation Complete", success_message)
                root.destroy()
            
            except Exception as e:
                logging.error(f"❌ Installation failed: {e}")
                messagebox.showerror("Error", f"Installation failed:\n{str(e)}")
        
        def uninstall() -> None:
            """Uninstall the agent completely."""
            response = messagebox.askyesno(
                "Confirm Uninstall",
                "Uninstall Log Monitor Agent?\n\n"
                "This will:\n"
                "1. Stop all monitoring processes\n"
                "2. Remove startup entry\n"
                "3. Remove from Programs & Features\n"
                "4. Delete all configuration data\n\n"
                "Continue?"
            )
            
            if not response:
                return
            
            try:
                logging.info("=" * 50)
                logging.info("STARTING COMPLETE UNINSTALLATION")
                logging.info("=" * 50)
                
                # Step 1: Stop processes
                self.stop_agent_process()
                time.sleep(2)
                
                # Step 2: Remove registry
                self.remove_from_programs_and_features()
                
                # Step 3: Remove shortcuts
                self.remove_startup_shortcut()
                
                # Step 4: Clean files
                self.clean_up_files()
                
                # Step 5: Verify
                success = self.verify_uninstall()
                
                logging.info("=" * 50)
                
                if success:
                    success_msg = (
                        "✅ LOG MONITOR AGENT UNINSTALLED\n\n"
                        "The agent has been completely removed.\n"
                        "You can safely delete the executable."
                    )
                    messagebox.showinfo("Uninstall Complete", success_msg)
                    logging.info("Uninstall completed successfully")
                else:
                    warning_msg = (
                        "⚠️  UNINSTALL MAY BE INCOMPLETE\n\n"
                        "Some items could not be removed.\n"
                        "Please restart and try again or contact support."
                    )
                    messagebox.showwarning("Uninstall Warning", warning_msg)
                    logging.warning("Uninstall completed with issues")
                
                root.destroy()
            
            except Exception as e:
                logging.error(f"Uninstall failed: {e}")
                error_msg = f"Uninstall failed:\n{str(e)}\n\nRun as Administrator or contact support."
                messagebox.showerror("Error", error_msg)
        
        # Load existing config
        load_existing_config()
        
        # Main frame
        main_frame = tk.Frame(root, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        # Title
        tk.Label(main_frame, text=f"{self.app_name} Setup", font=("Arial", 16, "bold")).pack(pady=(0, 20))
        
        # Config frame
        config_frame = tk.LabelFrame(main_frame, text="Configuration", padx=10, pady=10)
        config_frame.pack(fill="x", pady=(0, 20))
        
        # Monitor path
        tk.Label(config_frame, text="Directory to Monitor (1st):", font=("Arial", 10)).grid(row=0, column=0, sticky="w", pady=5)
        path_frame_1 = tk.Frame(config_frame)
        path_frame_1.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        tk.Entry(path_frame_1, textvariable=monitor_path_1, width=45).pack(side="left", fill="x", expand=True)
        tk.Button(path_frame_1, text="Browse", command=lambda: browse_directory(monitor_path_1), width=10).pack(side="right", padx=(5, 0))
        
        # Monitor path 2
        tk.Label(config_frame, text="Directory to Monitor (2nd - Optional):", font=("Arial", 10)).grid(row=2, column=0, sticky="w", pady=5)
        path_frame_2 = tk.Frame(config_frame)
        path_frame_2.grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        tk.Entry(path_frame_2, textvariable=monitor_path_2, width=45).pack(side="left", fill="x", expand=True)
        tk.Button(path_frame_2, text="Browse", command=lambda: browse_directory(monitor_path_2), width=10).pack(side="right", padx=(5, 0))
        
        # Backend URL
        tk.Label(config_frame, text="Backend API URL:", font=("Arial", 10)).grid(row=4, column=0, sticky="w", pady=5)
        tk.Entry(config_frame, textvariable=backend_url, width=45).grid(row=5, column=0, columnspan=2, sticky="ew", pady=5)
        
        # # Auth token
        # tk.Label(config_frame, text="Authentication Token (Optional):", font=("Arial", 10)).grid(row=6, column=0, sticky="w", pady=5)
        # tk.Entry(config_frame, textvariable=auth_token, width=45, show="*").grid(row=7, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        
        # File types info
        file_types_frame = tk.Frame(config_frame, relief="groove", borderwidth=1)
        file_types_frame.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        tk.Label(file_types_frame, text="Monitored File Types: .log, .txt, .json, .xml, .csv", font=("Arial", 9)).pack(padx=5, pady=3)
        
        # Buttons
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))
        
        if self.is_installed:
            tk.Button(button_frame, text="Uninstall", command=uninstall, width=12, bg="#ff4444", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=5)
        else:
            tk.Button(button_frame, text="Install", command=install, width=12, bg="#44aa44", fg="white", font=("Arial", 10, "bold")).pack(side="left", padx=5)
        
        tk.Button(button_frame, text="Cancel", command=root.destroy, width=12, font=("Arial", 10)).pack(side="right", padx=5)
        
        # Admin note
        admin_frame = tk.Frame(main_frame, bg="#fff3cd", relief="solid", borderwidth=1)
        admin_frame.pack(fill="x", pady=(20, 0))
        tk.Label(admin_frame, text="💡 Run as Administrator for best results (Apps & Features visibility, complete uninstall)", font=("Arial", 9), bg="#fff3cd", fg="#856404", wraplength=500).pack(padx=10, pady=5)
        
        # # Feature notes
        # if not ENCRYPTION_AVAILABLE:
        #     enc_frame = tk.Frame(main_frame, bg="#d1ecf1", relief="solid", borderwidth=1)
        #     enc_frame.pack(fill="x", pady=(10, 0))
        #     tk.Label(enc_frame, text="⚠️  Install cryptography: pip install cryptography (recommended for secure token storage)", font=("Arial", 8), bg="#d1ecf1", fg="#0c5460", wraplength=500).pack(padx=10, pady=3)
        
        if not PSUTIL_AVAILABLE:
            psutil_frame = tk.Frame(main_frame, bg="#d1ecf1", relief="solid", borderwidth=1)
            psutil_frame.pack(fill="x", pady=(5, 0))
            tk.Label(psutil_frame, text="ℹ️  Install psutil: pip install psutil (recommended for better process management)", font=("Arial", 8), bg="#d1ecf1", fg="#0c5460", wraplength=500).pack(padx=10, pady=3)
        
        root.mainloop()


def run_installer() -> None:
    """Entry point for the installer GUI."""
    try:
        installer = AgentInstaller()
        installer.create_gui()
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    installer = AgentInstaller()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--test-uninstall":
        logging.info("Running uninstall test...")
        installer.stop_agent_process()
        installer.remove_from_programs_and_features()
        installer.remove_startup_shortcut()
        installer.clean_up_files()
        installer.verify_uninstall()
    else:
        run_installer()


