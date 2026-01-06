"""
RecoverX - Drive Scanning Engine
=================================
A PyQt6 QThread-based background scanner for detecting file signatures
in raw disk streams.

This module implements low-level I/O operations with efficient chunked
reading and overlap handling to ensure no file signatures are missed
at chunk boundaries.

Requirements:
- Python 3.10+
- PyQt6

Author: Senior Python Developer
Date: January 6, 2026
"""

import sys
from typing import Dict, List, Tuple, Optional
from PyQt6.QtCore import QThread, pyqtSignal


class FileSignature:
    """
    File signature database for common file types.
    
    Each signature contains:
    - name: File type identifier
    - header: Byte sequence to search for
    - extension: File extension for recovered files
    """
    
    # Common file signatures (magic numbers)
    SIGNATURES = {
        'JPEG': {
            'header': b'\xFF\xD8\xFF',
            'extension': '.jpg',
            'description': 'JPEG Image'
        },
        'PNG': {
            'header': b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A',
            'extension': '.png',
            'description': 'PNG Image'
        },
        'PDF': {
            'header': b'\x25\x50\x44\x46',  # %PDF
            'extension': '.pdf',
            'description': 'PDF Document'
        },
        'ZIP': {
            'header': b'\x50\x4B\x03\x04',
            'extension': '.zip',
            'description': 'ZIP Archive'
        },
        'GIF': {
            'header': b'\x47\x49\x46\x38',  # GIF8
            'extension': '.gif',
            'description': 'GIF Image'
        },
        'MP3': {
            'header': b'\xFF\xFB',
            'extension': '.mp3',
            'description': 'MP3 Audio'
        },
        'MP4': {
            'header': b'\x00\x00\x00\x18\x66\x74\x79\x70',
            'extension': '.mp4',
            'description': 'MP4 Video'
        },
        'DOC': {
            'header': b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1',
            'extension': '.doc',
            'description': 'Microsoft Office Document'
        },
        'DOCX': {
            'header': b'\x50\x4B\x03\x04\x14\x00\x06\x00',
            'extension': '.docx',
            'description': 'Microsoft Word Document'
        },
        'EXE': {
            'header': b'\x4D\x5A\x90\x00',  # MZ
            'extension': '.exe',
            'description': 'Windows Executable'
        }
    }
    
    @classmethod
    def get_all_signatures(cls) -> Dict[str, bytes]:
        """
        Get all file signatures as a dict of name -> header bytes.
        
        Returns:
            Dictionary mapping file type names to their byte signatures
        """
        return {name: sig['header'] for name, sig in cls.SIGNATURES.items()}
    
    @classmethod
    def get_signature_info(cls, name: str) -> Optional[dict]:
        """
        Get detailed information about a signature.
        
        Args:
            name: File type name (e.g., 'JPEG')
        
        Returns:
            Dictionary with signature details or None if not found
        """
        return cls.SIGNATURES.get(name)


class DriveScanner(QThread):
    """
    Background thread for scanning raw disk drives for file signatures.
    
    This class implements an efficient chunked reading strategy with overlap
    handling to ensure file signatures split across chunk boundaries are detected.
    
    Key Features:
    - Chunked reading for memory efficiency
    - Sliding window overlap to catch split signatures
    - Multiple file signature detection
    - Progress reporting for UI updates
    - Clean cancellation support
    
    Signals:
        progress_update(int): Bytes processed so far
        signature_found(int, str): Absolute offset and file type when signature detected
        scan_finished(): Emitted when scan completes or is cancelled
        error_occurred(str): Emitted on I/O or permission errors
    """
    
    # PyQt Signals for communication with UI thread
    progress_update = pyqtSignal(int)  # Bytes processed
    signature_found = pyqtSignal(int, str)  # Offset, file type
    scan_finished = pyqtSignal()  # Scan complete
    error_occurred = pyqtSignal(str)  # Error message
    
    def __init__(self, drive_path: str, buffer_size: int = 1024 * 1024):
        """
        Initialize the drive scanner.
        
        Args:
            drive_path: Raw drive path (e.g., r'\\.\PhysicalDrive1' or r'\\.\E:')
            buffer_size: Chunk size in bytes for reading (default: 1MB)
        """
        super().__init__()
        
        self.drive_path = drive_path
        self.buffer_size = buffer_size
        
        # Control flag for clean cancellation
        self._running = False
        
        # Overlap size: keep last N bytes from previous chunk
        # This prevents missing signatures split across chunk boundaries
        self.overlap_size = 100  # Bytes to overlap between chunks
        
        # File signatures to search for
        self.signatures = FileSignature.get_all_signatures()
        
        # Statistics
        self.total_bytes_read = 0
        self.signatures_found_count = 0
    
    def run(self):
        """
        Main scanning thread execution.
        
        This method runs in a separate thread and performs the actual disk scanning.
        
        Algorithm:
        1. Open drive in binary read mode
        2. Read chunks of data (buffer_size bytes)
        3. Search each chunk for file signatures
        4. Handle overlap between chunks (sliding window)
        5. Calculate absolute offsets for found signatures
        6. Emit signals for progress and findings
        7. Handle errors gracefully
        """
        self._running = True
        self.total_bytes_read = 0
        self.signatures_found_count = 0
        
        # Previous chunk's tail for overlap handling
        overlap_buffer = b''
        
        try:
            # Open the drive for raw binary reading
            # This requires Administrator privileges on Windows
            with open(self.drive_path, 'rb') as drive:
                
                # Main scanning loop
                while self._running:
                    # Read next chunk from drive
                    chunk = drive.read(self.buffer_size)
                    
                    # Check if end of drive reached
                    if not chunk:
                        break
                    
                    # Combine overlap from previous chunk with current chunk
                    # This creates a "sliding window" that catches signatures
                    # that may be split between two chunks
                    #
                    # Example:
                    # Chunk A: [...data... 0xFF 0xD8]  <- Last 2 bytes
                    # Chunk B: [0xFF ...data...]       <- First byte
                    # Overlap: [0xFF 0xD8 0xFF]        <- Complete signature!
                    #
                    search_buffer = overlap_buffer + chunk
                    
                    # Calculate the base offset for this search buffer
                    # This accounts for the overlap from the previous chunk
                    # Base offset = Total bytes read before this chunk - overlap size
                    base_offset = self.total_bytes_read - len(overlap_buffer)
                    
                    # Search for all file signatures in the combined buffer
                    self._search_signatures(search_buffer, base_offset)
                    
                    # Update total bytes read
                    # Note: We only count the NEW bytes (chunk), not the overlap
                    self.total_bytes_read += len(chunk)
                    
                    # Emit progress update for UI
                    self.progress_update.emit(self.total_bytes_read)
                    
                    # Prepare overlap buffer for next iteration
                    # Keep the last 'overlap_size' bytes from the current chunk
                    # These will be prepended to the next chunk
                    if len(chunk) >= self.overlap_size:
                        overlap_buffer = chunk[-self.overlap_size:]
                    else:
                        # If chunk is smaller than overlap size, use entire chunk
                        overlap_buffer = chunk
        
        except PermissionError:
            error_msg = (
                f"Permission denied: Cannot access {self.drive_path}\n\n"
                "Administrator privileges are required for raw drive access."
            )
            self.error_occurred.emit(error_msg)
            return
        
        except FileNotFoundError:
            error_msg = (
                f"Drive not found: {self.drive_path}\n\n"
                "The drive may have been disconnected or the path is invalid."
            )
            self.error_occurred.emit(error_msg)
            return
        
        except OSError as e:
            error_msg = f"I/O Error while reading drive:\n{str(e)}"
            self.error_occurred.emit(error_msg)
            return
        
        except Exception as e:
            error_msg = f"Unexpected error during scan:\n{str(e)}"
            self.error_occurred.emit(error_msg)
            return
        
        finally:
            # Always emit scan_finished, whether completed or cancelled
            self.scan_finished.emit()
    
    def _search_signatures(self, buffer: bytes, base_offset: int):
        """
        Search for all file signatures in the given buffer.
        
        This method uses the efficient bytes.find() method to locate signatures.
        When a signature is found, it calculates the absolute offset and emits
        a signal.
        
        Args:
            buffer: Byte buffer to search (may include overlap from previous chunk)
            base_offset: The absolute offset in the drive where this buffer starts
        
        Offset Calculation:
        -------------------
        The absolute offset of a found signature is calculated as:
        
            Absolute_Offset = base_offset + relative_index
        
        Where:
        - base_offset: Total bytes read before this buffer (minus overlap)
        - relative_index: Position of signature within the buffer
        
        Example:
        - Total bytes read so far: 10,000 bytes
        - Overlap size: 100 bytes
        - Current chunk size: 1,024 bytes
        - Search buffer size: 100 + 1,024 = 1,124 bytes
        - Base offset: 10,000 - 100 = 9,900
        - Signature found at index 50 in buffer
        - Absolute offset: 9,900 + 50 = 9,950 bytes from start of drive
        """
        for sig_name, sig_header in self.signatures.items():
            # Search for signature starting from position 0
            search_pos = 0
            
            # Find all occurrences of this signature in the buffer
            while True:
                # Use efficient bytes.find() method
                relative_index = buffer.find(sig_header, search_pos)
                
                # If not found, break to next signature
                if relative_index == -1:
                    break
                
                # Calculate absolute offset in the drive
                # This is the actual byte position from the start of the drive
                absolute_offset = base_offset + relative_index
                # print(absolute_offset)

                if absolute_offset % 512 != 0:
                    break

                # Emit signal with offset and file type
                self.signature_found.emit(absolute_offset, sig_name)
                
                # Increment counter
                self.signatures_found_count += 1
                
                # Move search position forward to find additional occurrences
                # Start searching after the current signature
                search_pos = relative_index + len(sig_header)
    
    def stop(self):
        """
        Stop the scanning operation cleanly.
        
        This method sets the internal running flag to False, which causes
        the main loop in run() to exit gracefully after completing the
        current chunk read.
        
        This is thread-safe and allows for clean cancellation without
        forcefully terminating the thread.
        """
        self._running = False
    
    def is_running(self) -> bool:
        """
        Check if the scanner is currently running.
        
        Returns:
            True if scan is in progress, False otherwise
        """
        return self._running
    
    def get_statistics(self) -> dict:
        """
        Get current scanning statistics.
        
        Returns:
            Dictionary containing scan statistics
        """
        return {
            'total_bytes_read': self.total_bytes_read,
            'signatures_found': self.signatures_found_count,
            'buffer_size': self.buffer_size,
            'overlap_size': self.overlap_size,
            'drive_path': self.drive_path
        }


# Test application
if __name__ == "__main__":
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QLabel, QLineEdit, QTextEdit, QGroupBox, QProgressBar,
        QMessageBox
    )
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont
    
    class ScannerTestWindow(QMainWindow):
        """Test window for DriveScanner."""
        
        def __init__(self):
            super().__init__()
            self.scanner = None
            self.init_ui()
        
        def init_ui(self):
            """Initialize test UI."""
            self.setWindowTitle("DriveScanner Test Application")
            self.setMinimumWidth(800)
            self.setMinimumHeight(600)
            
            central = QWidget()
            self.setCentralWidget(central)
            layout = QVBoxLayout()
            central.setLayout(layout)
            
            # Title
            title = QLabel("Drive Scanner Test")
            title_font = QFont()
            title_font.setPointSize(14)
            title_font.setBold(True)
            title.setFont(title_font)
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(title)
            
            # Configuration
            config_group = QGroupBox("Configuration")
            config_layout = QVBoxLayout()
            config_group.setLayout(config_layout)
            
            # Drive path input
            path_layout = QHBoxLayout()
            path_layout.addWidget(QLabel("Drive Path:"))
            self.path_edit = QLineEdit()
            self.path_edit.setPlaceholderText(r"e.g., \\.\E: or \\.\PhysicalDrive1")
            path_layout.addWidget(self.path_edit)
            config_layout.addLayout(path_layout)
            
            # Buffer size input
            buffer_layout = QHBoxLayout()
            buffer_layout.addWidget(QLabel("Buffer Size (bytes):"))
            self.buffer_edit = QLineEdit("1048576")  # 1MB default
            buffer_layout.addWidget(self.buffer_edit)
            config_layout.addLayout(buffer_layout)
            
            layout.addWidget(config_group)
            
            # Control buttons
            button_layout = QHBoxLayout()
            self.start_button = QPushButton("Start Scan")
            self.start_button.clicked.connect(self.start_scan)
            button_layout.addWidget(self.start_button)
            
            self.stop_button = QPushButton("Stop Scan")
            self.stop_button.clicked.connect(self.stop_scan)
            self.stop_button.setEnabled(False)
            button_layout.addWidget(self.stop_button)
            
            layout.addLayout(button_layout)
            
            # Progress
            progress_group = QGroupBox("Progress")
            progress_layout = QVBoxLayout()
            progress_group.setLayout(progress_layout)
            
            self.progress_label = QLabel("Ready to scan")
            progress_layout.addWidget(self.progress_label)
            
            self.progress_bar = QProgressBar()
            self.progress_bar.setMinimum(0)
            self.progress_bar.setMaximum(100)
            progress_layout.addWidget(self.progress_bar)
            
            layout.addWidget(progress_group)
            
            # Results
            results_group = QGroupBox("Detected Signatures")
            results_layout = QVBoxLayout()
            results_group.setLayout(results_layout)
            
            self.results_text = QTextEdit()
            self.results_text.setReadOnly(True)
            results_layout.addWidget(self.results_text)
            
            layout.addWidget(results_group)
        
        def start_scan(self):
            """Start the scanning process."""
            drive_path = self.path_edit.text().strip()
            if not drive_path:
                QMessageBox.warning(self, "No Path", "Please enter a drive path.")
                return
            
            try:
                buffer_size = int(self.buffer_edit.text())
            except ValueError:
                QMessageBox.warning(self, "Invalid Buffer", "Buffer size must be a number.")
                return
            
            # Clear previous results
            self.results_text.clear()
            self.progress_bar.setValue(0)
            
            # Create and configure scanner
            self.scanner = DriveScanner(drive_path, buffer_size)
            self.scanner.progress_update.connect(self.on_progress)
            self.scanner.signature_found.connect(self.on_signature_found)
            self.scanner.scan_finished.connect(self.on_scan_finished)
            self.scanner.error_occurred.connect(self.on_error)
            
            # Start scanning
            self.scanner.start()
            
            # Update UI
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.progress_label.setText("Scanning...")
        
        def stop_scan(self):
            """Stop the scanning process."""
            if self.scanner and self.scanner.is_running():
                self.scanner.stop()
                self.progress_label.setText("Stopping scan...")
                self.stop_button.setEnabled(False)
        
        def on_progress(self, bytes_read: int):
            """Handle progress update."""
            mb_read = bytes_read / (1024 * 1024)
            self.progress_label.setText(f"Scanned: {mb_read:.2f} MB ({bytes_read:,} bytes)")
        
        def on_signature_found(self, offset: int, file_type: str):
            """Handle signature detection."""
            sig_info = FileSignature.get_signature_info(file_type)
            desc = sig_info['description'] if sig_info else file_type
            
            self.results_text.append(
                f"[Offset: {offset:,} (0x{offset:X})] {file_type} - {desc}"
            )
        
        def on_scan_finished(self):
            """Handle scan completion."""
            if self.scanner:
                stats = self.scanner.get_statistics()
                self.progress_label.setText(
                    f"Scan complete! Read {stats['total_bytes_read']:,} bytes, "
                    f"found {stats['signatures_found']} signatures"
                )
            else:
                self.progress_label.setText("Scan complete!")
            
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.progress_bar.setValue(100)
        
        def on_error(self, error_msg: str):
            """Handle scan error."""
            QMessageBox.critical(self, "Scan Error", error_msg)
            self.progress_label.setText("Scan error occurred")
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
    
    # Run test application
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = ScannerTestWindow()
    window.show()
    sys.exit(app.exec())
