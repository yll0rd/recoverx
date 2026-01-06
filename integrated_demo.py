"""
RecoverX - Integrated Demo
==========================
Demonstration of the Drive Selection and Output Configuration modules
working together.

This shows how to integrate both modules into a complete file carving application.

Author: Senior Python Developer
Date: January 6, 2026
"""

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton,
    QLabel, QMessageBox, QGroupBox, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from drive_selection import DriveSelectionWindow, DriveSelector
from output_selector import OutputSelector


class RecoverXMainWindow(QMainWindow):
    """
    Main application window integrating drive selection and output configuration.
    """
    
    def __init__(self):
        super().__init__()
        self.selected_source_drive = None
        self.selected_output_path = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize the main application UI."""
        self.setWindowTitle("RecoverX - File Carving Tool")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Application title
        title_label = QLabel("RecoverX File Carving Tool")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        subtitle_label = QLabel("Digital Forensics - File Recovery Suite")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #666; font-style: italic; padding-bottom: 10px;")
        main_layout.addWidget(subtitle_label)
        
        # Step 1: Drive Selection
        step1_group = QGroupBox("Step 1: Select Source Drive")
        step1_layout = QVBoxLayout()
        step1_group.setLayout(step1_layout)
        
        step1_label = QLabel("Choose the drive or partition you want to scan for recoverable files:")
        step1_label.setWordWrap(True)
        step1_layout.addWidget(step1_label)
        
        # Embed drive selection (simplified version)
        from drive_selection import DriveSelectionWindow
        self.drive_selector_btn = QPushButton("Open Drive Selection Window")
        self.drive_selector_btn.setMinimumHeight(40)
        self.drive_selector_btn.clicked.connect(self.open_drive_selector)
        step1_layout.addWidget(self.drive_selector_btn)
        
        self.drive_status_label = QLabel("❌ No source drive selected")
        self.drive_status_label.setStyleSheet(
            "padding: 8px; background-color: #f8d7da; color: #721c24; "
            "border: 1px solid #dc3545; border-radius: 4px; font-weight: bold;"
        )
        step1_layout.addWidget(self.drive_status_label)
        
        main_layout.addWidget(step1_group)
        
        # Step 2: Output Configuration
        step2_group = QGroupBox("Step 2: Configure Output Destination")
        step2_layout = QVBoxLayout()
        step2_group.setLayout(step2_layout)
        
        step2_label = QLabel("Select where recovered files will be saved:")
        step2_label.setWordWrap(True)
        step2_layout.addWidget(step2_label)
        
        # Embed output selector widget
        self.output_selector = OutputSelector()
        self.output_selector.output_path_confirmed.connect(self.on_output_confirmed)
        step2_layout.addWidget(self.output_selector)
        
        main_layout.addWidget(step2_group)
        
        # Step 3: Start Scan
        step3_group = QGroupBox("Step 3: Start Recovery")
        step3_layout = QVBoxLayout()
        step3_group.setLayout(step3_layout)
        
        self.start_button = QPushButton("🚀 Start File Carving Scan")
        self.start_button.setMinimumHeight(50)
        self.start_button.setEnabled(False)
        self.start_button.setStyleSheet(
            "font-size: 14pt; font-weight: bold; background-color: #28a745; color: white;"
        )
        self.start_button.clicked.connect(self.start_scan)
        step3_layout.addWidget(self.start_button)
        
        self.ready_label = QLabel("⏳ Complete Steps 1 and 2 before starting scan")
        self.ready_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ready_label.setStyleSheet("color: #856404; font-weight: bold;")
        step3_layout.addWidget(self.ready_label)
        
        main_layout.addWidget(step3_group)
        
        main_layout.addStretch()
    
    def open_drive_selector(self):
        """Open the drive selection window."""
        # Create a new drive selection window
        self.drive_window = DriveSelectionWindow()
        
        # Override the select button to capture selection
        original_handler = self.drive_window.show_selected_drive
        
        def custom_handler():
            device_id = self.drive_window.get_selected_device_id()
            if device_id:
                self.on_drive_selected(device_id)
                self.drive_window.close()
            else:
                QMessageBox.warning(
                    self.drive_window,
                    "No Selection",
                    "Please select a drive first."
                )
        
        # Modify button text and handler
        self.drive_window.select_button.setText("Use This Drive")
        self.drive_window.select_button.clicked.disconnect()
        self.drive_window.select_button.clicked.connect(custom_handler)
        
        self.drive_window.show()
    
    def on_drive_selected(self, device_id: str):
        """Handle drive selection from the drive selector."""
        self.selected_source_drive = device_id
        
        # Update status label
        self.drive_status_label.setText(f"✓ Source Drive: {device_id}")
        self.drive_status_label.setStyleSheet(
            "padding: 8px; background-color: #d4edda; color: #155724; "
            "border: 1px solid #28a745; border-radius: 4px; font-weight: bold;"
        )
        
        # Set source drive in output selector for validation
        self.output_selector.set_source_drive(device_id)
        
        # Check if we can enable start button
        self.check_ready_state()
    
    def on_output_confirmed(self, output_path: str):
        """Handle output path confirmation from the output selector."""
        self.selected_output_path = output_path
        
        # Check if we can enable start button
        self.check_ready_state()
    
    def check_ready_state(self):
        """Check if both source and output are configured, enable start button."""
        if self.selected_source_drive and self.selected_output_path:
            self.start_button.setEnabled(True)
            self.ready_label.setText("✓ Ready to start file carving scan!")
            self.ready_label.setStyleSheet("color: #155724; font-weight: bold;")
        else:
            self.start_button.setEnabled(False)
            
            if not self.selected_source_drive:
                self.ready_label.setText("⏳ Please select a source drive (Step 1)")
            elif not self.selected_output_path:
                self.ready_label.setText("⏳ Please configure output destination (Step 2)")
    
    def start_scan(self):
        """Start the file carving scan (placeholder for actual implementation)."""
        reply = QMessageBox.question(
            self,
            "Start File Carving Scan",
            f"Ready to start file carving scan with the following configuration:\n\n"
            f"Source Drive: {self.selected_source_drive}\n"
            f"Output Path: {self.selected_output_path}\n\n"
            f"In a real implementation, this would:\n"
            f"1. Read the drive sector by sector\n"
            f"2. Search for file signatures (JPEG, PDF, etc.)\n"
            f"3. Extract and save recovered files\n"
            f"4. Generate a recovery report\n\n"
            f"Proceed with simulation?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.simulate_scan()
    
    def simulate_scan(self):
        """Simulate a file carving scan (demo purposes)."""
        QMessageBox.information(
            self,
            "Scan Simulation",
            "🔍 File Carving Scan Simulation\n\n"
            "In a real implementation, this would:\n\n"
            "1. Open the source drive for raw reading:\n"
            f"   with open(r'{self.selected_source_drive}', 'rb') as drive:\n\n"
            "2. Read sectors and search for file signatures:\n"
            "   - JPEG: FF D8 FF\n"
            "   - PNG: 89 50 4E 47\n"
            "   - PDF: 25 50 44 46\n"
            "   - ZIP: 50 4B 03 04\n\n"
            "3. Extract files and save to output folder:\n"
            f"   {self.selected_output_path}\n\n"
            "4. Generate recovery report with statistics\n\n"
            "Scan would be implemented in the next development phase!"
        )


class RecoverXTabbed(QMainWindow):
    """
    Alternative layout using tabs instead of vertical steps.
    """
    
    def __init__(self):
        super().__init__()
        self.selected_source_drive = None
        self.selected_output_path = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize tabbed UI."""
        self.setWindowTitle("RecoverX - File Carving Tool (Tabbed View)")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title
        title_label = QLabel("RecoverX File Carving Tool")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Tab widget
        tabs = QTabWidget()
        
        # Tab 1: Drive Selection (embedding full widget)
        self.drive_tab = DriveSelectionWindow()
        tabs.addTab(self.drive_tab, "1. Source Drive")
        
        # Modify drive selection to capture selection
        self.drive_tab.select_button.setText("Confirm Drive Selection")
        self.drive_tab.select_button.clicked.disconnect()
        self.drive_tab.select_button.clicked.connect(self.on_drive_tab_select)
        
        # Tab 2: Output Configuration
        self.output_tab = OutputSelector()
        self.output_tab.output_path_confirmed.connect(self.on_output_confirmed)
        tabs.addTab(self.output_tab, "2. Output Destination")
        
        # Tab 3: Scan Control
        scan_tab = QWidget()
        scan_layout = QVBoxLayout()
        scan_tab.setLayout(scan_layout)
        
        scan_info = QLabel(
            "Review your configuration and start the file carving scan.\n\n"
            "Both source drive and output destination must be configured."
        )
        scan_info.setWordWrap(True)
        scan_layout.addWidget(scan_info)
        
        # Configuration summary
        self.config_summary = QLabel("⏳ Configuration incomplete")
        self.config_summary.setWordWrap(True)
        self.config_summary.setStyleSheet(
            "padding: 10px; background-color: #f8f9fa; "
            "border: 1px solid #dee2e6; border-radius: 4px;"
        )
        scan_layout.addWidget(self.config_summary)
        
        self.start_button = QPushButton("🚀 Start File Carving Scan")
        self.start_button.setMinimumHeight(60)
        self.start_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_scan)
        scan_layout.addWidget(self.start_button)
        
        scan_layout.addStretch()
        
        tabs.addTab(scan_tab, "3. Start Scan")
        
        main_layout.addWidget(tabs)
    
    def on_drive_tab_select(self):
        """Handle drive selection from embedded widget."""
        device_id = self.drive_tab.get_selected_device_id()
        if device_id:
            self.selected_source_drive = device_id
            self.output_tab.set_source_drive(device_id)
            self.update_config_summary()
            QMessageBox.information(
                self,
                "Drive Selected",
                f"Source drive configured:\n{device_id}\n\n"
                "Now go to the 'Output Destination' tab to configure output."
            )
        else:
            QMessageBox.warning(self, "No Selection", "Please select a drive first.")
    
    def on_output_confirmed(self, output_path: str):
        """Handle output path confirmation."""
        self.selected_output_path = output_path
        self.update_config_summary()
    
    def update_config_summary(self):
        """Update the configuration summary and enable/disable start button."""
        summary_text = "Configuration Summary:\n\n"
        
        if self.selected_source_drive:
            summary_text += f"✓ Source Drive: {self.selected_source_drive}\n"
        else:
            summary_text += "❌ Source Drive: Not selected\n"
        
        if self.selected_output_path:
            summary_text += f"✓ Output Path: {self.selected_output_path}\n"
        else:
            summary_text += "❌ Output Path: Not configured\n"
        
        if self.selected_source_drive and self.selected_output_path:
            summary_text += "\n✓ Ready to start scan!"
            self.start_button.setEnabled(True)
            self.config_summary.setStyleSheet(
                "padding: 10px; background-color: #d4edda; color: #155724; "
                "border: 1px solid #28a745; border-radius: 4px; font-weight: bold;"
            )
        else:
            summary_text += "\n⏳ Complete all configuration steps"
            self.start_button.setEnabled(False)
            self.config_summary.setStyleSheet(
                "padding: 10px; background-color: #f8f9fa; "
                "border: 1px solid #dee2e6; border-radius: 4px;"
            )
        
        self.config_summary.setText(summary_text)
    
    def start_scan(self):
        """Start the scan."""
        QMessageBox.information(
            self,
            "Scan Starting",
            f"Starting file carving scan...\n\n"
            f"Source: {self.selected_source_drive}\n"
            f"Output: {self.selected_output_path}\n\n"
            f"(This is a simulation - actual implementation would go here)"
        )


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    print("\nRecoverX Integration Demo")
    print("=" * 60)
    print("\nSelect layout style:")
    print("1. Vertical Steps Layout (Default)")
    print("2. Tabbed Layout")
    print("3. Exit")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "2":
        window = RecoverXTabbed()
    elif choice == "1" or not choice:
        window = RecoverXMainWindow()
    else:
        print("Exiting...")
        return
    
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
