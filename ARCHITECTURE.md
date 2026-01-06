# RecoverX Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         RECOVERX FILE CARVING TOOL                          │
│                      Digital Forensics & Data Recovery                      │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE LAYER                            │
│                                  (PyQt6)                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │
          ┌───────────────────────────┼───────────────────────────┐
          │                           │                           │
          ▼                           ▼                           ▼
┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│  DRIVE SELECTION     │  │  OUTPUT CONFIG       │  │  SCANNING ENGINE     │
│     MODULE           │  │     MODULE           │  │     MODULE           │
├──────────────────────┤  ├──────────────────────┤  ├──────────────────────┤
│ DriveSelectionWindow │  │   OutputSelector     │  │   DriveScanner       │
│   (QMainWindow)      │  │     (QWidget)        │  │     (QThread)        │
├──────────────────────┤  ├──────────────────────┤  ├──────────────────────┤
│                      │  │                      │  │                      │
│ • Physical Drives    │  │ • Folder Browse      │  │ • Chunked Reading    │
│ • Logical Volumes    │  │ • Path Validation    │  │ • Overlap Handling   │
│ • Admin Check        │  │ • Write-Block Check  │  │ • Signature Search   │
│ • C: Warning         │  │ • Permission Check   │  │ • Progress Report    │
│                      │  │                      │  │ • Error Handling     │
├──────────────────────┤  ├──────────────────────┤  ├──────────────────────┤
│ Output:              │  │ Output:              │  │ Output:              │
│ device_id (str)      │──>│ validated_path (str) │  │ (offset, type) list  │
│ e.g., \\.\E:         │  │ e.g., D:\Recovery    │  │ Signal-based         │
└──────────────────────┘  └──────────────────────┘  └──────────────────────┘
          │                           │                           │
          │                           │                           │
          └───────────────────────────┼───────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           INTEGRATION LAYER                                  │
│                         (integrated_demo.py)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Flow Control:                                                              │
│  1. User selects source drive → device_id                                  │
│  2. OutputSelector.set_source_drive(device_id)                             │
│  3. User selects output folder → validated_path                            │
│  4. DriveScanner(device_id) created                                        │
│  5. Scanner emits findings → UI updates                                    │
│  6. Scan complete → Enable extraction                                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            WINDOWS API LAYER                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐          │
│  │    WMI     │  │   ctypes   │  │  pathlib   │  │  open()    │          │
│  │            │  │            │  │            │  │            │          │
│  │ Win32_Disk │  │ IsUserAdmin│  │ Path ops   │  │ Raw I/O    │          │
│  │   Drive    │  │            │  │            │  │            │          │
│  │ Win32_     │  │            │  │            │  │            │          │
│  │ LogicalDisk│  │            │  │            │  │            │          │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           HARDWARE LAYER                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐           │
│  │  Physical Drive │  │  Physical Drive │  │  Physical Drive │           │
│  │       0         │  │       1         │  │       2         │           │
│  │   (System)      │  │   (External)    │  │   (USB)         │           │
│  ├─────────────────┤  ├─────────────────┤  ├─────────────────┤           │
│  │ Partition C:    │  │ Partition D:    │  │ Partition E:    │           │
│  │ Partition D:    │  │ Partition F:    │  │ (Removable)     │           │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘


SIGNAL FLOW DIAGRAM
═══════════════════

User Interaction                    Signals                     Background Thread
─────────────────                   ───────                     ─────────────────

┌──────────────┐
│ Select Drive │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Select Output│────────────► output_path_confirmed(str) ───────┐
└──────┬───────┘                                                 │
       │                                                         │
       │                                                         │
       ▼                                                         │
┌──────────────┐                                                │
│ Start Scan   │◄────────────────────────────────────────────────┘
└──────┬───────┘
       │
       ├────────────────────────────────────────────────────► DriveScanner.start()
       │                                                               │
       │                                                               │
       │                     progress_update(int) ◄────────────────────┤
       │ ◄────────────────────────────────────────────────────────────┤
       │                                                               │
       │                     signature_found(int, str) ◄───────────────┤
       │ ◄────────────────────────────────────────────────────────────┤
       │                     [Updates UI]                              │
       │                                                               │
       │                     scan_finished() ◄─────────────────────────┤
       │ ◄────────────────────────────────────────────────────────────┤
       │                                                               │
       ▼                                                               │
┌──────────────┐                                                      │
│ Extract Files│                                                      │
└──────────────┘                                                      │
       │                                                               │
       ▼                                                               │
┌──────────────┐                                                      │
│Generate Report│                                                     │
└──────────────┘                                                      │


DATA FLOW DIAGRAM
═════════════════

Input → Processing → Output
─────    ──────────   ──────

1. DRIVE SELECTION
   ┌─────────────────┐
   │ Windows System  │
   └────────┬────────┘
            │ WMI Query
            ▼
   ┌─────────────────┐
   │ Win32_DiskDrive │
   │ Win32_LogicalDisk│
   └────────┬────────┘
            │ Parse & Format
            ▼
   ┌─────────────────┐
   │ DriveInfo List  │
   │ • device_id     │
   │ • model/label   │
   │ • size_gb       │
   └────────┬────────┘
            │ User Selection
            ▼
   ┌─────────────────┐
   │ device_id (str) │
   │ e.g., \\.\E:    │
   └─────────────────┘

2. OUTPUT VALIDATION
   ┌─────────────────┐
   │ device_id       │
   │ output_path     │
   └────────┬────────┘
            │ Validate
            ▼
   ┌─────────────────┐
   │ Extract Letters │
   │ Compare Drives  │
   │ Check Write     │
   └────────┬────────┘
            │ Pass/Fail
            ▼
   ┌─────────────────┐
   │ validated_path  │
   │ (or error)      │
   └─────────────────┘

3. SIGNATURE SCANNING
   ┌─────────────────┐
   │ Raw Drive       │
   │ (binary stream) │
   └────────┬────────┘
            │ Read chunks (1MB)
            ▼
   ┌─────────────────┐
   │ Chunk Buffer    │
   │ + Overlap (100B)│
   └────────┬────────┘
            │ Search signatures
            ▼
   ┌─────────────────┐
   │ Pattern Match   │
   │ • JPEG: FF D8 FF│
   │ • PNG: 89 50... │
   │ • PDF: 25 50... │
   └────────┬────────┘
            │ Calculate offset
            ▼
   ┌─────────────────┐
   │ (offset, type)  │
   │ List of findings│
   └─────────────────┘


MEMORY LAYOUT (Overlap Handling)
═════════════════════════════════

Drive:  [======== 1GB Total ========]

Read 1: [===== 1MB =====]
                    └─100B─┐
                            │
Read 2:              ┌─100B─┴─[===== 1MB =====]
                     │              └─100B─┐
                     │                      │
Read 3:              │               ┌─100B─┴─[===== 1MB =====]
                     │               │              └─100B─┐
                     │               │                      │
Search: [=1MB=] [100B+1MB] [100B+1MB] [100B+1MB]...

Legend:
[=====]  = New data chunk
└─100B─  = Overlap buffer (saved)
┌─100B─┘ = Overlap buffer (prepended)


OFFSET CALCULATION EXAMPLE
═══════════════════════════

Scenario:
• Total bytes read so far: 5,000,000 bytes (5MB)
• Current chunk size: 1,048,576 bytes (1MB)
• Overlap size: 100 bytes
• Search buffer: overlap + chunk = 1,048,676 bytes
• Signature found at index 500 in search buffer

Calculation:
├─ base_offset = total_bytes_read - overlap_size
│              = 5,000,000 - 100
│              = 4,999,900 bytes
│
├─ relative_index = 500 (position in search buffer)
│
└─ absolute_offset = base_offset + relative_index
                   = 4,999,900 + 500
                   = 5,000,400 bytes from drive start

Verification:
✓ First 100 bytes of search buffer are from previous chunk
✓ Signature at index 500 is in the NEW chunk data
✓ Absolute position correctly maps to drive position


THREADING MODEL
═══════════════

Main Thread (UI)              Background Thread (Scanner)
────────────────              ───────────────────────────

┌─────────────────┐
│ QApplication    │
│   .exec()       │
└────────┬────────┘
         │
         ├─► ┌──────────────┐
         │   │ GUI Updates  │
         │   │ (Progress)   │
         │   └──────────────┘
         │
         │   ┌──────────────┐
         ├─► │ Signal       │ ◄────┐
         │   │ Receivers    │      │ Qt Signal
         │   └──────────────┘      │
         │                         │
         │                         │
         │                   ┌─────┴──────┐
         │                   │DriveScanner│
         │                   │  .run()    │
         │                   └─────┬──────┘
         │                         │
         │                         ├─► open(drive, 'rb')
         │                         │
         │                         ├─► while _running:
         │                         │       chunk = read()
         │                         │       search()
         │                         │       emit signals
         │                         │
         │                         └─► close()
         │
         │   User clicks Stop
         │         │
         └─────────┴─► scanner.stop()
                            │
                            └─► _running = False
                                    │
                                    └─► Loop exits
                                            │
                                            └─► scan_finished.emit()


ERROR HANDLING HIERARCHY
═════════════════════════

┌─────────────────────────────────────────────┐
│           User Action                       │
└───────────────┬─────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────┐
│     Input Validation (UI Layer)             │
│     • Check empty paths                     │
│     • Validate formats                      │
├─────────────────────────────────────────────┤
│     Action: Show warning dialog             │
│     Continue: NO                            │
└───────────────┬─────────────────────────────┘
                │ Pass
                ▼
┌─────────────────────────────────────────────┐
│     Safety Validation (Logic Layer)         │
│     • Check write-block                     │
│     • Verify permissions                    │
│     • Compare drive letters                 │
├─────────────────────────────────────────────┤
│     Action: Show critical error             │
│     Continue: NO                            │
└───────────────┬─────────────────────────────┘
                │ Pass
                ▼
┌─────────────────────────────────────────────┐
│     System Operation (OS Layer)             │
│     try:                                    │
│         open(drive, 'rb')                   │
│     except PermissionError:                 │
│         → "Need Administrator"              │
│     except FileNotFoundError:               │
│         → "Drive disconnected"              │
│     except OSError:                         │
│         → "I/O Error"                       │
├─────────────────────────────────────────────┤
│     Action: Emit error_occurred signal      │
│     Continue: NO (graceful shutdown)        │
└───────────────┬─────────────────────────────┘
                │ Success
                ▼
┌─────────────────────────────────────────────┐
│     Operation Complete                      │
│     • Emit scan_finished                    │
│     • Enable extraction                     │
│     • Show statistics                       │
└─────────────────────────────────────────────┘


MODULE DEPENDENCIES
═══════════════════

drive_selection.py
├── PyQt6.QtWidgets (QMainWindow, QComboBox, etc.)
├── PyQt6.QtCore (Qt)
├── PyQt6.QtGui (QFont)
├── wmi (Win32_DiskDrive, Win32_LogicalDisk)
└── ctypes (IsUserAnAdmin)

output_selector.py
├── PyQt6.QtWidgets (QWidget, QFileDialog, etc.)
├── PyQt6.QtCore (pyqtSignal, Qt)
├── PyQt6.QtGui (QFont)
├── pathlib (Path operations)
└── os (path validation)

drive_scanner.py
├── PyQt6.QtCore (QThread, pyqtSignal)
└── [No external dependencies for core logic]

integrated_demo.py
├── drive_selection
├── output_selector
├── drive_scanner
└── PyQt6.QtWidgets (QMainWindow, etc.)


CONFIGURATION FILES
═══════════════════

requirements.txt
├── PyQt6>=6.4.0
├── WMI>=1.5.1
└── pywin32>=305

README.md
├── Installation instructions
├── Usage guide
└── API reference

QUICKSTART.md
├── Step-by-step guide
├── Common use cases
└── Troubleshooting

SCANNER_DOCS.md
├── Algorithm explanation
├── Performance benchmarks
└── Technical details

MODULE_SUMMARY.md (this file)
└── Complete overview


═══════════════════════════════════════════════════════════════════════════════
                              END OF ARCHITECTURE DIAGRAM
═══════════════════════════════════════════════════════════════════════════════
```
