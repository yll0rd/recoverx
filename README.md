# RecoverX - File Recovery Application

A comprehensive PyQt6-based file recovery application for Windows that performs digital forensics and file carving operations. Features an integrated GUI with drive selection, real-time scanning progress, and file extraction capabilities.

## Features

### Core Capabilities

1. **Integrated File Recovery Interface**
   - Unified GUI combining drive selection, scanning, and file extraction
   - Real-time progress monitoring with detailed activity logs
   - Support for JPEG and PNG file recovery
   - Asynchronous scanning with thread-safe operations

2. **Dual Scan Modes**
   - **Physical Hardware Scan**: Direct access to physical drives (PhysicalDrive0, PhysicalDrive1, etc.)
   - **Logical Volume Scan**: Partition-level access (C:, E:, etc.)
   - Queries Windows drives using WMI (Win32_DiskDrive and Win32_LogicalDisk)

3. **File Extraction**
   - Automatic detection of JPEG and PNG file headers
   - Smart file boundary detection with proper trailer handling
   - Saves recovered files with timestamps
   - Validates file integrity during extraction

### Safety Features

- **Administrator Privilege Check**: Validates admin rights on startup with warning dialog
- **C: Drive Warning**: Special warning when selecting the system drive (C:)
- **Drive Access Validation**: Disables functionality if not running as Administrator
- **Thread-Safe Operations**: Separate drive handles for scanning and extraction

### Technical Implementation

#### Physical Drive Path Format
```
\\.\PhysicalDrive0  -> First physical disk
\\.\PhysicalDrive1  -> Second physical disk
```

#### Logical Volume Path Format
```
\\.\C:  -> System drive (C:)
\\.\E:  -> USB or external drive (E:)
```

## Requirements

```
Python 3.10+
PyQt6>=6.4.0
WMI>=1.5.1
pywin32>=305
```

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run as Administrator (required for physical drive access):
```bash
# Right-click Python or terminal and select "Run as Administrator"
python main_window.py
```

## Quick Start

For a quick guide to get started, see [QUICKSTART.md](QUICKSTART.md).

## Usage

### Running the Application

```bash
# Make sure to run as Administrator
python main_window.py
```

The application provides an integrated interface with three main tabs:
1. **Drive Selection**: Choose between physical drives or logical volumes
2. **Output Directory**: Select where recovered files will be saved
3. **Scan & Extract**: Monitor progress and view extraction logs

### Basic Workflow

1. **Select Drive**: Choose a physical drive or logical volume from the first tab
2. **Choose Output**: Select an output directory for recovered files
3. **Start Scan**: Click "Start Scan" to begin the recovery process
4. **Monitor Progress**: Watch real-time progress and activity logs
5. **Review Results**: Check the output directory for recovered files

### Programmatic Usage (Advanced)

If you need to integrate the components into your own application:

### Programmatic Usage (Advanced)

If you need to integrate the components into your own application:

#### Using the Main Window

```python
from main_window import MainWindow
from PyQt6.QtWidgets import QApplication
import sys

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
```

#### Using Drive Selection Component

```python
from drive_selection import DriveSelectionWindow, DriveSelector
from PyQt6.QtWidgets import QApplication
import sys

app = QApplication(sys.argv)
window = DriveSelectionWindow()
window.show()

# Get selected drive path
device_id = window.get_selected_device_id()
print(f"Selected: {device_id}")

sys.exit(app.exec())
```

#### Using File Scanner

```python
from drive_scanner import DriveScanner
from PyQt6.QtCore import QObject

class ScanHandler(QObject):
    def __init__(self):
        super().__init__()
        self.scanner = DriveScanner()
        self.scanner.progress_update.connect(self.on_progress)
        self.scanner.file_found.connect(self.on_file_found)
        self.scanner.scan_complete.connect(self.on_complete)
    
    def on_progress(self, percent, message):
        print(f"Progress: {percent}% - {message}")
    
    def on_file_found(self, file_type, offset, size):
        print(f"Found {file_type} at offset {offset}, size {size}")
    
    def on_complete(self):
        print("Scan complete!")

# Start scanning
handler = ScanHandler()
handler.scanner.scan_drive("\\.\PhysicalDrive1", max_size=1024*1024*1024)
```

### Reading from Physical Drive

```python
device_id = window.get_selected_device_id()  # e.g., "\\.\PhysicalDrive1"

try:
    with open(device_id, 'rb') as drive:
        # Read first sector (MBR)
        mbr = drive.read(512)
        print(f"Read {len(mbr)} bytes from MBR")
        
        # Seek to specific position
        drive.seek(1024 * 1024)  # 1 MB
        data = drive.read(4096)
        
except PermissionError:
    print("Administrator privileges required!")
except Exception as e:
    print(f"Error: {e}")
```

### Reading from Logical Volume

```python
device_id = window.get_selected_device_id()  # e.g., "\\.\E:"

try:
    with open(device_id, 'rb') as volume:
        # Read boot sector
        boot_sector = volume.read(512)
        
        # Check filesystem signature
        if boot_sector[510:512] == b'\x55\xAA':
            print("Valid boot sector signature found")
            
except PermissionError:
    print("Administrator privileges required!")
except Exception as e:
    print(f"Error: {e}")
```

## WMI Query Details

### Physical Drives (Win32_DiskDrive)

The `Win32_DiskDrive` WMI class provides:
- **DeviceID**: Physical drive path (`\\.\PhysicalDrive0`)
- **Model**: Drive manufacturer and model
- **Size**: Total capacity in bytes
- **MediaType**: Type of media (Fixed, Removable, External)

### Logical Volumes (Win32_LogicalDisk)

The `Win32_LogicalDisk` WMI class provides:
- **DeviceID**: Drive letter (e.g., `C:`)
- **VolumeName**: User-defined volume label
- **Size**: Partition capacity in bytes
- **DriveType**: 
  - 2 = Removable Disk (USB drives, SD cards)
  - 3 = Local Disk (Fixed partitions)

## Security Considerations

### Administrator Requirements

Physical drive and logical volume access requires Administrator privileges because:
1. Direct hardware access bypasses filesystem layers
2. Raw disk operations can modify boot sectors and partition tables
3. Windows restricts low-level disk access to prevent data corruption

### C: Drive Warning

Scanning the system drive (C:) is discouraged because:
- Windows may lock system files and prevent access
- Active file operations can interfere with scanning
- Risk of system instability if modified incorrectly
- Better to use external drives for file recovery

## API Reference

### MainWindow Class

```python
class MainWindow(QMainWindow):
    """Main application window integrating all components"""
    
    def start_scan(self):
        """Start the drive scanning process"""
    
    def stop_scan(self):
        """Stop the current scan"""
    
    def extract_file(self, file_type: str, offset: int, size: int):
        """Extract a found file to the output directory"""
```

### DriveInfo Class

```python
class DriveInfo:
    device_id: str      # Device path (\\.\PhysicalDrive0 or \\.\C:)
    model: str          # Drive model or letter
    size_bytes: int     # Total capacity in bytes
    size_gb: float      # Capacity in gigabytes
    media_type: str     # Media type description
    is_logical: bool    # True for volumes, False for physical
    volume_label: str   # Volume label (logical only)
```

### DriveSelector Class

```python
class DriveSelector:
    @staticmethod
    def get_physical_drives() -> List[DriveInfo]:
        """Query all physical drives"""
    
    @staticmethod
    def get_logical_volumes() -> List[DriveInfo]:
        """Query all logical volumes (partitions)"""
    
    @staticmethod
    def is_admin() -> bool:
        """Check if running as Administrator"""
```

### DriveSelectionWindow Class

```python
class DriveSelectionWindow(QMainWindow):
    def get_selected_device_id(self) -> Optional[str]:
        """Get currently selected drive path"""
    
    def refresh_drives(self):
        """Refresh drive list"""
    
    def on_scan_mode_changed(self):
        """Handle scan mode switch"""
```

### DriveSelectionWindow Class

```python
class DriveSelectionWindow(QMainWindow):
    def get_selected_device_id(self) -> Optional[str]:
        """Get currently selected drive path"""
    
    def refresh_drives(self):
        """Refresh drive list"""
    
    def on_scan_mode_changed(self):
        """Handle scan mode switch"""
```

### DriveScanner Class

```python
class DriveScanner(QThread):
    """Asynchronous drive scanner with progress signals"""
    
    # Signals
    progress_update = pyqtSignal(int, str)  # percent, message
    file_found = pyqtSignal(str, int, int)  # file_type, offset, size
    scan_complete = pyqtSignal()
    scan_error = pyqtSignal(str)
    
    def scan_drive(self, device_id: str, max_size: int = None):
        """Start scanning a drive"""
    
    def stop(self):
        """Stop the current scan"""
```

### FileExtractor Class

```python
class FileExtractor:
    """Extract files from raw drive data"""
    
    @staticmethod
    def extract_file(device_id: str, offset: int, max_size: int, 
                     output_path: str, file_type: str) -> bool:
        """Extract a file from the specified offset"""
```

## UI Components

### Main Window Tabs

1. **Drive Selection Tab**
   - Scan Mode Radio Buttons (Physical/Logical)
   - Drive ComboBox with drive details
   - Refresh Button
   - Admin Status Label
   - Warning Label for system drive

2. **Output Directory Tab**
   - Directory path display
   - Browse button to select output location
   - Current selection indicator

3. **Scan & Extract Tab**
   - Start/Stop Scan buttons
   - Progress bar with percentage
   - Real-time activity log
   - File count statistics

## Project Structure

```
file-recover/v2/
├── main_window.py          # Main application entry point
├── drive_selection.py      # Drive selection GUI component
├── drive_scanner.py        # Asynchronous drive scanning engine
├── file_extractor.py       # File extraction utilities
├── output_selector.py      # Output directory selection
├── integrated_demo.py      # Integration test demo
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── QUICKSTART.md          # Quick start guide
└── ARCHITECTURE.md        # Architecture documentation
```

## Troubleshooting

### "Access Denied" Errors
- Make sure you're running Python as Administrator
- Right-click on your terminal/command prompt and select "Run as Administrator"

### No Drives Showing Up
- Click the "Refresh Drives" button
- Verify WMI service is running on your system
- Check Device Manager for drive visibility

### Scan Stuck or Slow
- Large drives can take significant time to scan
- Consider limiting scan size when testing
- Monitor the activity log for progress updates

### Files Not Extracting
- Verify output directory has write permissions
- Check available disk space
- Review activity log for extraction errors

## License

Developed for Digital Forensics and File Recovery applications.

## Contributing

For architecture details and contribution guidelines, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Author

[yll0rd](https://yll0rd.me)

Date: January 6, 2026
