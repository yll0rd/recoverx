"""
File Carving Application - Drive Selection Module
==================================================
A standalone PyQt6-based GUI for selecting physical drives on Windows.

Requirements:
- Python 3.10+
- PyQt6
- wmi

Author: Senior Python Developer
Date: January 6, 2026
"""

import sys
import ctypes
from typing import List, Dict, Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QPushButton, QLabel, QMessageBox, QGroupBox, QRadioButton,
    QButtonGroup
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

try:
    import wmi
    WMI_AVAILABLE = True
except ImportError:
    WMI_AVAILABLE = False
    print("Warning: WMI module not available. Please install: pip install WMI")


class DriveInfo:
    """Data class to hold physical drive information."""
    
    def __init__(self, device_id: str, model: str, size_bytes: int, 
                 media_type: str = "Unknown", is_logical: bool = False,
                 volume_label: str = ""):
        self.device_id = device_id  # e.g., \\.\PhysicalDrive0 or \\.\E:
        self.model = model
        self.size_bytes = size_bytes
        self.size_gb = size_bytes / (1024 ** 3)  # Convert to GB
        self.media_type = media_type
        self.is_logical = is_logical  # True for logical volumes, False for physical
        self.volume_label = volume_label  # Label for logical volumes
    
    def get_display_name(self) -> str:
        """Returns user-friendly display string for ComboBox."""
        if self.is_logical:
            label_part = f" [{self.volume_label}]" if self.volume_label else ""
            return f"{self.device_id}{label_part} - {self.size_gb:.2f} GB"
        else:
            return f"{self.device_id} - {self.model} - {self.size_gb:.2f} GB"
    
    def __repr__(self):
        return f"DriveInfo({self.device_id}, {self.model}, {self.size_gb:.2f}GB, logical={self.is_logical})"


class DriveSelector:
    """Core logic for querying Windows physical drives and logical volumes using WMI."""

    
    @staticmethod
    def get_physical_drives() -> List[DriveInfo]:
        """
        Query Windows for all physical drives using WMI Win32_DiskDrive class.
        
        The Win32_DiskDrive WMI class represents physical disk drives as seen by Windows.
        This includes:
        - Fixed hard drives (MediaType: "Fixed hard disk media")
        - Removable drives (MediaType: "Removable media")
        - USB drives
        - External drives
        
        We filter to get actual physical storage devices, excluding:
        - Virtual drives
        - Network drives
        - Logical partitions (those are in Win32_LogicalDisk)
        
        Returns:
            List of DriveInfo objects containing drive details.
        """
        if not WMI_AVAILABLE:
            return []
        
        drives = []
        
        try:
            # Initialize WMI connection
            c = wmi.WMI()
            
            # Query Win32_DiskDrive for all physical drives
            # This WQL query gets all disk drives recognized by Windows
            disk_drives = c.Win32_DiskDrive()
            
            for disk in disk_drives:
                # Extract drive information
                device_id = disk.DeviceID  # e.g., \\.\PHYSICALDRIVE0
                model = disk.Model or "Unknown Model"
                size = int(disk.Size) if disk.Size else 0
                media_type = disk.MediaType or "Unknown"
                
                # MediaType helps identify the drive type:
                # - "Fixed hard disk media" = Internal HDD/SSD
                # - "Removable Media" = USB drives, SD cards
                # - "External hard disk media" = External drives
                
                drive_info = DriveInfo(
                    device_id=device_id,
                    model=model,
                    size_bytes=size,
                    media_type=media_type,
                    is_logical=False
                )
                
                drives.append(drive_info)
                
        except Exception as e:
            print(f"Error querying drives via WMI: {e}")
            return []
        
        return drives
    
    @staticmethod
    def get_logical_volumes() -> List[DriveInfo]:
        """
        Query Windows for all logical volumes using WMI Win32_LogicalDisk class.
        
        The Win32_LogicalDisk WMI class represents logical disk drives (partitions).
        
        DriveType values:
        - 0: Unknown
        - 1: No Root Directory
        - 2: Removable Disk (USB drives, SD cards)
        - 3: Local Disk (Fixed drives like C:, D:)
        - 4: Network Drive
        - 5: Compact Disc
        - 6: RAM Disk
        
        We filter for DriveType 2 (Removable) and 3 (Local Disk) only.
        
        IMPORTANT: The device path must be formatted as \\.\X: where X is the drive letter.
        This is the correct format for opening logical volumes with open() for raw access.
        
        Returns:
            List of DriveInfo objects containing logical volume details.
        """
        if not WMI_AVAILABLE:
            return []
        
        volumes = []
        
        try:
            # Initialize WMI connection
            c = wmi.WMI()
            
            # Query Win32_LogicalDisk for logical volumes
            # Filter for DriveType 2 (Removable) and 3 (Local Disk)
            logical_disks = c.Win32_LogicalDisk()
            
            for disk in logical_disks:
                drive_type = int(disk.DriveType) if disk.DriveType else 0
                
                # Filter: Only include Removable (2) and Local Disk (3)
                if drive_type not in [2, 3]:
                    continue
                
                # Extract volume information
                device_letter = disk.DeviceID  # e.g., "E:"
                volume_label = disk.VolumeName or "No Label"
                size = int(disk.Size) if disk.Size else 0
                
                # Format device path for raw access: \\.\E:
                device_path = f"\\\\.\\{device_letter}"
                
                # Determine media type description
                if drive_type == 2:
                    media_type = "Removable Disk"
                elif drive_type == 3:
                    media_type = "Local Disk"
                else:
                    media_type = "Unknown"
                
                volume_info = DriveInfo(
                    device_id=device_path,  # \\.\E: format for raw access
                    model=device_letter,  # Store letter for reference
                    size_bytes=size,
                    media_type=media_type,
                    is_logical=True,
                    volume_label=volume_label
                )
                
                volumes.append(volume_info)
                
        except Exception as e:
            print(f"Error querying logical volumes via WMI: {e}")
            return []
        
        return volumes
    
    @staticmethod
    def is_admin() -> bool:
        """
        Check if the current process is running with Administrator privileges.
        
        Physical drive access (opening \\.\PhysicalDriveX) requires admin rights.
        Without admin privileges, attempting to open these devices will fail with
        "Access Denied" errors.
        
        Returns:
            True if running as Administrator, False otherwise.
        """
        try:
            # Windows API call to check admin status
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False


class DriveSelectionWindow(QMainWindow):
    """Main window for the Drive Selection module."""

    drive_selected = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.is_admin = DriveSelector.is_admin()
        self.scan_mode = "physical"  # Default: physical drives
        self.init_ui()
        
        # Check admin privileges on startup
        if not self.is_admin:
            self.show_admin_warning()
        
        # Initial population of drives
        self.refresh_drives()
    
    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("File Carving - Drive Selection")
        self.setMinimumWidth(700)
        self.setMinimumHeight(350)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title label
        title_label = QLabel("Physical Drive Selection")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Scan mode selection group
        scan_mode_group = QGroupBox("Scan Mode")
        scan_mode_layout = QHBoxLayout()
        scan_mode_group.setLayout(scan_mode_layout)
        
        # Radio buttons for scan mode
        self.radio_physical = QRadioButton("Scan Physical Hardware")
        self.radio_logical = QRadioButton("Scan Logical Volumes (Partitions)")
        self.radio_physical.setChecked(True)  # Default selection
        
        # Button group to manage radio buttons
        self.scan_mode_button_group = QButtonGroup()
        self.scan_mode_button_group.addButton(self.radio_physical, 0)
        self.scan_mode_button_group.addButton(self.radio_logical, 1)
        self.scan_mode_button_group.buttonClicked.connect(self.on_scan_mode_changed)
        
        scan_mode_layout.addWidget(self.radio_physical)
        scan_mode_layout.addWidget(self.radio_logical)
        
        main_layout.addWidget(scan_mode_group)
        
        # Drive selection group box
        drive_group = QGroupBox("Select Target Drive")
        drive_layout = QVBoxLayout()
        drive_group.setLayout(drive_layout)
        
        # ComboBox for drive selection
        self.drive_combo = QComboBox()
        self.drive_combo.setMinimumHeight(30)
        self.drive_combo.currentIndexChanged.connect(self.on_drive_selected)
        drive_layout.addWidget(self.drive_combo)
        
        # Info label to show selected drive details
        self.info_label = QLabel("No drive selected")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("color: #555; padding: 5px;")
        drive_layout.addWidget(self.info_label)
        
        # Warning label for C: drive selection
        self.warning_label = QLabel()
        self.warning_label.setWordWrap(True)
        self.warning_label.setStyleSheet(
            "color: #ff6600; font-weight: bold; padding: 8px; "
            "background-color: #fff3cd; border: 1px solid #ffc107; border-radius: 4px;"
        )
        self.warning_label.hide()  # Hidden by default
        drive_layout.addWidget(self.warning_label)
        
        main_layout.addWidget(drive_group)
        
        # Button layout
        button_layout = QHBoxLayout()
        
        # Refresh button
        self.refresh_button = QPushButton("🔄 Refresh Drives")
        self.refresh_button.setMinimumHeight(35)
        self.refresh_button.clicked.connect(self.refresh_drives)
        button_layout.addWidget(self.refresh_button)
        
        # Get selected drive button (for demonstration)
        self.select_button = QPushButton("Get Selected Drive Path")
        self.select_button.setMinimumHeight(35)
        self.select_button.clicked.connect(self.show_selected_drive)
        self.select_button.setEnabled(False)
        button_layout.addWidget(self.select_button)
        
        main_layout.addLayout(button_layout)
        
        # Admin status label
        self.admin_label = QLabel()
        if self.is_admin:
            self.admin_label.setText("✓ Running with Administrator privileges")
            self.admin_label.setStyleSheet("color: green; font-weight: bold; padding: 5px;")
        else:
            self.admin_label.setText("⚠ NOT running as Administrator - Drive access will be limited")
            self.admin_label.setStyleSheet("color: red; font-weight: bold; padding: 5px;")
        self.admin_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.admin_label)
        
        # Add stretch to push everything to the top
        main_layout.addStretch()
    
    def show_admin_warning(self):
        """Display warning message if not running as Administrator."""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("Administrator Privileges Required")
        msg.setText("This application is not running with Administrator privileges.")
        msg.setInformativeText(
            "Physical drive access requires Administrator rights.\n\n"
            "Without admin privileges, you will not be able to:\n"
            "• Access raw physical drives (\\\\.\\PhysicalDriveX)\n"
            "• Perform low-level disk operations\n"
            "• Execute file carving operations\n\n"
            "Please restart this application as Administrator."
        )
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
        
        # Disable the drive selector
        self.drive_combo.setEnabled(False)
        self.select_button.setEnabled(False)
    
    def on_scan_mode_changed(self):
        """Handle scan mode radio button change."""
        if self.radio_physical.isChecked():
            self.scan_mode = "physical"
        else:
            self.scan_mode = "logical"
        
        # Refresh drives with new scan mode
        self.refresh_drives()
    
    def refresh_drives(self):
        """Refresh the list of available physical drives or logical volumes."""
        if not WMI_AVAILABLE:
            QMessageBox.critical(
                self,
                "WMI Not Available",
                "The WMI library is required but not installed.\n\n"
                "Please install it using:\npip install WMI"
            )
            return
        
        # Clear existing items
        self.drive_combo.clear()
        self.warning_label.hide()  # Hide warning by default
        
        if self.scan_mode == "physical":
            self.info_label.setText("Scanning for physical drives...")
        else:
            self.info_label.setText("Scanning for logical volumes...")
        
        QApplication.processEvents()  # Update UI
        
        # Query drives based on scan mode
        if self.scan_mode == "physical":
            drives = DriveSelector.get_physical_drives()
            no_drives_msg = "No physical drives detected"
        else:
            drives = DriveSelector.get_logical_volumes()
            no_drives_msg = "No logical volumes detected"
        
        if not drives:
            self.drive_combo.addItem(no_drives_msg)
            self.info_label.setText(no_drives_msg)
            self.select_button.setEnabled(False)
            return
        
        # Populate ComboBox
        for drive in drives:
            # Display name shown to user
            display_name = drive.get_display_name()
            
            # Add item to ComboBox
            self.drive_combo.addItem(display_name)
            
            # Store the raw DeviceID in UserRole for backend access
            # This is crucial for opening the drive later with open(device_id, 'rb')
            index = self.drive_combo.count() - 1
            self.drive_combo.setItemData(index, drive.device_id, Qt.ItemDataRole.UserRole)
        
        drive_type = "physical drive(s)" if self.scan_mode == "physical" else "logical volume(s)"
        self.info_label.setText(f"Found {len(drives)} {drive_type}")
        
        if self.is_admin:
            self.select_button.setEnabled(True)
    
    def on_drive_selected(self, index: int):
        """Handle drive selection change."""
        if index < 0:
            return
        
        # Get the device ID from UserRole
        device_id = self.drive_combo.itemData(index, Qt.ItemDataRole.UserRole)
        display_name = self.drive_combo.currentText()
        
        if device_id:
            self.info_label.setText(f"Selected: {display_name}")
            
            # Check if C: drive is selected (system drive warning)
            if self.scan_mode == "logical" and device_id == "\\\\.\\C:":
                self.warning_label.setText(
                    "⚠️ WARNING: Scanning the active System Drive (C:) may be blocked by Windows.\n"
                    "Recommended to scan external drives only. Proceed with caution!"
                )
                self.warning_label.show()
            else:
                self.warning_label.hide()
        else:
            self.info_label.setText("No valid drive selected")
            self.warning_label.hide()
    
    def show_selected_drive(self):
        """Display the selected drive's device path (for demonstration)."""
        current_index = self.drive_combo.currentIndex()
        
        if current_index < 0:
            QMessageBox.information(self, "No Selection", "Please select a drive first.")
            return
        
        # Retrieve the raw device ID stored in UserRole
        device_id = self.drive_combo.itemData(current_index, Qt.ItemDataRole.UserRole)
        display_name = self.drive_combo.currentText()
        
        if device_id:
            drive_type = "Physical Drive" if self.scan_mode == "physical" else "Logical Volume"
            
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle(f"Selected {drive_type} Information")
            msg.setText("Drive path ready for backend processing:")
            msg.setInformativeText(
                f"Type: {drive_type}\n"
                f"Display Name: {display_name}\n\n"
                f"Device Path: {device_id}\n\n"
                f"This path can be used with:\n"
                f"open(r'{device_id}', 'rb')"
            )
            
            if self.scan_mode == "physical":
                example_code = (
                    "Usage Example (Physical Drive):\n\n"
                    f"# Open physical drive for reading\n"
                    f"try:\n"
                    f"    with open(r'{device_id}', 'rb') as drive:\n"
                    f"        # Read first sector (512 bytes)\n"
                    f"        sector = drive.read(512)\n"
                    f"        print(f'Read {{len(sector)}} bytes')\n"
                    f"except PermissionError:\n"
                    f"    print('Admin privileges required!')\n"
                    f"except Exception as e:\n"
                    f"    print(f'Error: {{e}}')"
                )
            else:
                example_code = (
                    "Usage Example (Logical Volume):\n\n"
                    f"# Open logical volume for reading\n"
                    f"try:\n"
                    f"    with open(r'{device_id}', 'rb') as volume:\n"
                    f"        # Read boot sector (512 bytes)\n"
                    f"        boot_sector = volume.read(512)\n"
                    f"        print(f'Read {{len(boot_sector)}} bytes')\n"
                    f"except PermissionError:\n"
                    f"    print('Admin privileges required!')\n"
                    f"except Exception as e:\n"
                    f"    print(f'Error: {{e}}')"
                )
            
            msg.setDetailedText(example_code)
            msg.exec()
        else:
            QMessageBox.warning(self, "Invalid Selection", "No valid drive path available.")
    
    def get_selected_device_id(self) -> Optional[str]:
        """
        Public method to get the currently selected drive's device ID.
        This can be called by other modules in the application.
        
        Returns:
            Device ID string (e.g., '\\\\.\\PhysicalDrive1') or None if no selection.
        """
        current_index = self.drive_combo.currentIndex()
        if current_index < 0:
            return None
        return self.drive_combo.itemData(current_index, Qt.ItemDataRole.UserRole)


def main():
    """Main entry point for the application."""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = DriveSelectionWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
