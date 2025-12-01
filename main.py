"""
# R2 Client - Cloudflare R2 Storage Manager
# A PyQt6-based client for managing Cloudflare R2 Storage.
"""
import sys
import os
import zipfile
import tempfile
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem,
    QSplitter, QFrame, QDialog, QFormLayout, QMessageBox,
    QFileDialog, QProgressDialog, QMenu, QComboBox, QStatusBar,
    QToolBar, QSizePolicy, QInputDialog, QProgressBar, QHeaderView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer, QRectF
from PyQt6.QtGui import QIcon, QAction, QFont, QColor, QPalette, QPainter, QPen, QShortcut, QKeySequence

from db_manager import ConnectionDB
from r2_client import R2Client


# Windows Classic Style - Grayscale
STYLE = """
/* Global Reset & Font */
* {
    font-family: "Segoe UI", "Roboto", "Helvetica Neue", "Arial", sans-serif;
    font-size: 13px;
    color: #333333;
    outline: none;
}

/* Main Window & Dialogs */
QMainWindow, QDialog {
    background-color: #FFFFFF;
}

QWidget {
    background-color: transparent;
}

/* Sidebar */
QFrame#sidebar {
    background-color: #F3F3F3;
    border-right: 1px solid #E5E5E5;
}

/* Typography */
QLabel#title {
    font-size: 11px;
    font-weight: 600;
    color: #333333;
    text-transform: uppercase;
    padding: 12px 0;
}

QLabel#sectionTitle {
    font-size: 11px;
    font-weight: 600;
    color: #616161;
    text-transform: uppercase;
    margin-top: 16px;
    margin-bottom: 8px;
}

/* Input Fields */
QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CECECE;
    border-radius: 2px;
    padding: 4px 8px;
    color: #333333;
    selection-background-color: #007ACC;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #007ACC;
}

QLineEdit:disabled, QComboBox:disabled {
    background-color: #F3F3F3;
    color: #888888;
    border-color: #E5E5E5;
}

/* Buttons */
QPushButton {
    background-color: #E5E5E5;
    color: #333333;
    border: 1px solid transparent;
    border-radius: 2px;
    padding: 6px 12px;
    font-weight: 400;
}

QPushButton:hover {
    background-color: #D0D0D0;
}

QPushButton:pressed {
    background-color: #B0B0B0;
}

QPushButton:disabled {
    background-color: #F3F3F3;
    color: #AAAAAA;
}

/* Primary Action Button (Connect, Save) */
QPushButton#success {
    background-color: #007ACC;
    color: #FFFFFF;
}

QPushButton#success:hover {
    background-color: #0062A3;
}

QPushButton#success:pressed {
    background-color: #005A9E;
}

/* Danger Button (Delete) */
QPushButton#danger {
    background-color: #E5E5E5;
    color: #333333;
}

QPushButton#danger:hover {
    background-color: #CE1126;
    color: #FFFFFF;
}

/* Secondary/Ghost Button */
QPushButton#secondary {
    background-color: transparent;
    color: #424242;
}

QPushButton#secondary:hover {
    background-color: #E5E5E5;
    color: #333333;
}

/* Tree/List Widget */
QTreeWidget {
    background-color: #FFFFFF;
    border: none;
    padding: 0;
}

QTreeWidget::item {
    padding: 4px;
    border-radius: 0;
    margin: 0;
}

QTreeWidget::item:hover {
    background-color: #F0F0F0;
}

QTreeWidget::item:selected {
    background-color: #E4F0F5;
    color: #333333;
    border: 1px solid #007ACC;
}

QTreeWidget::item:selected:active {
    background-color: #007ACC;
    color: #FFFFFF;
}

QHeaderView::section {
    background-color: #FFFFFF;
    color: #616161;
    padding: 4px 8px;
    border: none;
    border-bottom: 1px solid #E5E5E5;
    font-weight: 600;
    font-size: 12px;
}

/* Scrollbars */
QScrollBar:vertical {
    background-color: transparent;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #C1C1C1;
    min-height: 20px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:vertical:hover {
    background-color: #A8A8A8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background-color: transparent;
    height: 10px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #C1C1C1;
    min-width: 20px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #A8A8A8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    height: 0;
}

/* Status Bar */
QStatusBar {
    background-color: #007ACC;
    color: #FFFFFF;
}

/* Menus */
QMenu {
    background-color: #FFFFFF;
    border: 1px solid #E5E5E5;
    padding: 4px 0;
}

QMenu::item {
    padding: 6px 24px 6px 12px;
    color: #333333;
}

QMenu::item:selected {
    background-color: #007ACC;
    color: #FFFFFF;
}

QMenu::separator {
    height: 1px;
    background-color: #E5E5E5;
    margin: 4px 0;
}

/* Progress Bar */
QProgressBar {
    background-color: #E5E5E5;
    border: none;
    height: 4px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #007ACC;
}
"""


def format_size(size_bytes: int) -> str:
    """Format bytes to human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


class WorkerThread(QThread):
    """Worker thread for async operations."""
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(float, int, int)
    
    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            if isinstance(result, tuple):
                self.finished.emit(result[0], result[1])
            else:
                self.finished.emit(True, "Operation completed")
        except Exception as e:
            self.finished.emit(False, str(e))


class LoadingDialog(QDialog):
    """Custom loading dialog with spinner."""
    def __init__(self, parent=None, message="Loading..."):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Container widget with white background and shadow
        container = QWidget()
        container.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 8px;
                border: 1px solid #E5E5E5;
            }
        """)
        container_layout = QVBoxLayout(container)
        
        # Spinner widget
        self.spinner = SpinnerWidget()
        container_layout.addWidget(self.spinner, 0, Qt.AlignmentFlag.AlignCenter)
        
        # Message label
        self.label = QLabel(message)
        self.label.setStyleSheet("color: #333333; font-weight: 500; margin-top: 10px;")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(self.label)
        
        layout.addWidget(container)
        self.adjustSize()

    def set_message(self, message):
        self.label.setText(message)


class SpinnerWidget(QWidget):
    """Widget that draws a rotating spinner."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 40)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        self.timer.start(50)  # Update every 50ms

    def rotate(self):
        self.angle = (self.angle + 30) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        width = self.width()
        height = self.height()
        
        painter.translate(width / 2, height / 2)
        painter.rotate(self.angle)
        
        pen = QPen(QColor("#007ACC"))
        pen.setWidth(4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        
        # Draw arc
        rect = QRectF(-15, -15, 30, 30)
        painter.drawArc(rect, 0, 270 * 16)  # 270 degrees


class ConnectionDialog(QDialog):
    """Dialog for creating/editing connections."""
    
    def __init__(self, parent=None, connection=None):
        super().__init__(parent)
        self.connection = connection
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("New Connection" if not self.connection else "Edit Connection")
        self.setMinimumWidth(450)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(24, 24, 24, 24)
        
        # Title
        title = QLabel("Connection Settings")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)
        
        # Form
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("My R2 Storage")
        form_layout.addRow("Connection Name:", self.name_input)
        
        self.account_id_input = QLineEdit()
        self.account_id_input.setPlaceholderText("Your Cloudflare Account ID")
        form_layout.addRow("Account ID:", self.account_id_input)
        
        self.access_key_input = QLineEdit()
        self.access_key_input.setPlaceholderText("R2 Access Key ID")
        form_layout.addRow("Access Key ID:", self.access_key_input)
        
        self.secret_key_input = QLineEdit()
        self.secret_key_input.setPlaceholderText("R2 Secret Access Key")
        self.secret_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow("Secret Access Key:", self.secret_key_input)
        
        self.bucket_input = QLineEdit()
        self.bucket_input.setPlaceholderText("my-bucket")
        form_layout.addRow("Bucket Name:", self.bucket_input)
        
        self.endpoint_input = QLineEdit()
        self.endpoint_input.setPlaceholderText("Optional: Custom endpoint URL")
        form_layout.addRow("Endpoint URL:", self.endpoint_input)

        self.public_domain_input = QLineEdit()
        self.public_domain_input.setPlaceholderText("Optional: e.g. pub-xxx.r2.dev")
        form_layout.addRow("Public Domain:", self.public_domain_input)
        
        layout.addLayout(form_layout)
        
        # Fill existing data
        if self.connection:
            self.name_input.setText(self.connection.get('name', ''))
            self.account_id_input.setText(self.connection.get('account_id', ''))
            self.access_key_input.setText(self.connection.get('access_key_id', ''))
            self.secret_key_input.setText(self.connection.get('secret_access_key', ''))
            self.bucket_input.setText(self.connection.get('bucket_name', ''))
            self.endpoint_input.setText(self.connection.get('endpoint_url', '') or '')
            self.public_domain_input.setText(self.connection.get('public_domain', '') or '')
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        self.test_btn = QPushButton("Test Connection")
        self.test_btn.setObjectName("secondary")
        self.test_btn.clicked.connect(self.test_connection)
        button_layout.addWidget(self.test_btn)
        
        button_layout.addStretch()
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("secondary")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
    
    def test_connection(self):
        """Test the connection with provided credentials."""
        try:
            client = R2Client(
                account_id=self.account_id_input.text(),
                access_key_id=self.access_key_input.text(),
                secret_access_key=self.secret_key_input.text(),
                bucket_name=self.bucket_input.text(),
                endpoint_url=self.endpoint_input.text() or None
            )
            success, message = client.test_connection()
            if success:
                QMessageBox.information(self, "Success", "Connection successful!")
            else:
                QMessageBox.warning(self, "Failed", message)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
    
    def get_data(self) -> dict:
        """Get the connection data from the form."""
        return {
            'name': self.name_input.text(),
            'account_id': self.account_id_input.text(),
            'access_key_id': self.access_key_input.text(),
            'secret_access_key': self.secret_key_input.text(),
            'bucket_name': self.bucket_input.text(),
            'endpoint_url': self.endpoint_input.text() or None,
            'public_domain': self.public_domain_input.text() or None
        }


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.db = ConnectionDB()
        self.r2_client: Optional[R2Client] = None
        self.current_path = ""
        self.path_history = []
        
        # Pagination state
        self.current_token = None
        self.token_history = []  # Stack for previous page tokens
        self.is_search_mode = False
        self.total_items = 0
        self.items_per_page = 1000
        
        self.setup_ui()
        self.load_connections()
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        
        # Setup keyboard shortcuts
        close_shortcut = QShortcut(QKeySequence("Ctrl+W"), self)
        close_shortcut.activated.connect(self.close)
    
    def closeEvent(self, event):
        """Handle close event with confirmation dialog."""
        reply = QMessageBox.question(
            self, 
            "종료 확인",
            "정말 종료하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()
    
    def setup_ui(self):
        self.setWindowTitle("Cloudflare R2 Storage Manager")
        self.setWindowIcon(QIcon("assets/icon.png"))
        self.setMinimumSize(1100, 700)  
        self.showMaximized()
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(300)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(24, 24, 24, 24)
        sidebar_layout.setSpacing(16)
        
        # Logo/Title
        title = QLabel("☁️ R2 Client")
        title.setObjectName("title")
        sidebar_layout.addWidget(title)
        
        # Connection selector
        conn_label = QLabel("Connection")
        conn_label.setObjectName("sectionTitle")
        sidebar_layout.addWidget(conn_label)
        
        self.connection_combo = QComboBox()
        self.connection_combo.currentTextChanged.connect(self.on_connection_selected)
        sidebar_layout.addWidget(self.connection_combo)
        
        # Connection buttons
        conn_btn_layout = QHBoxLayout()
        conn_btn_layout.setSpacing(8)
        
        self.new_conn_btn = QPushButton("➕ New")
        self.new_conn_btn.clicked.connect(self.new_connection)
        conn_btn_layout.addWidget(self.new_conn_btn)
        
        self.edit_conn_btn = QPushButton("✏️ Edit")
        # self.edit_conn_btn.setObjectName("secondary")  <-- Removed to match New button style
        self.edit_conn_btn.clicked.connect(self.edit_connection)
        conn_btn_layout.addWidget(self.edit_conn_btn)
        
        self.delete_conn_btn = QPushButton("🗑️ Delete")
        self.delete_conn_btn.setObjectName("danger")
        self.delete_conn_btn.clicked.connect(self.delete_connection)
        conn_btn_layout.addWidget(self.delete_conn_btn)
        
        sidebar_layout.addLayout(conn_btn_layout)
        
        # Connect button
        self.connect_btn = QPushButton("🔌 Connect")
        self.connect_btn.setObjectName("success")
        self.connect_btn.clicked.connect(self.connect_to_r2)
        sidebar_layout.addWidget(self.connect_btn)
        
        sidebar_layout.addStretch()
        
        # Info section
        info_text = QLabel("R2 Client v1.0")
        info_text.setStyleSheet("color: #666666; font-size: 11px;")
        sidebar_layout.addWidget(info_text)
        
        main_layout.addWidget(sidebar)
        
        # Main content area
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(16)
        
        # Search bar and filter
        search_layout = QHBoxLayout()
        search_layout.setSpacing(12)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("파일 검색...")
        self.search_input.returnPressed.connect(self.do_search)
        self.search_input.setEnabled(False)
        search_layout.addWidget(self.search_input)
        
        self.search_btn = QPushButton("🔍 검색")
        self.search_btn.clicked.connect(self.do_search)
        self.search_btn.setEnabled(False)
        # self.search_btn.setFixedWidth(90)  <-- Removed fixed width
        search_layout.addWidget(self.search_btn)
        
        self.clear_search_btn = QPushButton("✖ Clear")
        self.clear_search_btn.setObjectName("secondary")
        self.clear_search_btn.clicked.connect(self.clear_search)
        self.clear_search_btn.setEnabled(False)
        # self.clear_search_btn.setFixedWidth(90) <-- Removed fixed width
        search_layout.addWidget(self.clear_search_btn)
        
        # Filter/Sort dropdown
        filter_label = QLabel("정렬:")
        filter_label.setStyleSheet("color: #666666;")
        search_layout.addWidget(filter_label)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "이름순",
            "용량 큰순",
            "용량 작은순", 
            "최신순",
            "오래된순"
        ])
        self.filter_combo.setFixedWidth(120)
        self.filter_combo.setEnabled(False)
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)
        search_layout.addWidget(self.filter_combo)
        
        content_layout.addLayout(search_layout)
        
        # Path navigation
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(12)
        
        self.back_btn = QPushButton("◀")
        self.back_btn.setFixedWidth(40)
        self.back_btn.clicked.connect(self.go_back)
        self.back_btn.setEnabled(False)
        self.back_btn.setObjectName("secondary")
        nav_layout.addWidget(self.back_btn)
        
        self.home_btn = QPushButton("🏠")
        self.home_btn.setFixedWidth(40)
        self.home_btn.clicked.connect(self.go_home)
        self.home_btn.setEnabled(False)
        self.home_btn.setObjectName("secondary")
        nav_layout.addWidget(self.home_btn)
        
        self.path_label = QLineEdit()
        self.path_label.setReadOnly(True)
        self.path_label.setPlaceholderText("Not connected")
        nav_layout.addWidget(self.path_label)
        
        self.refresh_btn = QPushButton("🔄")
        self.refresh_btn.setFixedWidth(40)
        self.refresh_btn.clicked.connect(self.refresh_view)
        self.refresh_btn.setEnabled(False)
        self.refresh_btn.setObjectName("secondary")
        nav_layout.addWidget(self.refresh_btn)
        
        content_layout.addLayout(nav_layout)
        
        # File tree
        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels(["Name", "Size", "Modified"])
        self.file_tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self.show_context_menu)
        
        # Custom sorting (folders first, then files)
        self.file_tree.setSortingEnabled(False)  # We handle sorting manually
        self.sort_column = 0
        self.sort_order = Qt.SortOrder.AscendingOrder
        
        # Set column widths
        header = self.file_tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.sectionClicked.connect(self.on_header_clicked)
        self.file_tree.setColumnWidth(1, 100)
        self.file_tree.setColumnWidth(2, 180)
        
        content_layout.addWidget(self.file_tree)
        
        # Bottom bar with selection info and pagination
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(12)
        
        # Selection info
        # Selection info
        self.selection_label = QLabel("0 items selected")
        self.selection_label.setStyleSheet("color: #868E96; padding: 4px;")
        bottom_layout.addWidget(self.selection_label)
        
        bottom_layout.addStretch()
        
        # Pagination controls
        self.prev_page_btn = QPushButton("◀ Prev")
        self.prev_page_btn.setObjectName("secondary")
        self.prev_page_btn.clicked.connect(self.prev_page)
        self.prev_page_btn.setEnabled(False)
        # self.prev_page_btn.setFixedWidth(80) <-- Removed fixed width
        bottom_layout.addWidget(self.prev_page_btn)
        
        self.page_label = QLabel("")
        self.page_label.setStyleSheet("color: #868E96; padding: 0 8px;")
        bottom_layout.addWidget(self.page_label)
        
        self.next_page_btn = QPushButton("Next ▶")
        self.next_page_btn.setObjectName("secondary")
        self.next_page_btn.clicked.connect(self.next_page)
        self.next_page_btn.setEnabled(False)
        # self.next_page_btn.setFixedWidth(80) <-- Removed fixed width
        bottom_layout.addWidget(self.next_page_btn)
        
        content_layout.addLayout(bottom_layout)
        
        # Connect selection changed
        self.file_tree.itemSelectionChanged.connect(self.on_selection_changed)
        
        main_layout.addWidget(content)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready - Drop files here to upload")
    
    def dragEnterEvent(self, event):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dragMoveEvent(self, event):
        """Handle drag move event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dropEvent(self, event):
        """Handle drop event - upload dropped files."""
        if not self.r2_client:
            QMessageBox.warning(self, "Not Connected", "Please connect to R2 first")
            return
        
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                files.append(path)
            elif os.path.isdir(path):
                # Add all files from directory
                for root, dirs, filenames in os.walk(path):
                    for filename in filenames:
                        files.append(os.path.join(root, filename))
        
        if not files:
            return
        
        event.acceptProposedAction()
        self.upload_dropped_files(files)
    
    def upload_dropped_files(self, files: list):
        """Upload files that were dropped."""
        # Check for duplicates first
        files_to_upload = self.check_duplicates_and_confirm(files)
        
        if not files_to_upload:
            return
        
        progress = QProgressDialog("Uploading files...", "Cancel", 0, len(files_to_upload), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        success_count = 0
        for i, file_path in enumerate(files_to_upload):
            if progress.wasCanceled():
                break
            
            file_name = os.path.basename(file_path)
            remote_key = self.current_path + file_name
            
            progress.setLabelText(f"Uploading {file_name}...")
            progress.setValue(i)
            QApplication.processEvents()
            
            success, message = self.r2_client.upload_file(file_path, remote_key)
            if success:
                success_count += 1
        
        progress.setValue(len(files_to_upload))
        self.refresh_view()
        self.status_bar.showMessage(f"Uploaded {success_count}/{len(files_to_upload)} files")
    
    def check_duplicates_and_confirm(self, files: list) -> list:
        """Check for duplicate files and ask user for confirmation."""
        duplicates = []
        non_duplicates = []
        
        self.status_bar.showMessage("Checking for duplicates...")
        QApplication.processEvents()
        
        for file_path in files:
            file_name = os.path.basename(file_path)
            remote_key = self.current_path + file_name
            
            if self.r2_client.object_exists(remote_key):
                duplicates.append(file_path)
            else:
                non_duplicates.append(file_path)
        
        if not duplicates:
            return files
        
        # Ask user what to do with duplicates
        dup_names = "\n".join([os.path.basename(f) for f in duplicates[:10]])
        if len(duplicates) > 10:
            dup_names += f"\n... 외 {len(duplicates) - 10}개"
        
        msg = QMessageBox(self)
        msg.setWindowTitle("중복 파일 확인")
        msg.setText(f"다음 {len(duplicates)}개의 파일이 이미 존재합니다:\n\n{dup_names}")
        msg.setInformativeText("어떻게 처리하시겠습니까?")
        
        overwrite_btn = msg.addButton("덮어쓰기", QMessageBox.ButtonRole.AcceptRole)
        skip_btn = msg.addButton("건너뛰기", QMessageBox.ButtonRole.RejectRole)
        cancel_btn = msg.addButton("취소", QMessageBox.ButtonRole.DestructiveRole)
        
        msg.exec()
        
        clicked = msg.clickedButton()
        
        if clicked == cancel_btn:
            return []
        elif clicked == skip_btn:
            return non_duplicates
        else:  # overwrite
            return files
    
    def load_connections(self):
        """Load saved connections into combo box."""
        self.connection_combo.clear()
        connections = self.db.get_all_connections()
        for conn in connections:
            self.connection_combo.addItem(conn['name'])
        
        if not connections:
            self.connection_combo.addItem("No connections saved")
            self.connection_combo.setEnabled(False)
            self.edit_conn_btn.setEnabled(False)
            self.delete_conn_btn.setEnabled(False)
            self.connect_btn.setEnabled(False)
        else:
            self.connection_combo.setEnabled(True)
            self.edit_conn_btn.setEnabled(True)
            self.delete_conn_btn.setEnabled(True)
            self.connect_btn.setEnabled(True)
    
    def on_connection_selected(self, name: str):
        """Handle connection selection change."""
        pass
    
    def new_connection(self):
        """Open dialog to create new connection."""
        dialog = ConnectionDialog(self)
        if dialog.exec():
            data = dialog.get_data()
            if data['name'] and data['account_id'] and data['access_key_id']:
                self.db.save_connection(**data)
                self.load_connections()
                # Select the new connection
                index = self.connection_combo.findText(data['name'])
                if index >= 0:
                    self.connection_combo.setCurrentIndex(index)
                self.status_bar.showMessage(f"Connection '{data['name']}' saved")
    
    def edit_connection(self):
        """Edit selected connection."""
        name = self.connection_combo.currentText()
        if name and name != "No connections saved":
            conn = self.db.get_connection(name)
            if conn:
                dialog = ConnectionDialog(self, conn)
                if dialog.exec():
                    data = dialog.get_data()
                    # If name changed, delete old one
                    if data['name'] != name:
                        self.db.delete_connection(name)
                    self.db.save_connection(**data)
                    self.load_connections()
                    self.status_bar.showMessage(f"Connection updated")
    
    def delete_connection(self):
        """Delete selected connection."""
        name = self.connection_combo.currentText()
        if name and name != "No connections saved":
            reply = QMessageBox.question(
                self, "Delete Connection",
                f"Are you sure you want to delete '{name}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.db.delete_connection(name)
                self.load_connections()
                self.status_bar.showMessage(f"Connection '{name}' deleted")
    
    def connect_to_r2(self):
        """Connect to R2 with selected connection."""
        name = self.connection_combo.currentText()
        if not name or name == "No connections saved":
            return
        
        conn = self.db.get_connection(name)
        if not conn:
            return
        
        # Show loading dialog
        self.loading_dialog = LoadingDialog(self, "Connecting to R2...")
        self.loading_dialog.show()
        
        # Create client
        self.r2_client = R2Client(
            account_id=conn['account_id'],
            access_key_id=conn['access_key_id'],
            secret_access_key=conn['secret_access_key'],
            bucket_name=conn['bucket_name'],
            endpoint_url=conn.get('endpoint_url') # Use .get() for optional endpoint_url
        )
        
        # Test connection in thread
        self.worker = WorkerThread(self.r2_client.test_connection)
        self.worker.finished.connect(self.on_connect_finished)
        self.worker.start()
    
    def on_connect_finished(self, success, message):
        """Handle connection result."""
        self.loading_dialog.close()
        
        if success:
            self.path_label.setText("/")
            self.current_path = ""
            self.path_history = []
            
            # Enable controls
            self.enable_actions(True)
            
            # Update last used
            self.db.update_last_used(self.connection_combo.currentText())
            self.load_connections()
            
            self.status_bar.showMessage(f"Connected to {self.r2_client.bucket_name}")
            self.refresh_view()
        else:
            QMessageBox.critical(self, "Connection Failed", message)
            self.r2_client = None
            self.status_bar.showMessage("Connection failed")
            self.enable_actions(False)
    
    def enable_actions(self, enabled: bool):
        """Enable or disable action buttons."""
        self.refresh_btn.setEnabled(enabled)
        self.back_btn.setEnabled(enabled and len(self.path_history) > 0)
        self.home_btn.setEnabled(enabled and self.current_path != "")
        self.search_input.setEnabled(enabled)
        self.search_btn.setEnabled(enabled)
        self.clear_search_btn.setEnabled(enabled)
        self.filter_combo.setEnabled(enabled)
    
    def on_filter_changed(self, index: int):
        """Handle filter dropdown change."""
        if not self.r2_client:
            return
        
        # Map filter index to sort column and order
        # 0: 이름순, 1: 용량 큰순, 2: 용량 작은순, 3: 최신순, 4: 오래된순
        if index == 0:  # 이름순
            self.sort_column = 0
            self.sort_order = Qt.SortOrder.AscendingOrder
        elif index == 1:  # 용량 큰순
            self.sort_column = 1
            self.sort_order = Qt.SortOrder.DescendingOrder
        elif index == 2:  # 용량 작은순
            self.sort_column = 1
            self.sort_order = Qt.SortOrder.AscendingOrder
        elif index == 3:  # 최신순
            self.sort_column = 2
            self.sort_order = Qt.SortOrder.DescendingOrder
        elif index == 4:  # 오래된순
            self.sort_column = 2
            self.sort_order = Qt.SortOrder.AscendingOrder
        
        self.sort_items()
        self.update_header_labels()
    
    def on_selection_changed(self):
        """Handle selection change in file tree."""
        count = len(self.file_tree.selectedItems())
        self.selection_label.setText(f"{count} item{'s' if count != 1 else ''} selected")
    
    def on_header_clicked(self, column: int):
        """Handle header click for sorting."""
        # Toggle sort order if same column, otherwise ascending
        if column == self.sort_column:
            self.sort_order = (Qt.SortOrder.DescendingOrder 
                              if self.sort_order == Qt.SortOrder.AscendingOrder 
                              else Qt.SortOrder.AscendingOrder)
        else:
            self.sort_column = column
            self.sort_order = Qt.SortOrder.AscendingOrder
        
        self.sort_items()
        self.update_header_labels()
    
    def update_header_labels(self):
        """Update header labels with sort indicator."""
        base_labels = ["Name", "Size", "Modified"]
        for i, label in enumerate(base_labels):
            if i == self.sort_column:
                arrow = "▲" if self.sort_order == Qt.SortOrder.AscendingOrder else "▼"
                self.file_tree.headerItem().setText(i, f"{label} {arrow}")
            else:
                self.file_tree.headerItem().setText(i, label)
    
    def sort_items(self):
        """Sort items in the tree - folders first, then files."""
        if self.file_tree.topLevelItemCount() == 0:
            return
            
        # Collect all items
        items = []
        while self.file_tree.topLevelItemCount() > 0:
            items.append(self.file_tree.takeTopLevelItem(0))
        
        # Separate folders and files
        folders = [item for item in items if item.data(0, Qt.ItemDataRole.UserRole) and item.data(0, Qt.ItemDataRole.UserRole).get('type') == 'folder']
        files = [item for item in items if item.data(0, Qt.ItemDataRole.UserRole) and item.data(0, Qt.ItemDataRole.UserRole).get('type') == 'file']
        
        # Sort based on column
        reverse = self.sort_order == Qt.SortOrder.DescendingOrder
        
        if self.sort_column == 0:  # Name
            folders.sort(key=lambda x: x.data(0, Qt.ItemDataRole.UserRole).get('name', '').lower(), reverse=reverse)
            files.sort(key=lambda x: x.data(0, Qt.ItemDataRole.UserRole).get('name', '').lower(), reverse=reverse)
        elif self.sort_column == 1:  # Size
            files.sort(key=lambda x: x.data(0, Qt.ItemDataRole.UserRole).get('size', 0), reverse=reverse)
        elif self.sort_column == 2:  # Modified
            files.sort(key=lambda x: x.data(0, Qt.ItemDataRole.UserRole).get('last_modified', datetime.min), reverse=reverse)
        
        # Re-add items: folders first, then files
        for item in folders:
            self.file_tree.addTopLevelItem(item)
        for item in files:
            self.file_tree.addTopLevelItem(item)
    
    def refresh_view(self, reset_pagination: bool = True):
        """Refresh the file listing."""
        if not self.r2_client:
            return
        
        if reset_pagination:
            self.current_token = None
            self.token_history = []
            # Count total items for pagination info
            self.status_bar.showMessage("Counting items...")
            QApplication.processEvents()
            self.total_items = self.r2_client.count_objects(self.current_path)
        
        self.is_search_mode = False
        self.status_bar.showMessage("Loading...")
        self.file_tree.clear()
        QApplication.processEvents()
        
        result = self.r2_client.list_objects(
            self.current_path, 
            continuation_token=self.current_token
        )
        
        if result['error']:
            QMessageBox.warning(self, "Error", result['error'])
            self.status_bar.showMessage("Error loading files")
            return
        
        # Store next token for pagination
        self.next_token = result.get('next_token')
        
        # Add folders
        for folder in result['folders']:
            item = QTreeWidgetItem()
            item.setText(0, f"📁 {folder['name']}")
            item.setText(1, "—")
            item.setText(2, "—")
            item.setData(0, Qt.ItemDataRole.UserRole, folder)
            self.file_tree.addTopLevelItem(item)
        
        # Add files
        for file in result['files']:
            item = QTreeWidgetItem()
            item.setText(0, f"📄 {file['name']}")
            item.setText(1, format_size(file['size']))
            item.setText(2, file['last_modified'].strftime("%Y-%m-%d %H:%M:%S"))
            item.setData(0, Qt.ItemDataRole.UserRole, file)
            self.file_tree.addTopLevelItem(item)
        
        # Update path display
        self.path_label.setText(f"/{self.current_path}" if self.current_path else "/")
        self.back_btn.setEnabled(len(self.path_history) > 0)
        self.home_btn.setEnabled(self.current_path != "")
        
        # Update pagination controls
        has_prev = len(self.token_history) > 0
        has_next = result.get('is_truncated', False)
        self.prev_page_btn.setEnabled(has_prev)
        self.next_page_btn.setEnabled(has_next)
        
        page_num = len(self.token_history) + 1
        total_pages = max(1, (self.total_items + self.items_per_page - 1) // self.items_per_page)
        
        if total_pages > 1:
            self.page_label.setText(f"Page {page_num} / {total_pages}")
        else:
            self.page_label.setText("")
        
        current_items = len(result['folders']) + len(result['files'])
        self.status_bar.showMessage(f"{current_items} items (Total: {self.total_items})")
    
    def next_page(self):
        """Load next page of results."""
        if not self.r2_client or not hasattr(self, 'next_token') or not self.next_token:
            return
        
        # Save current token for going back
        self.token_history.append(self.current_token)
        self.current_token = self.next_token
        self.refresh_view(reset_pagination=False)
    
    def prev_page(self):
        """Load previous page of results."""
        if not self.r2_client or not self.token_history:
            return
        
        self.current_token = self.token_history.pop()
        self.refresh_view(reset_pagination=False)
    
    def do_search(self):
        """Execute search."""
        if not self.r2_client:
            return
        
        search_term = self.search_input.text().strip()
        if not search_term:
            return
        
        self.is_search_mode = True
        self.file_tree.clear()
        
        # Show loading dialog
        progress = QProgressDialog(f"Searching for '{search_term}'...", "Cancel", 0, 0, self)
        progress.setWindowTitle("Searching")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.show()
        QApplication.processEvents()
        
        result = self.r2_client.search_objects(search_term, self.current_path)
        
        progress.close()
        
        if result['error']:
            QMessageBox.warning(self, "Error", result['error'])
            self.status_bar.showMessage("Search error")
            return
        
        # Add files from search results
        for file in result['files']:
            item = QTreeWidgetItem()
            # Show full path in search mode
            item.setText(0, f"📄 {file['key']}")
            item.setText(1, format_size(file['size']))
            item.setText(2, file['last_modified'].strftime("%Y-%m-%d %H:%M:%S"))
            item.setData(0, Qt.ItemDataRole.UserRole, file)
            self.file_tree.addTopLevelItem(item)
        
        # Update UI
        self.path_label.setText(f"Search: {search_term}")
        self.prev_page_btn.setEnabled(False)
        self.next_page_btn.setEnabled(False)
        self.page_label.setText("")
        
        self.status_bar.showMessage(f"Found {result['total']} files")
    
    def clear_search(self):
        """Clear search and return to normal view."""
        self.search_input.clear()
        self.is_search_mode = False
        self.refresh_view()
    
    def on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle double-click on item."""
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        
        if data['type'] == 'folder':
            self.path_history.append(self.current_path)
            self.current_path = data['key']
            self.refresh_view()
        elif data['type'] == 'file':
            self.download_and_open_file(data)
    
    def download_and_open_file(self, file_data: dict):
        """Download file to temp directory and open it."""
        if not self.r2_client:
            return
        
        self.status_bar.showMessage(f"Downloading {file_data['name']}...")
        QApplication.processEvents()
        
        # Create temp file with original extension
        temp_dir = tempfile.gettempdir()
        local_path = os.path.join(temp_dir, file_data['name'])
        
        success, message = self.r2_client.download_file(file_data['key'], local_path)
        
        if success:
            self.status_bar.showMessage(f"Opening {file_data['name']}...")
            try:
                # Open file with default application
                if sys.platform == 'darwin':  # macOS
                    subprocess.run(['open', local_path], check=True)
                elif sys.platform == 'win32':  # Windows
                    os.startfile(local_path)
                else:  # Linux
                    subprocess.run(['xdg-open', local_path], check=True)
                self.status_bar.showMessage(f"Opened {file_data['name']}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to open file: {str(e)}")
        else:
            QMessageBox.warning(self, "Download Error", message)
    
    def go_back(self):
        """Go to previous directory."""
        if self.path_history:
            self.current_path = self.path_history.pop()
            self.refresh_view()
    
    def go_home(self):
        """Go to root directory."""
        self.path_history.append(self.current_path)
        self.current_path = ""
        self.refresh_view()
    
    def show_context_menu(self, position):
        """Show context menu for file tree."""
        if not self.r2_client:
            return
        
        menu = QMenu()
        
        # New folder action (always available)

        # New folder action (always available, if no item selected or right-click on background)
        if not selected:
            new_folder_action = menu.addAction("New Folder")
            new_folder_action.triggered.connect(self.create_folder)
            upload_action = menu.addAction("Upload Files")
            upload_action.triggered.connect(self.upload_files)
            menu.addSeparator()
        
        # Actions for selected items
        if selected:
            download_action = QAction("Download", self)
            download_action.triggered.connect(self.download_selected)
            menu.addAction(download_action)
            
            # Copy Public URL (only for single file selection)
            if len(selected) == 1:
                item = selected[0]
                data = item.data(0, Qt.ItemDataRole.UserRole)
                if data and data['type'] == 'file':
                    copy_url_action = QAction("Copy Public URL", self)
                    copy_url_action.triggered.connect(lambda: self.copy_public_url(data))
                    menu.addAction(copy_url_action)
            
            menu.addSeparator()
            
            rename_action = QAction("Rename", self)
            rename_action.triggered.connect(self.rename_selected) # Changed to rename_selected
            rename_action.setEnabled(len(selected) == 1) # Enable only for single selection
            menu.addAction(rename_action)
            
            delete_action = QAction("Delete", self)
            delete_action.triggered.connect(self.delete_selected)
            menu.addAction(delete_action)
        
        if menu.actions(): # Only show menu if there are actions
            menu.exec(self.file_tree.viewport().mapToGlobal(position))
    
    def copy_public_url(self, file_data):
        """Copy the public URL of the file to clipboard."""
        conn_name = self.connection_combo.currentText()
        if not conn_name:
            return
            
        conn = self.db.get_connection(conn_name)
        if not conn or not conn.get('public_domain'):
            QMessageBox.warning(self, "No Public Domain", 
                              "Please configure a Public Domain in the connection settings first.")
            return
            
        public_domain = conn['public_domain'].rstrip('/')
        file_key = file_data['key']
        
        # Construct URL
        url = f"https://{public_domain}/{file_key}"
        
        clipboard = QApplication.clipboard()
        clipboard.setText(url)
        
        self.status_bar.showMessage("Public URL copied to clipboard")
    
    def rename_selected(self):
        """Rename the selected item."""
        if not self.r2_client:
            return
        
        selected = self.file_tree.selectedItems()
        if len(selected) != 1:
            return
        
        item = selected[0]
        data = item.data(0, Qt.ItemDataRole.UserRole)
        old_name = data['name']
        old_key = data['key']
        
        new_name, ok = QInputDialog.getText(
            self, "Rename", "Enter new name:",
            text=old_name
        )
        
        if not ok or not new_name or new_name == old_name:
            return
        
        # Calculate new key
        if data['type'] == 'folder':
            # For folders, replace the folder name in the path
            parent_path = old_key.rstrip('/').rsplit('/', 1)
            if len(parent_path) > 1:
                new_key = parent_path[0] + '/' + new_name + '/'
            else:
                new_key = new_name + '/'
            
            # Rename folder by copying all contents
            self.status_bar.showMessage("Renaming folder...")
            QApplication.processEvents()
            
            try:
                # List all objects in the folder
                objects = list(self.r2_client.list_all_objects_recursive(old_key))
                
                for obj in objects:
                    obj_old_key = obj['key']
                    obj_new_key = new_key + obj_old_key[len(old_key):]
                    
                    # Copy object to new location
                    self.r2_client.s3.copy_object(
                        Bucket=self.r2_client.bucket_name,
                        CopySource={'Bucket': self.r2_client.bucket_name, 'Key': obj_old_key},
                        Key=obj_new_key
                    )
                    # Delete old object
                    self.r2_client.delete_object(obj_old_key)
                
                self.refresh_view()
                self.status_bar.showMessage(f"Renamed to '{new_name}'")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Rename failed: {str(e)}")
        else:
            # For files
            parent_path = old_key.rsplit('/', 1)
            if len(parent_path) > 1:
                new_key = parent_path[0] + '/' + new_name
            else:
                new_key = new_name
            
            self.status_bar.showMessage("Renaming file...")
            QApplication.processEvents()
            
            try:
                # Copy to new location
                self.r2_client.s3.copy_object(
                    Bucket=self.r2_client.bucket_name,
                    CopySource={'Bucket': self.r2_client.bucket_name, 'Key': old_key},
                    Key=new_key
                )
                # Delete old file
                self.r2_client.delete_object(old_key)
                
                self.refresh_view()
                self.status_bar.showMessage(f"Renamed to '{new_name}'")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Rename failed: {str(e)}")
    
    def upload_files(self):
        """Upload files to current directory."""
        if not self.r2_client:
            return
        
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Files to Upload", "",
            "All Files (*.*)"
        )
        
        if not files:
            return
        
        # Check for duplicates first
        files_to_upload = self.check_duplicates_and_confirm(files)
        
        if not files_to_upload:
            return
        
        progress = QProgressDialog("Uploading files...", "Cancel", 0, len(files_to_upload), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        success_count = 0
        for i, file_path in enumerate(files_to_upload):
            if progress.wasCanceled():
                break
            
            file_name = os.path.basename(file_path)
            remote_key = self.current_path + file_name
            
            progress.setLabelText(f"Uploading {file_name}...")
            progress.setValue(i)
            QApplication.processEvents()
            
            success, message = self.r2_client.upload_file(file_path, remote_key)
            if success:
                success_count += 1
            else:
                QMessageBox.warning(self, "Upload Error", f"Failed to upload {file_name}: {message}")
        
        progress.setValue(len(files_to_upload))
        self.refresh_view()
        self.status_bar.showMessage(f"Uploaded {success_count}/{len(files_to_upload)} files")
    
    def create_folder(self):
        """Create a new folder."""
        if not self.r2_client:
            return
        
        name, ok = QInputDialog.getText(
            self, "New Folder", "Enter folder name:"
        )
        
        if ok and name:
            folder_path = self.current_path + name + "/"
            success, message = self.r2_client.create_folder(folder_path)
            if success:
                self.refresh_view()
                self.status_bar.showMessage(f"Folder '{name}' created")
            else:
                QMessageBox.warning(self, "Error", message)
    
    def download_selected(self):
        """Download selected items."""
        if not self.r2_client:
            return
        
        selected = self.file_tree.selectedItems()
        if not selected:
            QMessageBox.information(self, "No Selection", "Please select files to download")
            return
        
        # Get all files to download
        files_to_download = []
        for item in selected:
            data = item.data(0, Qt.ItemDataRole.UserRole)
            if data['type'] == 'file':
                files_to_download.append(data)
            else:
                # It's a folder - get all files recursively
                for obj in self.r2_client.list_all_objects_recursive(data['key']):
                    files_to_download.append({
                        'key': obj['key'],
                        'name': obj['key'].split('/')[-1],
                        'type': 'file'
                    })
        
        if not files_to_download:
            QMessageBox.information(self, "No Files", "No files to download")
            return
        
        # If multiple files, offer to download as ZIP
        if len(files_to_download) > 1:
            reply = QMessageBox.question(
                self, "Multiple Files",
                f"Download {len(files_to_download)} files as ZIP?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.download_as_zip(files_to_download)
                return
        
        # Download single file or multiple files individually
        if len(files_to_download) == 1:
            save_path, _ = QFileDialog.getSaveFileName(
                self, "Save File",
                files_to_download[0]['name']
            )
            if save_path:
                self.download_single_file(files_to_download[0]['key'], save_path)
        else:
            folder = QFileDialog.getExistingDirectory(self, "Select Download Folder")
            if folder:
                self.download_multiple_files(files_to_download, folder)
    
    def download_single_file(self, remote_key: str, local_path: str):
        """Download a single file."""
        self.status_bar.showMessage("Downloading...")
        QApplication.processEvents()
        
        # Download without progress callback to avoid threading issues
        success, message = self.r2_client.download_file(remote_key, local_path)
        
        if success:
            self.status_bar.showMessage("Download completed")
        else:
            QMessageBox.warning(self, "Error", message)
    
    def download_multiple_files(self, files: list, folder: str):
        """Download multiple files to a folder."""
        progress = QProgressDialog("Downloading files...", "Cancel", 0, len(files), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        success_count = 0
        for i, file in enumerate(files):
            if progress.wasCanceled():
                break
            
            progress.setLabelText(f"Downloading {file['name']}...")
            progress.setValue(i)
            
            local_path = os.path.join(folder, file['name'])
            success, _ = self.r2_client.download_file(file['key'], local_path)
            if success:
                success_count += 1
        
        progress.setValue(len(files))
        self.status_bar.showMessage(f"Downloaded {success_count}/{len(files)} files")
    
    def download_as_zip(self, files: list):
        """Download multiple files as a ZIP archive."""
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save ZIP File",
            "download.zip",
            "ZIP Files (*.zip)"
        )
        
        if not save_path:
            return
        
        progress = QProgressDialog("Creating ZIP...", "Cancel", 0, len(files), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            success_count = 0
            for i, file in enumerate(files):
                if progress.wasCanceled():
                    break
                
                progress.setLabelText(f"Downloading {file['name']}...")
                progress.setValue(i)
                
                # Preserve folder structure in temp dir
                relative_path = file['key']
                if self.current_path and relative_path.startswith(self.current_path):
                    relative_path = relative_path[len(self.current_path):]
                
                local_path = os.path.join(temp_dir, relative_path)
                Path(local_path).parent.mkdir(parents=True, exist_ok=True)
                
                success, _ = self.r2_client.download_file(file['key'], local_path)
                if success:
                    success_count += 1
            
            # Create ZIP
            progress.setLabelText("Creating ZIP archive...")
            with zipfile.ZipFile(save_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files_in_dir in os.walk(temp_dir):
                    for file in files_in_dir:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, temp_dir)
                        zipf.write(file_path, arcname)
        
        progress.setValue(len(files))
        self.status_bar.showMessage(f"ZIP created with {success_count} files")
    
    def delete_selected(self):
        """Delete selected items."""
        if not self.r2_client:
            return
        
        selected = self.file_tree.selectedItems()
        if not selected:
            QMessageBox.information(self, "No Selection", "Please select items to delete")
            return
        
        reply = QMessageBox.warning(
            self, "Confirm Delete",
            f"Are you sure you want to delete {len(selected)} item(s)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        progress = QProgressDialog("Deleting...", "Cancel", 0, len(selected), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        success_count = 0
        for i, item in enumerate(selected):
            if progress.wasCanceled():
                break
            
            data = item.data(0, Qt.ItemDataRole.UserRole)
            progress.setLabelText(f"Deleting {data['name']}...")
            progress.setValue(i)
            
            if data['type'] == 'folder':
                success, _ = self.r2_client.delete_folder(data['key'])
            else:
                success, _ = self.r2_client.delete_object(data['key'])
            
            if success:
                success_count += 1
        
        progress.setValue(len(selected))
        self.refresh_view()
        self.status_bar.showMessage(f"Deleted {success_count}/{len(selected)} items")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
