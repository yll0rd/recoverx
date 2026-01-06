"""
RecoverX - Output Configuration Module
======================================
A PyQt6-based widget for selecting and validating the output destination
for recovered files with forensic safety checks.

Requirements:
- Python 3.10+
- PyQt6
- pathlib

Author: Senior Python Developer
Date: January 6, 2026
"""

import sys
import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QMessageBox, QGroupBox, QFileDialog
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont


class OutputSelector(QWidget):
    """
    Widget for selecting and validating output directory for file recovery.
    
    Features:
    - Directory selection with browse dialog
    - Write-block safety checks (prevent overwriting evidence)
    - Write permission validation
    - Forensic-grade path validation
    
    Signals:
        output_path_confirmed(str): Emitted when a valid output path is confirmed
    """
    
    # Signal emitted when output path passes all validation checks
    output_path_confirmed = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_path: Optional[str] = None
        self.source_drive: Optional[str] = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface."""
        # Main layout
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)
        
        # Title label
        title_label = QLabel("Output Configuration")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        main_layout.addWidget(title_label)
        
        # Output path group
        output_group = QGroupBox("Destination Folder")
        output_layout = QVBoxLayout()
        output_group.setLayout(output_layout)
        
        # Path selection layout (horizontal)
        path_layout = QHBoxLayout()
        
        # Path display (read-only)
        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        self.path_edit.setPlaceholderText("No output folder selected...")
        self.path_edit.setMinimumHeight(30)
        path_layout.addWidget(self.path_edit)
        
        # Browse button
        self.browse_button = QPushButton("Browse...")
        self.browse_button.setMinimumHeight(30)
        self.browse_button.setMinimumWidth(100)
        self.browse_button.clicked.connect(self.browse_folder)
        path_layout.addWidget(self.browse_button)
        
        output_layout.addLayout(path_layout)
        
        # Status label
        self.status_label = QLabel("Please select an output folder for recovered files.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #555; padding: 5px;")
        output_layout.addWidget(self.status_label)
        
        # Validation info label
        self.validation_label = QLabel()
        self.validation_label.setWordWrap(True)
        self.validation_label.setStyleSheet(
            "padding: 8px; border-radius: 4px; font-weight: bold;"
        )
        self.validation_label.hide()
        output_layout.addWidget(self.validation_label)
        
        main_layout.addWidget(output_group)
        
        # Confirm button
        self.confirm_button = QPushButton("Confirm Output Path")
        self.confirm_button.setMinimumHeight(35)
        self.confirm_button.setEnabled(False)
        self.confirm_button.clicked.connect(self.confirm_output_path)
        main_layout.addWidget(self.confirm_button)
        
        # Safety information
        info_label = QLabel(
            "ℹ️ Safety Note: The output folder will be validated to ensure you are not "
            "overwriting evidence on the source drive."
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet(
            "color: #0066cc; padding: 8px; background-color: #e6f2ff; "
            "border: 1px solid #0066cc; border-radius: 4px;"
        )
        main_layout.addWidget(info_label)
        
        main_layout.addStretch()
    
    def set_source_drive(self, source_drive_identifier: str):
        """
        Set the source drive being scanned. This is required for validation.
        
        Args:
            source_drive_identifier: Drive path (e.g., '\\.\E:' or '\\.\PhysicalDrive1')
        """
        self.source_drive = source_drive_identifier
        self.status_label.setText(
            f"Source drive set to: {source_drive_identifier}\n"
            "Please select an output folder."
        )
    
    def browse_folder(self):
        """Open folder browser dialog for selecting output directory."""
        # Get starting directory (use Documents or last selected path)
        start_dir = str(Path.home() / "Documents")
        if self.selected_path and os.path.exists(self.selected_path):
            start_dir = self.selected_path
        
        # Open directory selection dialog
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder for Recovered Files",
            start_dir,
            QFileDialog.Option.ShowDirsOnly
        )
        
        if folder_path:
            self.selected_path = folder_path
            self.path_edit.setText(folder_path)
            self.confirm_button.setEnabled(True)
            self.status_label.setText(
                f"Selected: {folder_path}\n"
                "Click 'Confirm Output Path' to validate."
            )
            self.validation_label.hide()
    
    def confirm_output_path(self):
        """
        Confirm and validate the selected output path.
        Performs all safety checks before emitting the confirmation signal.
        """
        if not self.selected_path:
            QMessageBox.warning(
                self,
                "No Path Selected",
                "Please select an output folder first."
            )
            return
        
        if not self.source_drive:
            QMessageBox.warning(
                self,
                "No Source Drive",
                "Source drive must be set before validating output path.\n\n"
                "Please select a source drive first."
            )
            return
        
        # Perform validation
        is_valid, error_message = self.validate_paths(
            self.source_drive,
            self.selected_path
        )
        
        if is_valid:
            # Show success message
            self.validation_label.setText("✓ Output path validated successfully!")
            self.validation_label.setStyleSheet(
                "color: green; padding: 8px; background-color: #d4edda; "
                "border: 1px solid #28a745; border-radius: 4px; font-weight: bold;"
            )
            self.validation_label.show()
            
            # Emit signal with confirmed path
            self.output_path_confirmed.emit(self.selected_path)
            
            # Show confirmation dialog
            QMessageBox.information(
                self,
                "Path Confirmed",
                f"Output path has been validated and confirmed:\n\n{self.selected_path}\n\n"
                "The application is ready to start scanning."
            )
        else:
            # Show error message
            self.validation_label.setText(f"✗ Validation Failed: {error_message}")
            self.validation_label.setStyleSheet(
                "color: #721c24; padding: 8px; background-color: #f8d7da; "
                "border: 1px solid #dc3545; border-radius: 4px; font-weight: bold;"
            )
            self.validation_label.show()
    
    def validate_paths(self, source_drive_identifier: str, output_path: str) -> Tuple[bool, str]:
        """
        Validate that the output path is safe and writable.
        
        This method implements forensic safety checks to prevent overwriting
        evidence on the source drive.
        
        Args:
            source_drive_identifier: Source drive path (e.g., '\\.\E:' or '\\.\PhysicalDrive1')
            output_path: Proposed output directory path
        
        Returns:
            Tuple of (is_valid: bool, error_message: str)
            - If valid: (True, "")
            - If invalid: (False, "Error description")
        """
        # Check 1: Verify output path exists
        if not os.path.exists(output_path):
            return False, "Output directory does not exist."
        
        # Check 2: Verify it's actually a directory
        if not os.path.isdir(output_path):
            return False, "Output path is not a directory."
        
        # Check 3: Write permission check
        is_writable, write_error = self._check_write_permission(output_path)
        if not is_writable:
            return False, write_error
        
        # Check 4: Write-block check (prevent overwriting evidence)
        is_safe, safety_error = self._check_write_block(
            source_drive_identifier,
            output_path
        )
        if not is_safe:
            return False, safety_error
        
        # All checks passed
        return True, ""
    
    def _check_write_permission(self, output_path: str) -> Tuple[bool, str]:
        """
        Check if the output directory is writable by the application.
        
        Args:
            output_path: Directory path to check
        
        Returns:
            Tuple of (is_writable: bool, error_message: str)
        """
        try:
            # Try to create a temporary file in the directory
            test_file = Path(output_path) / ".recoverx_write_test.tmp"
            
            # Write test
            test_file.write_text("write test")
            
            # Read test
            content = test_file.read_text()
            
            # Clean up
            test_file.unlink()
            
            if content != "write test":
                return False, "Write permission check failed (content mismatch)."
            
            return True, ""
            
        except PermissionError:
            return False, "Permission denied: Cannot write to this directory."
        except OSError as e:
            return False, f"OS Error: {str(e)}"
        except Exception as e:
            return False, f"Unexpected error during write test: {str(e)}"
    
    def _check_write_block(self, source_drive_identifier: str, 
                          output_path: str) -> Tuple[bool, str]:
        """
        Forensic safety check: Prevent writing recovered files to the evidence drive.
        
        This is critical to maintain evidence integrity and prevent data loss.
        
        Args:
            source_drive_identifier: Source drive being scanned
            output_path: Proposed output directory
        
        Returns:
            Tuple of (is_safe: bool, error_message: str)
        """
        # Normalize the source identifier
        source = source_drive_identifier.upper().strip()
        
        # Check if source is a logical volume (e.g., \\.\E:)
        if source.startswith("\\\\.\\") and ":" in source:
            return self._validate_logical_source(source, output_path)
        
        # Check if source is a physical drive (e.g., \\.\PhysicalDrive1)
        elif "PHYSICALDRIVE" in source:
            return self._validate_physical_source(source, output_path)
        
        else:
            # Unknown format - be conservative
            return False, "Unknown source drive format. Cannot validate safety."
    
    def _validate_logical_source(self, source_drive_identifier: str,
                                 output_path: str) -> Tuple[bool, str]:
        """
        Validate output path for logical volume sources.
        
        Extracts the drive letter and ensures output is not on the same drive.
        
        Args:
            source_drive_identifier: Logical volume path (e.g., '\\.\E:')
            output_path: Output directory path
        
        Returns:
            Tuple of (is_safe: bool, error_message: str)
        """
        try:
            # Extract drive letter from source (e.g., \\.\E: -> E:)
            # Format: \\.\X: where X is the drive letter
            parts = source_drive_identifier.split("\\")
            drive_part = parts[-1]  # Get the last part (e.g., "E:")
            
            if not drive_part or ":" not in drive_part:
                return False, "Could not extract drive letter from source."
            
            source_letter = drive_part[0].upper()  # Extract 'E' from 'E:'
            
            # Get the drive letter from output path
            output_path_obj = Path(output_path).resolve()
            output_drive = str(output_path_obj.drive).replace(":", "").upper()
            
            if not output_drive:
                return False, "Could not determine output drive letter."
            
            # Compare drive letters
            if source_letter == output_drive:
                # CRITICAL ERROR: Writing to evidence drive!
                QMessageBox.critical(
                    self,
                    "Forensic Safety Violation",
                    f"❌ CRITICAL ERROR ❌\n\n"
                    f"You cannot save recovered files to the same drive you are scanning!\n\n"
                    f"Source Drive: {source_drive_identifier} (Drive {source_letter}:)\n"
                    f"Output Path: {output_path} (Drive {output_drive}:)\n\n"
                    f"This would overwrite evidence and compromise the investigation.\n\n"
                    f"Please select an output folder on a different drive."
                )
                return False, f"Output drive ({output_drive}:) matches source drive ({source_letter}:)"
            
            # Safe: Different drives
            return True, ""
            
        except Exception as e:
            return False, f"Error during logical source validation: {str(e)}"
    
    def _validate_physical_source(self, source_drive_identifier: str,
                                  output_path: str) -> Tuple[bool, str]:
        """
        Validate output path for physical drive sources.
        
        Since mapping physical drives to logical volumes is complex, we prompt
        the user to manually confirm they are not saving to the evidence drive.
        
        Args:
            source_drive_identifier: Physical drive path (e.g., '\\.\PhysicalDrive1')
            output_path: Output directory path
        
        Returns:
            Tuple of (is_safe: bool, error_message: str)
        """
        try:
            # Get output drive letter
            output_path_obj = Path(output_path).resolve()
            output_drive = str(output_path_obj.drive)
            
            # Show warning dialog asking user to confirm
            reply = QMessageBox.warning(
                self,
                "Physical Drive Safety Check",
                f"⚠️ IMPORTANT SAFETY CHECK ⚠️\n\n"
                f"You are scanning a physical drive:\n"
                f"  Source: {source_drive_identifier}\n\n"
                f"You have selected output folder:\n"
                f"  Output: {output_path}\n"
                f"  Drive: {output_drive}\n\n"
                f"Due to the complexity of mapping physical drives to partitions, "
                f"YOU must manually verify that the output location is NOT on the "
                f"same physical disk being scanned.\n\n"
                f"Saving to the evidence drive would overwrite data and destroy evidence!\n\n"
                f"Are you CERTAIN the output drive is a DIFFERENT physical disk?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No  # Default to No for safety
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # User confirmed it's safe
                return True, ""
            else:
                # User declined or unsure
                return False, "User did not confirm output drive safety."
                
        except Exception as e:
            return False, f"Error during physical source validation: {str(e)}"
    
    def get_output_path(self) -> Optional[str]:
        """
        Get the currently selected output path.
        
        Returns:
            Output path string or None if not selected
        """
        return self.selected_path
    
    def clear_selection(self):
        """Clear the current output path selection."""
        self.selected_path = None
        self.path_edit.clear()
        self.confirm_button.setEnabled(False)
        self.validation_label.hide()
        self.status_label.setText("Please select an output folder for recovered files.")


# Standalone test application
class OutputSelectorTestWindow(QWidget):
    """Test window for OutputSelector widget."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        """Initialize test window UI."""
        self.setWindowTitle("RecoverX - Output Selector Test")
        self.setMinimumWidth(700)
        self.setMinimumHeight(400)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Title
        title = QLabel("Output Selector Test Application")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Test source drive selector
        test_group = QGroupBox("Test Configuration")
        test_layout = QVBoxLayout()
        test_group.setLayout(test_layout)
        
        # Source drive simulation
        source_layout = QHBoxLayout()
        source_label = QLabel("Simulate Source Drive:")
        self.source_edit = QLineEdit()
        self.source_edit.setPlaceholderText("e.g., \\\\.\\E: or \\\\.\\PhysicalDrive1")
        set_source_btn = QPushButton("Set Source")
        set_source_btn.clicked.connect(self.set_test_source)
        
        source_layout.addWidget(source_label)
        source_layout.addWidget(self.source_edit)
        source_layout.addWidget(set_source_btn)
        test_layout.addLayout(source_layout)
        
        # Quick test buttons
        quick_test_layout = QHBoxLayout()
        quick_test_layout.addWidget(QLabel("Quick Test:"))
        
        test_c_btn = QPushButton("C: Drive")
        test_c_btn.clicked.connect(lambda: self.source_edit.setText("\\\\.\\C:"))
        quick_test_layout.addWidget(test_c_btn)
        
        test_e_btn = QPushButton("E: Drive")
        test_e_btn.clicked.connect(lambda: self.source_edit.setText("\\\\.\\E:"))
        quick_test_layout.addWidget(test_e_btn)
        
        test_phys_btn = QPushButton("PhysicalDrive1")
        test_phys_btn.clicked.connect(lambda: self.source_edit.setText("\\\\.\\PhysicalDrive1"))
        quick_test_layout.addWidget(test_phys_btn)
        
        test_layout.addLayout(quick_test_layout)
        
        layout.addWidget(test_group)
        
        # Output selector widget
        self.output_selector = OutputSelector()
        self.output_selector.output_path_confirmed.connect(self.on_path_confirmed)
        layout.addWidget(self.output_selector)
        
        # Status display
        self.result_label = QLabel("Waiting for output path confirmation...")
        self.result_label.setWordWrap(True)
        self.result_label.setStyleSheet(
            "padding: 10px; background-color: #f8f9fa; "
            "border: 1px solid #dee2e6; border-radius: 4px;"
        )
        layout.addWidget(self.result_label)
        
        layout.addStretch()
    
    def set_test_source(self):
        """Set the test source drive."""
        source = self.source_edit.text().strip()
        if source:
            self.output_selector.set_source_drive(source)
            self.result_label.setText(f"Source drive set to: {source}\nNow select an output folder.")
        else:
            QMessageBox.warning(self, "Invalid Input", "Please enter a source drive identifier.")
    
    def on_path_confirmed(self, path: str):
        """Handle output path confirmation signal."""
        self.result_label.setText(
            f"✓ OUTPUT PATH CONFIRMED!\n\n"
            f"Path: {path}\n\n"
            f"This signal would enable the 'Start Scan' button in the main application."
        )
        self.result_label.setStyleSheet(
            "padding: 10px; background-color: #d4edda; color: #155724; "
            "border: 1px solid #28a745; border-radius: 4px; font-weight: bold;"
        )


def main():
    """Main entry point for standalone testing."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = OutputSelectorTestWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
