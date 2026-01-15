# src/agent.py - UPDATED WITH REGISTRY DEBUGGING
import sys
import os
import time
import json
from pathlib import Path

# ===== FIXED IMPORTS =====
def setup_imports():
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    if base_path not in sys.path:
        sys.path.insert(0, base_path)
    
    try:
        from monitor import FileMonitor
        from installer import run_installer, AgentInstaller
        return FileMonitor, run_installer, AgentInstaller
    except ImportError as e:
        print(f"⚠️ Import error: {e}")
        sys.path.insert(0, os.path.dirname(base_path))
        from monitor import FileMonitor
        from installer import run_installer, AgentInstaller
        return FileMonitor, run_installer, AgentInstaller

# Import modules
FileMonitor, run_installer, AgentInstaller = setup_imports()

def check_and_install():
    """Check if installed, if not run installer automatically"""
    # Check multiple possible config locations
    config_paths = [
        Path("config.json"),  # Current folder
        Path(os.environ.get('APPDATA', '')) / "LogMonitor" / "LogMonitorAgent" / "config.json",
        Path.home() / ".logmonitor" / "config.json",
    ]
    
    for config_path in config_paths:
        if config_path.exists():
            print(f"✅ Found config at: {config_path}")
            return True  # Already installed
    
    # No config found - run installer
    print("=" * 50)
    print("📁 Generic Log Monitor Agent - First Time Setup")
    print("=" * 50)
    print("Welcome! It looks like this is your first time running the agent.")
    print("The setup wizard will guide you through installation.")
    print("\nPlease follow the installation steps...")
    input("\nPress Enter to continue to setup...")
    
    run_installer()
    return False  # Installer will restart or exit

def handle_uninstall():
    """Handle uninstall command from Windows Apps & Features"""
    try:
        print("=" * 50)
        print("🔄 Uninstalling Log Monitor Agent...")
        print("=" * 50)
        
        # Check if we should run silent uninstall (from Control Panel)
        is_silent = len(sys.argv) > 2 and sys.argv[2] == "/S"
        
        if is_silent:
            # Silent uninstall for Control Panel
            print("Running silent uninstall from Control Panel...")
            
            # Import installer to use its uninstall methods
            installer = AgentInstaller()
            
            # 1. First stop the current process
            print("\n🔴 Stopping agent service...")
            installer.stop_agent_process()
            time.sleep(2)
            
            # 2. Remove from registry
            print("\n🗑️ Removing from Programs & Features...")
            installer.remove_from_programs_and_features()
            
            # 3. Remove startup
            print("\n📋 Removing startup entry...")
            installer.remove_startup_shortcut()
            
            # 4. Remove config
            print("\n📁 Removing configuration...")
            config_dir = Path(os.environ.get('APPDATA', '')) / "LogMonitor" / "LogMonitorAgent"
            if config_dir.exists():
                import shutil
                shutil.rmtree(config_dir, ignore_errors=True)
                print(f"✅ Removed config directory: {config_dir}")
            
            # 5. Clean local files
            print("\n🗂️ Cleaning up local files...")
            local_files = ["config.json", "sent_files.json"]
            for file_name in local_files:
                file_path = Path(file_name)
                if file_path.exists():
                    file_path.unlink()
                    print(f"✅ Removed: {file_name}")
            
            print("\n" + "=" * 50)
            print("✅ SILENT UNINSTALL COMPLETE")
            print("=" * 50)
            print("\n💡 You can now delete the agent executable.")
            
            # Exit immediately
            sys.exit(0)
            
        else:
            # Show GUI uninstaller
            print("Launching uninstaller GUI...")
            installer = AgentInstaller()
            installer.create_gui()  # This will show the uninstall dialog
        
        sys.exit(0)
        
    except Exception as e:
        print(f"❌ Uninstall failed: {e}")
        print("💡 Please try running the installer and use the Uninstall button.")
        input("Press Enter to exit...")
        sys.exit(1)

def check_registry_entry():
    """Check if the app is registered in Windows registry"""
    try:
        import winreg
        
        print("\n🔍 Checking Windows registry entries...")
        
        # Check HKEY_CURRENT_USER
        try:
            key_path = "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LogMonitorAgent"
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
            display_name, _ = winreg.QueryValueEx(key, "DisplayName")
            winreg.CloseKey(key)
            print(f"✅ Found in HKEY_CURRENT_USER: {display_name}")
        except FileNotFoundError:
            print("❌ Not found in HKEY_CURRENT_USER")
        except Exception as e:
            print(f"⚠️ Error checking HKEY_CURRENT_USER: {e}")
        
        # Check HKEY_LOCAL_MACHINE
        try:
            key_path = "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LogMonitorAgent"
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ)
            display_name, _ = winreg.QueryValueEx(key, "DisplayName")
            winreg.CloseKey(key)
            print(f"✅ Found in HKEY_LOCAL_MACHINE: {display_name}")
        except FileNotFoundError:
            print("❌ Not found in HKEY_LOCAL_MACHINE (admin required)")
        except Exception as e:
            print(f"⚠️ Error checking HKEY_LOCAL_MACHINE: {e}")
            
    except ImportError:
        print("⚠️ Could not import winreg module")
    except Exception as e:
        print(f"⚠️ Error checking registry: {e}")

def main():
    """Main agent entry point"""
    
    # Check for command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install":
            print("=" * 50)
            print("📁 Generic Log Monitor Agent - Setup")
            print("=" * 50)
            run_installer()
            sys.exit(0)
        
        elif sys.argv[1] == "--uninstall":
            handle_uninstall()
        
        elif sys.argv[1] == "--check-registry":
            check_registry_entry()
            input("\nPress Enter to exit...")
            sys.exit(0)
        
        elif sys.argv[1] in ["--help", "-h"]:
            print("\nUsage:")
            print("  LogMonitorAgent.exe                     : Run agent or setup wizard")
            print("  LogMonitorAgent.exe --install           : Run setup wizard")
            print("  LogMonitorAgent.exe --uninstall         : Show uninstall GUI")
            print("  LogMonitorAgent.exe --uninstall /S      : Silent uninstall (for Control Panel)")
            print("  LogMonitorAgent.exe --check-registry    : Check Windows registry entries")
            print("  LogMonitorAgent.exe --help              : Show this message")
            print("\nNote: Some Windows versions may not show HKEY_CURRENT_USER entries")
            print("      in Apps & Features. Use --check-registry to verify.")
            input("\nPress Enter to exit...")
            sys.exit(0)
    
    # No arguments - check if installed
    is_installed = check_and_install()
    
    if not is_installed:
        # Installer ran, check if config exists
        config_exists = any([
            Path("config.json").exists(),
            Path(os.environ.get('APPDATA', '')) / "LogMonitor" / "LogMonitorAgent" / "config.json",
        ])
        
        if not config_exists:
            print("\n❌ Installation was cancelled or failed.")
            input("Press Enter to exit...")
            sys.exit(1)
        
        # Optionally check registry
        print("\n📋 Installation Summary:")
        check_registry_entry()
        print("\n💡 If not showing in Apps & Features, try running as Administrator")
        
        # Ask if user wants to start monitoring
        print("\n" + "=" * 50)
        print("Do you want to start monitoring now?")
        print("1. Yes, start monitoring")
        print("2. No, exit")
        
        choice = input("\nEnter choice (1 or 2): ").strip()
        if choice != "1":
            print("\nYou can start monitoring anytime by running LogMonitorAgent.exe")
            input("Press Enter to exit...")
            sys.exit(0)
    
    # Normal agent operation
    monitor = FileMonitor()
    
    if not monitor.config:
        print("❌ Configuration error!")
        print("💡 Please run the setup again:")
        print("   LogMonitorAgent.exe --install")
        input("\nPress Enter to exit...")
        sys.exit(1)
    
    print(f"🚀 Starting monitor...")
    
    # Handle both old format (monitor_path) and new format (monitor_paths)
    monitor_paths = monitor.config.get('monitor_paths', [])
    if not monitor_paths and 'monitor_path' in monitor.config:
        monitor_paths = [monitor.config.get('monitor_path')]
    
    if monitor_paths:
        print(f"📁 Paths: {', '.join(monitor_paths)}")
    
    print(f"🌐 Backend: {monitor.config.get('backend_url')}")
    print(f"🆔 Machine ID: {monitor.config.get('machine_id')}")
    print("=" * 50)
    print("📊 Monitoring started. Press Ctrl+C to stop.")
    print("=" * 50)
    
    try:
        if monitor.start():
            while True:
                time.sleep(1)
        else:
            print("❌ Failed to start monitor")
            input("Press Enter to exit...")
            
    except KeyboardInterrupt:
        print("\n🛑 Stopping monitor...")
        monitor.stop()
        print("✅ Monitor stopped successfully.")
    except Exception as e:
        print(f"❌ Error: {e}")
        monitor.stop()

if __name__ == "__main__":
    main()


