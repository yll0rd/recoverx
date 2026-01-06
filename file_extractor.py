"""
RecoverX - File Extraction Module
==================================
A forensic-grade file extractor that reads file data from raw disk streams
and saves recovered files with proper trailer detection.

This module handles the extraction of files identified by the scanning engine,
using file signatures (headers) and trailers (footers) to determine file boundaries.

Requirements:
- Python 3.10+

Author: Senior Python Developer
Date: January 6, 2026
"""

import os
from pathlib import Path
from typing import BinaryIO, Optional, Tuple
from datetime import datetime


class FileTrailers:
    """
    File trailer (footer) database for common file types.
    
    Trailers mark the end of files and are used to determine
    where to stop reading during file extraction.
    """
    
    # File trailers (magic bytes at end of file)
    TRAILERS = {
        'JPEG': {
            'trailer': b'\xFF\xD9',
            'description': 'JPEG End of Image marker',
            'fixed_length': False
        },
        'PNG': {
            'trailer': b'\x49\x45\x4E\x44\xAE\x42\x60\x82',  # IEND + CRC
            'description': 'PNG IEND chunk with CRC',
            'fixed_length': False
        },
        'PDF': {
            'trailer': b'\x25\x25\x45\x4F\x46',  # %%EOF
            'description': 'PDF End of File marker',
            'fixed_length': False
        },
        'GIF': {
            'trailer': b'\x00\x3B',  # GIF terminator
            'description': 'GIF file terminator',
            'fixed_length': False
        },
        'ZIP': {
            'trailer': b'\x50\x4B\x05\x06',  # End of central directory
            'description': 'ZIP end of central directory',
            'fixed_length': False
        }
    }
    
    @classmethod
    def get_trailer(cls, file_type: str) -> Optional[bytes]:
        """
        Get the trailer bytes for a specific file type.
        
        Args:
            file_type: File type name (e.g., 'JPEG')
        
        Returns:
            Trailer bytes or None if no trailer defined
        """
        trailer_info = cls.TRAILERS.get(file_type)
        return trailer_info['trailer'] if trailer_info else None
    
    @classmethod
    def has_trailer(cls, file_type: str) -> bool:
        """
        Check if a file type has a defined trailer.
        
        Args:
            file_type: File type name
        
        Returns:
            True if trailer exists, False otherwise
        """
        return file_type in cls.TRAILERS


class FileExtractor:
    """
    Extract and save files from raw disk streams.
    
    This class handles the actual file recovery process:
    1. Seeks to the file header position
    2. Reads data in chunks
    3. Searches for file trailer (footer)
    4. Saves extracted file to output directory
    
    Features:
    - Trailer-based extraction for binary files (JPEG, PNG, PDF, etc.)
    - Heuristic extraction for text files
    - Safety limits (max file size)
    - Partial file recovery
    - Duplicate filename handling
    """
    
    # Default extraction parameters
    DEFAULT_CHUNK_SIZE = 4096  # 4KB chunks
    DEFAULT_MAX_SIZE_MB = 10  # 10MB limit per file
    TEXT_MAX_SIZE_KB = 50  # 50KB limit for text files
    
    def __init__(self, output_dir: str):
        """
        Initialize the file extractor.
        
        Args:
            output_dir: Directory where recovered files will be saved
        """
        self.output_dir = Path(output_dir)
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Statistics
        self.files_recovered = 0
        self.bytes_recovered = 0
        self.partial_files = 0
    
    def recover_file(self, drive_handle: BinaryIO, start_offset: int, 
                    file_type: str, max_size_mb: int = DEFAULT_MAX_SIZE_MB) -> Tuple[bool, str]:
        """
        Recover a file from the drive starting at the given offset.
        
        This is the main extraction method that handles different file types
        and extraction strategies.
        
        Args:
            drive_handle: Open binary file handle to the drive
            start_offset: Byte offset where the file header was found
            file_type: Type of file to extract (e.g., 'JPEG', 'PDF')
            max_size_mb: Maximum file size to extract (safety limit)
        
        Returns:
            Tuple of (success: bool, output_path: str)
            - success: True if file was extracted successfully
            - output_path: Path to the saved file
        """
        # Determine extraction method based on file type
        if file_type == 'TXT' or file_type == 'TEXT':
            return self._recover_text_file(drive_handle, start_offset)
        else:
            return self._recover_binary_file(
                drive_handle, start_offset, file_type, max_size_mb
            )
    
    def _recover_binary_file(self, drive_handle: BinaryIO, start_offset: int,
                            file_type: str, max_size_mb: int) -> Tuple[bool, str]:
        """
        Recover a binary file (JPEG, PNG, PDF, etc.) using trailer detection.
        
        Algorithm:
        1. Seek to start offset
        2. Read chunks of data
        3. Accumulate in buffer
        4. Search for file trailer
        5. When trailer found, save file and return
        6. If max size reached without trailer, save as partial
        
        Args:
            drive_handle: Open drive handle
            start_offset: Starting byte position
            file_type: File type identifier
            max_size_mb: Maximum size limit in megabytes
        
        Returns:
            Tuple of (success, output_path)
        """
        # Get the trailer for this file type
        trailer = FileTrailers.get_trailer(file_type)
        
        # Calculate maximum bytes to read
        max_bytes = max_size_mb * 1024 * 1024
        
        # Buffer to accumulate file data
        file_buffer = bytearray()
        
        # Seek to the start of the file
        try:
            drive_handle.seek(start_offset)
        except OSError as e:
            return False, f"Error seeking to offset {start_offset}: {e}"
        
        # Read loop
        bytes_read = 0
        chunk_size = self.DEFAULT_CHUNK_SIZE
        trailer_found = False
        
        try:
            while bytes_read < max_bytes:
                # Read next chunk
                chunk = drive_handle.read(chunk_size)
                
                # Check if end of drive reached
                if not chunk:
                    break
                
                # Add chunk to buffer
                file_buffer.extend(chunk)
                bytes_read += len(chunk)
                
                # Search for trailer if defined
                if trailer:
                    trailer_pos = file_buffer.find(trailer)
                    
                    if trailer_pos != -1:
                        # Trailer found! Truncate buffer to end at trailer
                        # Include the trailer bytes in the file
                        end_pos = trailer_pos + len(trailer)
                        file_buffer = file_buffer[:end_pos]
                        trailer_found = True
                        break
                
                # Check if we've exceeded the size limit
                if len(file_buffer) >= max_bytes:
                    break
        
        except OSError as e:
            return False, f"Error reading from drive: {e}"
        
        # Determine if this is a complete or partial file
        is_partial = not trailer_found and trailer is not None
        
        # Generate output filename
        filename = self._generate_filename(
            file_type, 
            start_offset, 
            is_partial=is_partial
        )
        output_path = self.output_dir / filename
        
        # Save the file
        try:
            with open(output_path, 'wb') as f:
                f.write(file_buffer)
            
            # Update statistics
            self.files_recovered += 1
            self.bytes_recovered += len(file_buffer)
            if is_partial:
                self.partial_files += 1
            
            return True, str(output_path)
        
        except IOError as e:
            return False, f"Error writing file: {e}"
    
    def _recover_text_file(self, drive_handle: BinaryIO, 
                          start_offset: int) -> Tuple[bool, str]:
        """
        Recover a text file using heuristic extraction.
        
        Since text files have no standard trailer, we use heuristics:
        1. Read bytes until non-printable/binary characters found
        2. Stop at null bytes or control characters (except newline/tab)
        3. Maximum size limit of 50KB
        
        Args:
            drive_handle: Open drive handle
            start_offset: Starting byte position
        
        Returns:
            Tuple of (success, output_path)
        """
        # Seek to start
        try:
            drive_handle.seek(start_offset)
        except OSError as e:
            return False, f"Error seeking to offset {start_offset}: {e}"
        
        # Maximum size for text files
        max_bytes = self.TEXT_MAX_SIZE_KB * 1024
        
        # Buffer for text data
        text_buffer = bytearray()
        
        # Printable characters (ASCII range)
        # Include: letters, numbers, common punctuation, whitespace
        # Exclude: control characters except \n (10), \r (13), \t (9)
        
        try:
            bytes_read = 0
            chunk_size = 512  # Smaller chunks for text
            
            while bytes_read < max_bytes:
                chunk = drive_handle.read(chunk_size)
                
                if not chunk:
                    break
                
                # Analyze chunk byte by byte
                for byte in chunk:
                    bytes_read += 1
                    
                    # Check if byte is printable or whitespace
                    if self._is_text_byte(byte):
                        text_buffer.append(byte)
                    else:
                        # Non-text byte found - stop extraction
                        break
                
                # If we broke out of inner loop, stop outer loop too
                if bytes_read >= max_bytes or (chunk and not self._is_text_byte(chunk[-1])):
                    break
        
        except OSError as e:
            return False, f"Error reading from drive: {e}"
        
        # Convert to string and clean up
        try:
            text_content = text_buffer.decode('utf-8', errors='ignore')
        except UnicodeDecodeError:
            # Try with latin-1 as fallback
            text_content = text_buffer.decode('latin-1', errors='ignore')
        
        # Generate filename
        filename = self._generate_filename('TXT', start_offset)
        output_path = self.output_dir / filename
        
        # Save as text file
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(text_content)
            
            # Update statistics
            self.files_recovered += 1
            self.bytes_recovered += len(text_buffer)
            
            return True, str(output_path)
        
        except IOError as e:
            return False, f"Error writing file: {e}"
    
    def _is_text_byte(self, byte: int) -> bool:
        """
        Check if a byte represents a printable text character.
        
        Accepts:
        - ASCII letters and numbers (32-126)
        - Newline (10), Carriage return (13), Tab (9)
        
        Rejects:
        - Null bytes (0)
        - Other control characters
        - High bytes (>127) that might indicate binary data
        
        Args:
            byte: Byte value (0-255)
        
        Returns:
            True if byte is considered text, False otherwise
        """
        # Whitespace characters
        if byte in (9, 10, 13):  # Tab, LF, CR
            return True
        
        # Printable ASCII range
        if 32 <= byte <= 126:
            return True
        
        # Extended ASCII for common characters (optional)
        # Uncomment if you want to be more permissive
        # if 128 <= byte <= 255:
        #     return True
        
        return False
    
    def _generate_filename(self, file_type: str, offset: int, 
                          is_partial: bool = False) -> str:
        """
        Generate a unique filename for the recovered file.
        
        Format: recovered_{offset}_{timestamp}.{ext}
        Format (partial): recovered_{offset}_{timestamp}_partial.{ext}
        
        Args:
            file_type: File type identifier (e.g., 'JPEG')
            offset: Starting offset in drive
            is_partial: Whether file is incomplete
        
        Returns:
            Generated filename string
        """
        # Get file extension
        extensions = {
            'JPEG': 'jpg',
            'PNG': 'png',
            'PDF': 'pdf',
            'GIF': 'gif',
            'ZIP': 'zip',
            'TXT': 'txt',
            'TEXT': 'txt',
            'MP3': 'mp3',
            'MP4': 'mp4',
            'DOC': 'doc',
            'DOCX': 'docx',
            'EXE': 'exe'
        }
        
        ext = extensions.get(file_type, 'bin')
        
        # Create base filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        partial_suffix = '_partial' if is_partial else ''
        
        filename = f"recovered_{offset:010d}_{timestamp}{partial_suffix}.{ext}"
        
        # Handle duplicate filenames (shouldn't happen with timestamp, but just in case)
        counter = 1
        output_path = self.output_dir / filename
        
        while output_path.exists():
            filename = f"recovered_{offset:010d}_{timestamp}{partial_suffix}_{counter}.{ext}"
            output_path = self.output_dir / filename
            counter += 1
        
        return filename
    
    def get_statistics(self) -> dict:
        """
        Get extraction statistics.
        
        Returns:
            Dictionary with recovery statistics
        """
        return {
            'files_recovered': self.files_recovered,
            'bytes_recovered': self.bytes_recovered,
            'partial_files': self.partial_files,
            'output_directory': str(self.output_dir)
        }
    
    def reset_statistics(self):
        """Reset the extraction statistics counters."""
        self.files_recovered = 0
        self.bytes_recovered = 0
        self.partial_files = 0


# Test and demonstration code
if __name__ == "__main__":
    import sys
    
    def create_test_data():
        """Create a test binary file with embedded file signatures."""
        test_file = "test_drive.bin"
        
        print("Creating test drive image...")
        
        with open(test_file, 'wb') as f:
            # Write some random data
            f.write(b'\x00' * 1000)
            
            # Write JPEG data (offset 1000)
            jpeg_start = f.tell()
            f.write(b'\xFF\xD8\xFF')  # JPEG header
            f.write(b'\x12\x34\x56\x78' * 100)  # Fake JPEG data
            f.write(b'\xFF\xD9')  # JPEG trailer
            jpeg_end = f.tell()
            
            # More padding
            f.write(b'\x00' * 500)
            
            # Write PNG data (offset ~1900)
            png_start = f.tell()
            f.write(b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A')  # PNG header
            f.write(b'\xAB\xCD\xEF\x01' * 150)  # Fake PNG data
            f.write(b'\x49\x45\x4E\x44\xAE\x42\x60\x82')  # PNG trailer
            png_end = f.tell()
            
            # More padding
            f.write(b'\x00' * 500)
            
            # Write PDF data
            pdf_start = f.tell()
            f.write(b'\x25\x50\x44\x46')  # PDF header (%PDF)
            f.write(b'PDF content here\n' * 20)
            f.write(b'\x25\x25\x45\x4F\x46')  # PDF trailer (%%EOF)
            pdf_end = f.tell()
            
            # Final padding
            f.write(b'\x00' * 1000)
        
        print(f"Test drive created: {test_file}")
        print(f"JPEG at offset {jpeg_start}, size {jpeg_end - jpeg_start} bytes")
        print(f"PNG at offset {png_start}, size {png_end - png_start} bytes")
        print(f"PDF at offset {pdf_start}, size {pdf_end - pdf_start} bytes")
        
        return test_file, [
            (jpeg_start, 'JPEG'),
            (png_start, 'PNG'),
            (pdf_start, 'PDF')
        ]
    
    def test_extractor():
        """Test the FileExtractor with sample data."""
        print("\n" + "=" * 60)
        print("FileExtractor Test")
        print("=" * 60)
        
        # Create test data
        test_file, signatures = create_test_data()
        
        # Create output directory
        output_dir = "recovered_files_test"
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize extractor
        extractor = FileExtractor(output_dir)
        
        # Open test drive
        print(f"\nOpening test drive: {test_file}")
        
        try:
            with open(test_file, 'rb') as drive:
                # Extract each found signature
                for offset, file_type in signatures:
                    print(f"\nExtracting {file_type} from offset {offset}...")
                    
                    success, output_path = extractor.recover_file(
                        drive, offset, file_type, max_size_mb=1
                    )
                    
                    if success:
                        file_size = os.path.getsize(output_path)
                        print(f"✓ Success! Saved to: {output_path}")
                        print(f"  File size: {file_size} bytes")
                    else:
                        print(f"✗ Failed: {output_path}")
        
        except Exception as e:
            print(f"Error during extraction: {e}")
            return
        
        # Show statistics
        stats = extractor.get_statistics()
        print("\n" + "=" * 60)
        print("Extraction Statistics:")
        print("=" * 60)
        print(f"Files recovered: {stats['files_recovered']}")
        print(f"Total bytes: {stats['bytes_recovered']:,}")
        print(f"Partial files: {stats['partial_files']}")
        print(f"Output directory: {stats['output_directory']}")
        
        # Cleanup
        print(f"\n✓ Test complete! Check '{output_dir}' for recovered files.")
        print(f"✓ Test drive: '{test_file}'")
    
    def interactive_mode():
        """Interactive mode for manual testing."""
        print("\n" + "=" * 60)
        print("FileExtractor Interactive Mode")
        print("=" * 60)
        
        drive_path = input("\nEnter drive path (e.g., \\\\.\\E: or test file): ").strip()
        output_dir = input("Enter output directory: ").strip()
        
        if not output_dir:
            output_dir = "recovered_files"
        
        extractor = FileExtractor(output_dir)
        
        try:
            with open(drive_path, 'rb') as drive:
                while True:
                    print("\n" + "-" * 60)
                    offset_str = input("Enter file offset (or 'q' to quit): ").strip()
                    
                    if offset_str.lower() == 'q':
                        break
                    
                    try:
                        offset = int(offset_str)
                    except ValueError:
                        print("Invalid offset. Please enter a number.")
                        continue
                    
                    file_type = input("Enter file type (JPEG/PNG/PDF/TXT): ").strip().upper()
                    
                    print(f"\nExtracting {file_type} from offset {offset}...")
                    success, output_path = extractor.recover_file(drive, offset, file_type)
                    
                    if success:
                        print(f"✓ Success! Saved to: {output_path}")
                    else:
                        print(f"✗ Failed: {output_path}")
        
        except FileNotFoundError:
            print(f"Error: Drive/file not found: {drive_path}")
        except PermissionError:
            print("Error: Permission denied. Try running as Administrator.")
        except Exception as e:
            print(f"Error: {e}")
        
        # Show final statistics
        stats = extractor.get_statistics()
        print("\n" + "=" * 60)
        print("Final Statistics:")
        print(f"Files recovered: {stats['files_recovered']}")
        print(f"Total bytes: {stats['bytes_recovered']:,}")
        print(f"Partial files: {stats['partial_files']}")
    
    # Main menu
    print("\nFileExtractor Test Application")
    print("=" * 60)
    print("1. Run automated test")
    print("2. Interactive mode")
    print("3. Exit")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        test_extractor()
    elif choice == "2":
        interactive_mode()
    else:
        print("Exiting...")
