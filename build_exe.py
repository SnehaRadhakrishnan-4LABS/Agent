# # build_exe.py - ADD WATCHDOG SUBMODULES
# import PyInstaller.__main__
# import os
# import shutil

# def build_executable():
#     """Build the agent as a single executable"""
    
#     print("Building Log Monitor Agent...")
    
#     # Clean previous builds
#     for folder in ["dist", "build", "__pycache__"]:
#         if os.path.exists(folder):
#             shutil.rmtree(folder, ignore_errors=True)
    
#     # Delete spec files
#     for spec in ["LogMonitorAgent.spec", "agent.spec"]:
#         if os.path.exists(spec):
#             os.remove(spec)
    
#     # ===== COMPLETE BUILD COMMAND =====
#     build_args = [
#         'src/agent.py',
#         '--name=LogMonitorAgent',
#         '--onefile',
#         '--clean',
#         '--noconfirm',
        
#         # Include source files
#         '--add-data=src/monitor.py:.',
#         '--add-data=src/installer.py:.',
#         '--add-data=src/__init__.py:.',
        
#         # ALL required hidden imports
#         '--hidden-import=monitor',
#         '--hidden-import=installer',
        
#         # Watchdog and ALL its submodules
#         '--hidden-import=watchdog',
#         '--hidden-import=watchdog.observers',
#         '--hidden-import=watchdog.events',
#         '--hidden-import=watchdog.observers.api',
#         '--hidden-import=watchdog.observers.polling',
#         '--hidden-import=watchdog.tricks',

#         '--hidden-import=psutil',
#         # Requests
#         '--hidden-import=requests',
#         '--hidden-import=urllib3',
#         '--hidden-import=chardet',
#         '--hidden-import=certifi',
#         '--hidden-import=idna',
        
#         # Tkinter
#         '--hidden-import=tkinter',
#         '--hidden-import=tkinter.messagebox',
#         '--hidden-import=tkinter.filedialog',
        
#         # Standard libraries
#         '--hidden-import=json',
#         '--hidden-import=hashlib',
#         '--hidden-import=uuid',
#         '--hidden-import=pathlib',
#         '--hidden-import=os',
#         '--hidden-import=sys',
#         '--hidden-import=time',

#         # Windows registry
#         '--hidden-import=winreg',
#     ]
    
#     print(f"Running: PyInstaller {' '.join(build_args)}")
    
#     try:
#         PyInstaller.__main__.run(build_args)
        
#         exe_path = "dist/LogMonitorAgent.exe"
#         if os.path.exists(exe_path):
#             size_mb = os.path.getsize(exe_path) / 1024 / 1024
#             print("\n" + "="*50)
#             print("✅ BUILD SUCCESSFUL!")
#             print("="*50)
#             print(f"📁 Executable: {exe_path}")
#             print(f"📏 Size: {size_mb:.2f} MB")
            
#             print("\n🔧 Testing...")
#             os.system(f'"{exe_path}" --help')
            
#         else:
#             print("\n❌ Build failed: Executable not created")
            
#     except Exception as e:
#         print(f"\n❌ Build failed: {e}")

# if __name__ == "__main__":
#     build_executable()

# build_exe.py - COMPLETE BUILD SCRIPT FOR LOG MONITOR AGENT
# Updated for incremental sending feature (No Cryptography)
import PyInstaller.__main__
import os
import shutil
import sys

def build_executable():
    """Build the agent as a single executable with all dependencies"""
    
    print("=" * 60)
    print("Building Log Monitor Agent v2.0")
    print("=" * 60)
    print("FEATURES:")
    print("✅ Incremental file sending (bandwidth efficient)")
    print("✅ File change detection via MD5 hashing")
    print("✅ Position-based tracking for updates")
    print("✅ No cryptography dependencies")
    print("✅ Windows registry integration")
    print("=" * 60)
    
    # Clean previous builds
    print("Cleaning previous builds...")
    for folder in ["dist", "build", "__pycache__"]:
        if os.path.exists(folder):
            try:
                shutil.rmtree(folder, ignore_errors=True)
                print(f"  Cleaned: {folder}")
            except Exception as e:
                print(f"  Warning: Could not clean {folder}: {e}")
    
    # Delete spec files
    print("Cleaning spec files...")
    for spec in ["LogMonitorAgent.spec", "agent.spec"]:
        if os.path.exists(spec):
            try:
                os.remove(spec)
                print(f"  Removed: {spec}")
            except Exception as e:
                print(f"  Warning: Could not remove {spec}: {e}")
    
    # ===== COMPLETE BUILD COMMAND =====
    print("\nConfiguring build parameters...")
    
    build_args = [
        'src/agent.py',           # Main entry point
        '--name=LogMonitorAgent', # Output name
        '--onefile',              # Single executable
        '--clean',                # Clean build cache
        '--noconfirm',           # Don't ask for confirmation
        '--console',             # Keep console window (for debugging)
        
        # ===== CRITICAL: Include all source files =====
        # Format: source_path:destination_in_bundle
        '--add-data=src/monitor.py;.',      # Monitor module (with incremental sending)
        '--add-data=src/installer.py;.',    # Installer module (no cryptography)
        '--add-data=src/__init__.py;.',     # Package init
        
        # ===== HIDDEN IMPORTS - COMPLETE LIST =====
        # Core modules imported by agent.py
        '--hidden-import=monitor',
        '--hidden-import=installer',
        
        # Watchdog and ALL its submodules (CRITICAL)
        '--hidden-import=watchdog',
        '--hidden-import=watchdog.observers',
        '--hidden-import=watchdog.events',
        '--hidden-import=watchdog.observers.api',
        '--hidden-import=watchdog.observers.polling',
        '--hidden-import=watchdog.observers.read_directory_changes',
        '--hidden-import=watchdog.observers.winapi',
        '--hidden-import=watchdog.tricks',
        '--hidden-import=watchdog.utils',
        '--hidden-import=watchdog.utils.dirsnapshot',
        
        # Requests and dependencies
        '--hidden-import=requests',
        '--hidden-import=urllib3',
        '--hidden-import=chardet',
        '--hidden-import=certifi',
        '--hidden-import=idna',
        
        # Psutil (process management - optional)
        '--hidden-import=psutil',
        
        # Tkinter (GUI installer)
        '--hidden-import=tkinter',
        '--hidden-import=tkinter.messagebox',
        '--hidden-import=tkinter.filedialog',
        '--hidden-import=tkinter.ttk',
        
        # Standard libraries used explicitly
        '--hidden-import=json',
        '--hidden-import=hashlib',           # For MD5 hashing (file change detection)
        '--hidden-import=uuid',              # For machine ID generation
        '--hidden-import=pathlib',
        '--hidden-import=os',
        '--hidden-import=sys',
        '--hidden-import=time',
        '--hidden-import=re',
        '--hidden-import=subprocess',        # Used in monitor.py for PowerShell commands
        '--hidden-import=shutil',
        '--hidden-import=logging',
        
        # Windows-specific imports
        '--hidden-import=winreg',
        
        # URL parsing
        '--hidden-import=urllib.parse',
        
        # Collections and typing
        '--hidden-import=collections',
        '--hidden-import=typing',
        
        # Threading (used by watchdog)
        '--hidden-import=threading',
        '--hidden-import=queue',
        
        # ===== WINDOWS-SPECIFIC OPTIONS =====
        '--icon=NONE',  # Add your icon file path here if you have one
        '--uac-admin',  # Request admin privileges if needed
        
        # ===== REMOVED: Cryptography imports (no longer needed) =====
        # ❌ REMOVED: '--hidden-import=cryptography'
        # ❌ REMOVED: '--hidden-import=cryptography.fernet'
        # ❌ REMOVED: '--hidden-import=cryptography.hazmat'
        
    ]
    
    # Print simplified command
    print(f"\nBuild command: pyinstaller {' '.join(build_args[:10])} ...")
    print(f"Total arguments: {len(build_args)}")
    
    print("\n" + "=" * 60)
    print("STARTING BUILD PROCESS...")
    print("=" * 60)
    
    try:
        # Run PyInstaller
        PyInstaller.__main__.run(build_args)
        
        # Check if build was successful
        exe_path = "dist/LogMonitorAgent.exe"
        if os.path.exists(exe_path):
            size_bytes = os.path.getsize(exe_path)
            size_mb = size_bytes / 1024 / 1024
            
            print("\n" + "=" * 60)
            print("✅ BUILD SUCCESSFUL!")
            print("=" * 60)
            print(f"📁 Executable: {os.path.abspath(exe_path)}")
            print(f"📏 Size: {size_mb:.2f} MB ({size_bytes:,} bytes)")
            
            # Display feature summary
            print("\n" + "=" * 60)
            print("✨ FEATURES INCLUDED:")
            print("=" * 60)
            print("1. INCREMENTAL FILE SENDING")
            print("   → File Modified → Calculate Hash → Compare")
            print("   → If changed → Read ONLY changes → Send ONLY changes")
            print("   → Position-based tracking for efficiency")
            
            print("\n2. FILE CHANGE DETECTION")
            print("   → MD5 hash calculation for accurate change detection")
            print("   → Avoids resending unchanged files")
            print("   → Hash comparison with stored values")
            
            print("\n3. NEW FILE DETECTION")
            print("   → Detects and sends new files immediately")
            print("   → Processes existing files on startup")
            
            print("\n4. INSTALLER & UNINSTALLER")
            print("   → GUI-based installation wizard")
            print("   → Windows registry integration")
            print("   → Clean uninstall with process termination")
            
            print("\n5. SECURITY FEATURES")
            print("   → Input validation for paths and URLs")
            print("   → No cryptography dependencies (simplified)")
            print("   → Structured logging with audit trails")
            
            # Test the executable
            print("\n" + "=" * 60)
            print("🔧 TESTING EXECUTABLE...")
            print("=" * 60)
            
            # Test help command
            print("\nTesting --help command:")
            return_code = os.system(f'"{exe_path}" --help')
            
            if return_code == 0:
                print("✅ Help command works!")
            else:
                print("⚠️  Help command returned non-zero exit code")
            
            # Test registry check
            print("\nTesting --check-registry command:")
            return_code = os.system(f'"{exe_path}" --check-registry')
            
            print("\n" + "=" * 60)
            print("📋 BUILD SUMMARY")
            print("=" * 60)
            print("The executable has been built with ALL required modules:")
            print("1. ✅ Agent core (agent.py)")
            print("2. ✅ Monitor module (monitor.py) - WITH INCREMENTAL SENDING")
            print("3. ✅ Installer module (installer.py) - NO CRYPTOGRAPHY")
            print("4. ✅ Watchdog file monitoring")
            print("5. ✅ Tkinter GUI installer")
            print("6. ✅ Windows registry support")
            print("7. ✅ Network communication (requests)")
            print("8. ✅ Process management (psutil) - OPTIONAL")
            print("9. ✅ MD5 hashing for change detection")
            
            print("\n❌ DEPENDENCIES REMOVED:")
            print("1. cryptography library (not needed)")
            
            print("\n🎯 NEXT STEPS:")
            print("1. Run: dist\\LogMonitorAgent.exe --install")
            print("2. Follow the installation wizard")
            print("3. Configure monitor paths and backend URL")
            print("4. Agent will start automatically")
            print("\n💡 For incremental sending test:")
            print("   - Monitor a log file")
            print("   - Append new lines to the file")
            print("   - Watch console: 'Sending INCREMENTAL (X bytes)'")
            
        else:
            print("\n❌ BUILD FAILED: Executable not created")
            print("Check for errors in the output above.")
            
            # Look for common issues
            print("\n🔍 COMMON ISSUES:")
            print("1. Missing Python packages - run: pip install watchdog requests pyinstaller")
            print("   Optional: pip install psutil (for better process management)")
            print("2. PyInstaller version - ensure latest: pip install --upgrade pyinstaller")
            print("3. Antivirus interference - temporarily disable during build")
            print("\n💡 Note: cryptography is NOT required anymore")
            
    except Exception as e:
        print(f"\n❌ BUILD FAILED WITH EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        
        print("\n💡 TROUBLESHOOTING:")
        print("1. Check all required packages are installed:")
        print("   pip install watchdog requests pyinstaller")
        print("   pip install tkinter  # Usually included with Python")
        print("2. Try building in a clean virtual environment")
        print("3. Check for syntax errors in your source files")
        print("\n⚠️  IMPORTANT: cryptography library is NOT required")
        print("   If you see errors about cryptography, check that")
        print("   you removed all cryptography imports from your code.")

if __name__ == "__main__":
    build_executable()