"""
RecoverX - Main Application Window
===================================
Main GUI window that integrates all modules and provides real-time
progress monitoring and file extraction capabilities.

This module implements the MainWindow class which:
- Displays progress bar and activity logs (US5)
- Connects to DriveScanner thread for asynchronous scanning
- Implements extraction logic for JPEG/PNG files (US4)
- Provides thread-safe extraction with separate drive handles

Requirements:
- Python 3.10+
- PyQt6

Author: Senior Python Developer
Date: January 6, 2026
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QProgressBar, QPlainTextEdit, QLabel,
    QMessageBox, QApplication, QTabWidget
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer

from drive_selection import DriveSelectionWindow

# Import our custom modules
try:
    from drive_selection import DriveSelector
    from output_selector import OutputSelector
    from drive_scanner import DriveScanner
    from file_extractor import FileExtractor, FileTrailers
except ImportError as e:
    print(f"Warning: Could not import module: {e}")
    print("Make sure all required modules are in the same directory.")


class MainWindow(QMainWindow):
    """
    Main application window for RecoverX file recovery tool.
    
    This window integrates all components:
    - Drive selection
    - Output directory configuration
    - Scanning progress monitoring
    - Real-time file extraction
    - Activity logging
    """
    
    def __init__(self):
        super().__init__()
        
        # Window properties
        self.setWindowTitle("RecoverX - Forensic File Recovery")
        self.setMinimumSize(800, 600)
        
        # State variables
        self.selected_drive = None
        self.output_directory = None
        self.scanner_thread: Optional[DriveScanner] = None
        self.file_extractor: Optional[FileExtractor] = None
        self.is_scanning = False
        
        # Build the UI
        self._setup_ui()
        
        # Status bar
        self.statusBar().showMessage("Ready - Select drive and output directory to begin")
    
    def _setup_ui(self):
        """
        Build the main user interface using tabbed layout.
        
        Layout structure (Tabbed):
        - Tab 1: Drive Selection
        - Tab 2: Output Configuration
        - Tab 3: Scan Control & Progress
        - Tab 4: Activity Log & Results
        """
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        
        # Application title
        from PyQt6.QtGui import QFont
        title_label = QLabel("RecoverX - Forensic File Recovery")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        subtitle_label = QLabel("Digital Forensics - File Carving & Recovery Suite")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #666; font-style: italic; padding-bottom: 10px;")
        main_layout.addWidget(subtitle_label)
        
        # Create tab widget
        self.tabs = QTabWidget()
        # from PyQt6.QtWidgets import QTabWidget
        
        # === Tab 1: Drive Selection ===
        self.drive_selector = DriveSelectionWindow()
        self.drive_selector.select_button.setText("Confirm Drive Selection")
        self.drive_selector.select_button.clicked.disconnect()
        self.drive_selector.select_button.clicked.connect(self._on_drive_selected)
        self.tabs.addTab(self.drive_selector, "1. Source Drive")
        
        # === Tab 2: Output Configuration ===
        self.output_selector = OutputSelector()
        self.output_selector.output_path_confirmed.connect(self._on_output_confirmed)
        self.tabs.addTab(self.output_selector, "2. Output Destination")
        
        # === Tab 3: Scan Control & Progress ===
        scan_tab = QWidget()
        scan_layout = QVBoxLayout()
        scan_tab.setLayout(scan_layout)
        
        # Configuration summary
        scan_info = QLabel(
            "Review your configuration and start the file carving scan.\n\n"
            "Both source drive and output destination must be configured before scanning."
        )
        scan_info.setWordWrap(True)
        scan_info.setStyleSheet("padding: 10px; font-size: 10pt;")
        scan_layout.addWidget(scan_info)
        
        # Configuration summary display
        self.config_summary = QLabel("⏳ Configuration incomplete")
        self.config_summary.setWordWrap(True)
        self.config_summary.setStyleSheet(
            "padding: 10px; background-color: #f8f9fa; "
            "border: 1px solid #dee2e6; border-radius: 4px; font-size: 10pt;"
        )
        scan_layout.addWidget(self.config_summary)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("🚀 Start File Carving Scan")
        self.start_button.setEnabled(False)
        self.start_button.setMinimumHeight(50)
        self.start_button.clicked.connect(self._on_start_scan)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-weight: bold;
                font-size: 12pt;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        
        self.stop_button = QPushButton("⏹ Stop Scan")
        self.stop_button.setEnabled(False)
        self.stop_button.setMinimumHeight(50)
        self.stop_button.clicked.connect(self._on_stop_scan)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-weight: bold;
                font-size: 12pt;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        scan_layout.addLayout(button_layout)
        
        # Progress bar
        progress_label = QLabel("<b>Scan Progress</b>")
        scan_layout.addWidget(progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p% - Ready")
        self.progress_bar.setMinimumHeight(30)
        scan_layout.addWidget(self.progress_bar)
        
        # Statistics display
        self.stats_label = QLabel("Files Recovered: 0 | Bytes Recovered: 0 | Partial Files: 0")
        self.stats_label.setStyleSheet(
            "padding: 8px; background-color: #e9ecef; "
            "border: 1px solid #dee2e6; border-radius: 4px; font-weight: bold;"
        )
        scan_layout.addWidget(self.stats_label)
        
        scan_layout.addStretch()
        
        self.tabs.addTab(scan_tab, "3. Scan & Progress")
        
        # === Tab 4: Activity Log & Results ===
        log_tab = QWidget()
        log_layout = QVBoxLayout()
        log_tab.setLayout(log_layout)
        
        log_label = QLabel("<b>Activity Log</b>")
        log_layout.addWidget(log_label)
        
        self.activity_log = QPlainTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMaximumBlockCount(1000)  # Limit to 1000 lines
        self.activity_log.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10pt;
                border: 1px solid #3c3c3c;
                border-radius: 4px;
                padding: 5px;
            }
        """)
        log_layout.addWidget(self.activity_log)
        
        self.tabs.addTab(log_tab, "4. Activity Log")
        
        # Add tabs to main layout
        main_layout.addWidget(self.tabs)
        
        # Add initial log message
        self._log_message("Application started. Ready to begin recovery.", "INFO")
        self._log_message("Please configure source drive (Tab 1) and output directory (Tab 2)", "INFO")
    
    def _log_message(self, message: str, level: str = "INFO"):
        """
        Add a timestamped message to the activity log.
        
        Args:
            message: The message to log
            level: Log level (INFO, SUCCESS, WARNING, ERROR)
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # Color coding based on level
        color_map = {
            "INFO": "#61afef",      # Blue
            "SUCCESS": "#98c379",   # Green
            "WARNING": "#e5c07b",   # Yellow
            "ERROR": "#e06c75"      # Red
        }
        
        color = color_map.get(level, "#d4d4d4")
        
        # Format the log entry
        log_entry = f'<span style="color: #6c757d;">[{timestamp}]</span> ' \
                   f'<span style="color: {color};">[{level}]</span> ' \
                   f'<span style="color: #d4d4d4;">{message}</span>'
        
        self.activity_log.appendHtml(log_entry)
        
        # Auto-scroll to bottom
        scrollbar = self.activity_log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    @pyqtSlot()
    def _on_drive_selected(self):
        """
        Handle drive selection event from the drive selector tab.
        """
        # Get the selected drive from the drive selector
        device_id = self.drive_selector.get_selected_device_id()
        if device_id:
            self.selected_drive = device_id
            self._log_message(f"Drive selected: {device_id}", "SUCCESS")
            
            # Set source drive in output selector for validation
            self.output_selector.set_source_drive(device_id)
            
            # Update configuration summary
            self._update_config_summary()
            
            # Show success message
            QMessageBox.information(
                self,
                "Drive Selected",
                f"Source drive configured:\n{device_id}\n\n"
                "Now go to the 'Output Destination' tab (Tab 2) to configure output."
            )
            
            # Automatically switch to output tab
            self.tabs.setCurrentIndex(1)
        else:
            QMessageBox.warning(
                self,
                "No Selection",
                "Please select a drive from the list first."
            )
    
    @pyqtSlot(str)
    def _on_output_confirmed(self, output_path: str):
        """
        Handle output directory confirmation event.
        
        Args:
            output_path: Path to the output directory
        """
        self.output_directory = output_path
        self._log_message(f"Output directory: {output_path}", "SUCCESS")
        
        # Initialize the file extractor
        self.file_extractor = FileExtractor(output_path)
        
        # Update configuration summary
        self._update_config_summary()
        
        # Show success message if drive is also selected
        if self.selected_drive:
            reply = QMessageBox.question(
                self,
                "Ready to Scan",
                f"Configuration complete!\n\n"
                f"Source Drive: {self.selected_drive}\n"
                f"Output Directory: {output_path}\n\n"
                f"Go to 'Scan & Progress' tab (Tab 3) to start scanning?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.tabs.setCurrentIndex(2)
    
    def _update_config_summary(self):
        """
        Update the configuration summary in the Scan Control tab.
        
        Displays current configuration status and enables/disables the start button.
        """
        summary_text = "<b>Configuration Summary:</b><br><br>"
        
        if self.selected_drive:
            summary_text += f"✓ <b>Source Drive:</b> {self.selected_drive}<br>"
        else:
            summary_text += "❌ <b>Source Drive:</b> Not selected<br>"
        
        if self.output_directory:
            summary_text += f"✓ <b>Output Directory:</b> {self.output_directory}<br>"
        else:
            summary_text += "❌ <b>Output Directory:</b> Not configured<br>"
        
        if self.selected_drive and self.output_directory:
            summary_text += "<br>✅ <b>Ready to start scan!</b>"
            self.start_button.setEnabled(True)
            self.config_summary.setStyleSheet(
                "padding: 10px; background-color: #d4edda; color: #155724; "
                "border: 1px solid #28a745; border-radius: 4px; font-size: 10pt;"
            )
        else:
            summary_text += "<br>⏳ <b>Complete all configuration steps</b>"
            self.start_button.setEnabled(False)
            self.config_summary.setStyleSheet(
                "padding: 10px; background-color: #f8f9fa; "
                "border: 1px solid #dee2e6; border-radius: 4px; font-size: 10pt;"
            )
        
        self.config_summary.setText(summary_text)
    
    @pyqtSlot()
    def _on_start_scan(self):
        """
        Start the scanning process.
        
        Creates and starts the DriveScanner thread, connects signals,
        and updates UI state. Disables configuration tabs during scanning.
        """
        if not self.selected_drive or not self.output_directory:
            QMessageBox.warning(
                self,
                "Configuration Required",
                "Please select both a drive and output directory."
            )
            return
        
        # Switch to activity log tab
        self.tabs.setCurrentIndex(3)
        
        # Reset progress bar
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p% - Initializing...")
        
        # Reset statistics
        self.stats_label.setText("Files Recovered: 0 | Bytes Recovered: 0 | Partial Files: 0")
        
        # Log scan start
        self._log_message("=" * 60, "INFO")
        self._log_message(f"Starting scan of {self.selected_drive}", "INFO")
        self._log_message(f"Output directory: {self.output_directory}", "INFO")
        
        # Create scanner thread
        self.scanner_thread = DriveScanner(self.selected_drive)
        
        # Connect signals to slots
        self.scanner_thread.progress_update.connect(self._on_progress_update)
        self.scanner_thread.signature_found.connect(self.start_extraction)
        self.scanner_thread.scan_finished.connect(self._on_scan_complete)
        self.scanner_thread.error_occurred.connect(self._on_scan_error)
        
        # Update UI state - disable configuration tabs during scanning
        self.is_scanning = True
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        
        # Disable configuration tabs
        self.tabs.setTabEnabled(0, False)  # Drive selection
        self.tabs.setTabEnabled(1, False)  # Output configuration
        
        # Start the thread
        self.scanner_thread.start()
        
        self.statusBar().showMessage("Scanning in progress...")
        self._log_message("Scanner thread started", "SUCCESS")
    
    @pyqtSlot()
    def _on_stop_scan(self):
        """
        Stop the scanning process.
        
        Requests the scanner thread to stop gracefully and waits
        for it to finish.
        """
        if self.scanner_thread and self.scanner_thread.isRunning():
            self._log_message("Stop requested - waiting for scanner to finish...", "WARNING")
            self.scanner_thread.stop()
            
            # Wait for thread to finish (with timeout)
            if self.scanner_thread.wait(5000):  # 5 second timeout
                self._log_message("Scanner stopped successfully", "INFO")
            else:
                self._log_message("Scanner did not stop cleanly", "WARNING")
            
            self._reset_ui_state()
    
    @pyqtSlot(int)
    def _on_progress_update(self, progress: int):
        """
        Update the progress bar with the current scan progress.
        
        Args:
            progress: Progress percentage (0-100)
        """
        self.progress_bar.setValue(progress)
        self.progress_bar.setFormat(f"%p% - Scanning... ({progress}%)")
        
        # Update statistics display
        if self.file_extractor:
            stats = self.file_extractor.get_statistics()
            self.stats_label.setText(
                f"Files Recovered: {stats['files_recovered']} | "
                f"Bytes Recovered: {stats['bytes_recovered']:,} | "
                f"Partial Files: {stats['partial_files']}"
            )
    
    @pyqtSlot(int, str)
    def start_extraction(self, start_offset: int, file_type: str):
        """
        Extract a file from the drive at the given offset (US4).
        
        This slot is triggered by the scanner thread when a file signature
        is found. It performs extraction in the main thread using a separate
        drive handle for thread safety.
        
        Implementation focuses on JPEG and PNG files with proper trailer
        detection:
        - JPEG: Looks for b'\\xFF\\xD9' trailer
        - PNG: Looks for b'\\x49\\x45\\x4E\\x44\\xAE\\x42\\x60\\x82' trailer
        
        Args:
            start_offset: Byte offset where the file header was found
            file_type: Type of file detected (e.g., 'JPEG', 'PNG')
        """
        if not self.file_extractor:
            self._log_message(
                f"Cannot extract {file_type} - extractor not initialized",
                "ERROR"
            )
            return
        
        # Log extraction attempt
        self._log_message(
            f"Found {file_type} signature at offset {start_offset} - extracting...",
            "INFO"
        )
        
        # Thread Safety: Open a fresh handle for extraction
        # This prevents conflicts with the scanner thread's handle
        try:
            with open(self.selected_drive, 'rb') as drive_handle:
                # Windows requires seeking in multiples of sector size (512 bytes)
                # Calculate aligned offset and read offset within sector
                SECTOR_SIZE = 512
                aligned_offset = (start_offset // SECTOR_SIZE) * SECTOR_SIZE
                offset_in_sector = start_offset - aligned_offset
                
                # Seek to the aligned offset
                drive_handle.seek(aligned_offset)
                
                # Read the first sector to get to our actual offset
                if offset_in_sector > 0:
                    initial_read = drive_handle.read(offset_in_sector)
                    if len(initial_read) < offset_in_sector:
                        self._log_message(
                            f"Failed to read to offset {start_offset}",
                            "ERROR"
                        )
                        return

                # Get the trailer for this file type
                trailer = FileTrailers.get_trailer(file_type)
                
                if not trailer:
                    self._log_message(
                        f"No trailer defined for {file_type} - using default extraction",
                        "WARNING"
                    )
                
                # Read and extract the file
                max_size_mb = 10  # Safety limit
                max_bytes = max_size_mb * 1024 * 1024
                chunk_size = 4096
                
                file_buffer = bytearray()
                bytes_read = 0
                trailer_found = False
                
                # Read loop
                while bytes_read < max_bytes:
                    chunk = drive_handle.read(chunk_size)
                    
                    if not chunk:
                        # End of drive
                        break
                    
                    file_buffer.extend(chunk)
                    bytes_read += len(chunk)
                    
                    # Search for trailer
                    if trailer:
                        trailer_pos = file_buffer.find(trailer)
                        
                        if trailer_pos != -1:
                            # Trailer found! Truncate to end at trailer
                            end_pos = trailer_pos + len(trailer)
                            file_buffer = file_buffer[:end_pos]
                            trailer_found = True
                            break
                
                # Determine if partial
                is_partial = not trailer_found and trailer is not None
                
                # Generate unique filename
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                ext = file_type.lower()
                if ext == 'jpeg':
                    ext = 'jpg'
                
                partial_suffix = '_partial' if is_partial else ''
                filename = f"recovered_{start_offset:010d}_{timestamp}{partial_suffix}.{ext}"
                
                output_path = Path(self.output_directory) / filename
                
                # Ensure unique filename
                counter = 1
                while output_path.exists():
                    filename = f"recovered_{start_offset:010d}_{timestamp}{partial_suffix}_{counter}.{ext}"
                    output_path = Path(self.output_directory) / filename
                    counter += 1
                
                # Save the file
                with open(output_path, 'wb') as out_file:
                    out_file.write(file_buffer)
                
                # Update extractor statistics
                self.file_extractor.files_recovered += 1
                self.file_extractor.bytes_recovered += len(file_buffer)
                if is_partial:
                    self.file_extractor.partial_files += 1
                
                # Log success
                file_size_kb = len(file_buffer) / 1024
                status = "PARTIAL" if is_partial else "COMPLETE"
                
                self._log_message(
                    f"SUCCESS: Recovered {file_type} ({status}) at offset {start_offset} "
                    f"({file_size_kb:.2f} KB) -> {filename}",
                    "SUCCESS"
                )
                
                # Update status bar
                stats = self.file_extractor.get_statistics()
                self.statusBar().showMessage(
                    f"Scanning... | Files recovered: {stats['files_recovered']} | "
                    f"Bytes: {stats['bytes_recovered']:,}"
                )
        
        except PermissionError:
            self._log_message(
                f"Permission denied - cannot open {self.selected_drive}",
                "ERROR"
            )
        except OSError as e:
            self._log_message(
                f"Error extracting {file_type} at offset {start_offset}: {e}",
                "ERROR"
            )
        except Exception as e:
            self._log_message(
                f"Unexpected error during extraction: {e}",
                "ERROR"
            )
    
    @pyqtSlot()
    def _on_scan_complete(self):
        """
        Handle scan completion.
        
        Updates UI, displays statistics, and re-enables controls.
        """
        self._log_message("=" * 60, "INFO")
        self._log_message("Scan Complete", "SUCCESS")
        
        # Display statistics
        if self.file_extractor:
            stats = self.file_extractor.get_statistics()
            self._log_message(
                f"Files recovered: {stats['files_recovered']}",
                "INFO"
            )
            self._log_message(
                f"Total bytes: {stats['bytes_recovered']:,}",
                "INFO"
            )
            self._log_message(
                f"Partial files: {stats['partial_files']}",
                "INFO"
            )
            self._log_message(
                f"Output directory: {stats['output_directory']}",
                "INFO"
            )
        
        self._log_message("=" * 60, "INFO")
        
        # Update progress bar
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("100% - Complete")
        
        # Reset UI state
        self._reset_ui_state()
        
        # Show completion message
        QMessageBox.information(
            self,
            "Scan Complete",
            f"Scanning completed successfully!\n\n"
            f"Files recovered: {stats['files_recovered']}\n"
            f"Output directory: {stats['output_directory']}"
        )
    
    @pyqtSlot(str)
    def _on_scan_error(self, error_message: str):
        """
        Handle scanner errors.
        
        Args:
            error_message: Error description from the scanner
        """
        self._log_message(f"SCANNER ERROR: {error_message}", "ERROR")
        
        # Reset UI
        self._reset_ui_state()
        
        # Show error dialog
        QMessageBox.critical(
            self,
            "Scan Error",
            f"An error occurred during scanning:\n\n{error_message}"
        )
    
    def _reset_ui_state(self):
        """
        Reset UI to ready state after scan completion or error.
        
        Re-enables configuration tabs and resets button states.
        """
        self.is_scanning = False
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        
        # Re-enable configuration tabs
        self.tabs.setTabEnabled(0, True)  # Drive selection
        self.tabs.setTabEnabled(1, True)  # Output configuration
        
        self.statusBar().showMessage("Ready")
    
    def closeEvent(self, event):
        """
        Handle window close event.
        
        Ensures the scanner thread is stopped before closing.
        """
        if self.scanner_thread and self.scanner_thread.isRunning():
            reply = QMessageBox.question(
                self,
                "Scan in Progress",
                "A scan is currently running. Do you want to stop it and exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.scanner_thread.stop()
                self.scanner_thread.wait(5000)
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


# Mock DriveScanner for demonstration purposes
# (Remove this if the actual DriveScanner is imported successfully)
# if not 'DriveScanner' in dir():
#     from PyQt6.QtCore import QThread, pyqtSignal
    
#     class DriveScanner(QThread):
#         """
#         Mock DriveScanner for demonstration.
        
#         Simulates scanning with progress updates and signature detection.
#         """
#         progress_update = pyqtSignal(int)
#         signature_found = pyqtSignal(int, str)
#         scan_complete = pyqtSignal()
#         error_occurred = pyqtSignal(str)
        
#         def __init__(self, drive_path: str):
#             super().__init__()
#             self.drive_path = drive_path
#             self._stop_requested = False
        
#         def stop(self):
#             self._stop_requested = True
        
#         def run(self):
#             """Simulate scanning process."""
#             import time
            
#             # Simulate finding some files
#             mock_findings = [
#                 (1000, 'JPEG'),
#                 (5000, 'PNG'),
#                 (10000, 'JPEG'),
#                 (15000, 'PDF'),
#             ]
            
#             for i in range(100):
#                 if self._stop_requested:
#                     return
                
#                 # Update progress
#                 self.progress_update.emit(i + 1)
                
#                 # Emit mock findings at certain progress points
#                 if i in [25, 50, 75, 90]:
#                     idx = i // 25
#                     if idx < len(mock_findings):
#                         offset, ftype = mock_findings[idx]
#                         self.signature_found.emit(offset, ftype)
                
#                 time.sleep(0.05)  # Simulate work
            
#             self.scan_complete.emit()


def main():
    """
    Main entry point for the application.
    """
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Start event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
