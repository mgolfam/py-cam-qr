"""Tkinter-based view components for the QR code scanner.

This module contains all UI components using Tkinter. Views are
responsible only for displaying data and forwarding user events
to the presenter. They contain no business logic.
"""

import logging
import tkinter as tk
from tkinter import scrolledtext
from typing import Callable, List, Optional

from application.dtos import QRCodeDTO

logger = logging.getLogger(__name__)


class MainView:
    """Main application window view.

    Provides the complete UI layout including camera display area,
    QR code list, detail display, and control buttons.
    """

    WINDOW_TITLE: str = "QR Code Scanner - Professional Edition"
    WINDOW_MIN_WIDTH: int = 900
    WINDOW_MIN_HEIGHT: int = 650
    CAMERA_DISPLAY_WIDTH: int = 480
    CAMERA_DISPLAY_HEIGHT: int = 360
    LIST_WIDTH: int = 50
    LIST_HEIGHT: int = 12
    DETAIL_HEIGHT: int = 8
    BG_COLOR: str = "#f0f0f0"
    HEADER_BG: str = "#2c3e50"
    HEADER_FG: str = "#ffffff"
    BUTTON_BG: str = "#3498db"
    BUTTON_FG: str = "#ffffff"
    BUTTON_ACTIVE_BG: str = "#2980b9"
    STOP_BUTTON_BG: str = "#e74c3c"
    STOP_BUTTON_ACTIVE_BG: str = "#c0392b"
    CLEAR_BUTTON_BG: str = "#e67e22"
    CLEAR_BUTTON_ACTIVE_BG: str = "#d35400"

    def __init__(self, root: tk.Tk) -> None:
        """Initialize the main view.

        Args:
            root: The Tkinter root window.
        """
        self._root = root
        self._setup_window()
        self._create_widgets()

        # Callbacks
        self._on_start_camera: Optional[Callable[[], None]] = None
        self._on_stop_camera: Optional[Callable[[], None]] = None
        self._on_code_selected: Optional[Callable[[int], None]] = None
        self._on_copy: Optional[Callable[[], None]] = None
        self._on_clear: Optional[Callable[[], None]] = None
        self._on_close: Optional[Callable[[], None]] = None

    @property
    def root(self) -> tk.Tk:
        """Get the Tkinter root window.

        Returns:
            The root Tk instance.
        """
        return self._root

    def _setup_window(self) -> None:
        """Configure the main window properties."""
        self._root.title(self.WINDOW_TITLE)
        self._root.minsize(self.WINDOW_MIN_WIDTH, self.WINDOW_MIN_HEIGHT)
        self._root.configure(bg=self.BG_COLOR)
        self._root.protocol("WM_DELETE_WINDOW", self._handle_close)

    def _create_widgets(self) -> None:
        """Create all UI widgets and layout."""
        self._create_header()
        self._create_main_content()
        self._create_status_bar()

    def _create_header(self) -> None:
        """Create the application header bar."""
        header_frame = tk.Frame(
            self._root, bg=self.HEADER_BG, height=50
        )
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        title_label = tk.Label(
            header_frame,
            text="QR Code Scanner",
            font=("Helvetica", 16, "bold"),
            bg=self.HEADER_BG,
            fg=self.HEADER_FG,
        )
        title_label.pack(side=tk.LEFT, padx=15, pady=10)

        subtitle_label = tk.Label(
            header_frame,
            text="Professional Edition",
            font=("Helvetica", 10),
            bg=self.HEADER_BG,
            fg="#bdc3c7",
        )
        subtitle_label.pack(side=tk.LEFT, pady=10)

    def _create_main_content(self) -> None:
        """Create the main content area with left and right panels."""
        content_frame = tk.Frame(self._root, bg=self.BG_COLOR)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Left panel: camera display
        self._create_left_panel(content_frame)

        # Right panel: codes list and details
        self._create_right_panel(content_frame)

    def _create_left_panel(self, parent: tk.Frame) -> None:
        """Create the left panel with camera display and controls.

        Args:
            parent: The parent frame.
        """
        left_frame = tk.Frame(parent, bg=self.BG_COLOR)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5))

        # Camera display
        camera_label_frame = tk.LabelFrame(
            left_frame,
            text="Camera Feed",
            font=("Helvetica", 10, "bold"),
            bg=self.BG_COLOR,
        )
        camera_label_frame.pack(fill=tk.BOTH, pady=(0, 5))

        self._camera_canvas = tk.Canvas(
            camera_label_frame,
            width=self.CAMERA_DISPLAY_WIDTH,
            height=self.CAMERA_DISPLAY_HEIGHT,
            bg="black",
            highlightthickness=0,
        )
        self._camera_canvas.pack(padx=5, pady=5)

        # Draw initial "No Camera" text
        self._camera_canvas.create_text(
            self.CAMERA_DISPLAY_WIDTH // 2,
            self.CAMERA_DISPLAY_HEIGHT // 2,
            text="Camera Off\nClick 'Start Camera' to begin",
            fill="white",
            font=("Helvetica", 14),
            justify=tk.CENTER,
            tags="placeholder",
        )

        # Camera control buttons
        button_frame = tk.Frame(left_frame, bg=self.BG_COLOR)
        button_frame.pack(fill=tk.X, pady=5)

        self._start_button = tk.Button(
            button_frame,
            text="Start Camera",
            font=("Helvetica", 10, "bold"),
            bg=self.BUTTON_BG,
            fg=self.BUTTON_FG,
            activebackground=self.BUTTON_ACTIVE_BG,
            activeforeground=self.BUTTON_FG,
            relief=tk.FLAT,
            padx=15,
            pady=5,
            command=self._handle_start_camera,
        )
        self._start_button.pack(side=tk.LEFT, padx=(0, 5))

        self._stop_button = tk.Button(
            button_frame,
            text="Stop Camera",
            font=("Helvetica", 10, "bold"),
            bg=self.STOP_BUTTON_BG,
            fg=self.BUTTON_FG,
            activebackground=self.STOP_BUTTON_ACTIVE_BG,
            activeforeground=self.BUTTON_FG,
            relief=tk.FLAT,
            padx=15,
            pady=5,
            state=tk.DISABLED,
            command=self._handle_stop_camera,
        )
        self._stop_button.pack(side=tk.LEFT)

    def _create_right_panel(self, parent: tk.Frame) -> None:
        """Create the right panel with code list and detail view.

        Args:
            parent: The parent frame.
        """
        right_frame = tk.Frame(parent, bg=self.BG_COLOR)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # Code list
        list_label_frame = tk.LabelFrame(
            right_frame,
            text="Detected Codes",
            font=("Helvetica", 10, "bold"),
            bg=self.BG_COLOR,
        )
        list_label_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        list_container = tk.Frame(list_label_frame, bg=self.BG_COLOR)
        list_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._code_listbox = tk.Listbox(
            list_container,
            width=self.LIST_WIDTH,
            height=self.LIST_HEIGHT,
            font=("Courier", 10),
            selectmode=tk.SINGLE,
            yscrollcommand=scrollbar.set,
            activestyle="none",
            selectbackground="#3498db",
            selectforeground="white",
        )
        self._code_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._code_listbox.bind("<<ListboxSelect>>", self._handle_list_selection)
        scrollbar.config(command=self._code_listbox.yview)

        # Action buttons
        action_frame = tk.Frame(right_frame, bg=self.BG_COLOR)
        action_frame.pack(fill=tk.X, pady=5)

        self._copy_button = tk.Button(
            action_frame,
            text="Copy Selected",
            font=("Helvetica", 10),
            bg=self.BUTTON_BG,
            fg=self.BUTTON_FG,
            activebackground=self.BUTTON_ACTIVE_BG,
            activeforeground=self.BUTTON_FG,
            relief=tk.FLAT,
            padx=10,
            pady=3,
            state=tk.DISABLED,
            command=self._handle_copy,
        )
        self._copy_button.pack(side=tk.LEFT, padx=(0, 5))

        self._clear_button = tk.Button(
            action_frame,
            text="Clear List",
            font=("Helvetica", 10),
            bg=self.CLEAR_BUTTON_BG,
            fg=self.BUTTON_FG,
            activebackground=self.CLEAR_BUTTON_ACTIVE_BG,
            activeforeground=self.BUTTON_FG,
            relief=tk.FLAT,
            padx=10,
            pady=3,
            command=self._handle_clear,
        )
        self._clear_button.pack(side=tk.LEFT)

        # Detail display
        detail_label_frame = tk.LabelFrame(
            right_frame,
            text="Code Content",
            font=("Helvetica", 10, "bold"),
            bg=self.BG_COLOR,
        )
        detail_label_frame.pack(fill=tk.BOTH, pady=(0, 5))

        self._detail_text = scrolledtext.ScrolledText(
            detail_label_frame,
            height=self.DETAIL_HEIGHT,
            font=("Courier", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg="white",
        )
        self._detail_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def _create_status_bar(self) -> None:
        """Create the status bar at the bottom of the window."""
        status_frame = tk.Frame(
            self._root, bg="#ecf0f1", height=25, relief=tk.SUNKEN, bd=1
        )
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)

        self._status_label = tk.Label(
            status_frame,
            text="Ready - Click 'Start Camera' to begin scanning",
            font=("Helvetica", 9),
            bg="#ecf0f1",
            fg="#7f8c8d",
            anchor=tk.W,
        )
        self._status_label.pack(fill=tk.X, padx=10)

    # --- Public methods for updating the view ---

    def update_camera_frame(self, photo_image: tk.PhotoImage) -> None:
        """Update the camera display with a new frame.

        Args:
            photo_image: The Tkinter PhotoImage to display.
        """
        self._camera_canvas.delete("all")
        self._camera_canvas.create_image(
            self.CAMERA_DISPLAY_WIDTH // 2,
            self.CAMERA_DISPLAY_HEIGHT // 2,
            image=photo_image,
            anchor=tk.CENTER,
        )
        # Keep a reference to prevent garbage collection
        self._camera_canvas._photo_ref = photo_image  # type: ignore[attr-defined]

    def update_code_list(self, codes: List[QRCodeDTO]) -> None:
        """Update the QR code list display.

        Args:
            codes: The list of QR code DTOs to display.
        """
        self._code_listbox.delete(0, tk.END)
        for code in codes:
            display_text = f"[{code.timestamp}] {code.short_display}"
            self._code_listbox.insert(tk.END, display_text)

    def show_code_detail(self, code: QRCodeDTO) -> None:
        """Display the full content of a selected QR code.

        Args:
            code: The QR code DTO to display.
        """
        self._detail_text.config(state=tk.NORMAL)
        self._detail_text.delete("1.0", tk.END)
        self._detail_text.insert(
            tk.END,
            f"Type: {code.code_type}\n"
            f"Time: {code.timestamp}\n"
            f"{'=' * 40}\n"
            f"{code.data}",
        )
        self._detail_text.config(state=tk.DISABLED)
        self._copy_button.config(state=tk.NORMAL)

    def clear_detail(self) -> None:
        """Clear the detail display area."""
        self._detail_text.config(state=tk.NORMAL)
        self._detail_text.delete("1.0", tk.END)
        self._detail_text.config(state=tk.DISABLED)
        self._copy_button.config(state=tk.DISABLED)

    def update_status(self, message: str) -> None:
        """Update the status bar message.

        Args:
            message: The status message to display.
        """
        self._status_label.config(text=message)

    def set_camera_started(self) -> None:
        """Update UI state when camera starts."""
        self._start_button.config(state=tk.DISABLED)
        self._stop_button.config(state=tk.NORMAL)
        self._camera_canvas.delete("placeholder")

    def set_camera_stopped(self) -> None:
        """Update UI state when camera stops."""
        self._start_button.config(state=tk.NORMAL)
        self._stop_button.config(state=tk.DISABLED)
        self._camera_canvas.delete("all")
        self._camera_canvas.create_text(
            self.CAMERA_DISPLAY_WIDTH // 2,
            self.CAMERA_DISPLAY_HEIGHT // 2,
            text="Camera Off\nClick 'Start Camera' to begin",
            fill="white",
            font=("Helvetica", 14),
            justify=tk.CENTER,
            tags="placeholder",
        )

    # --- Callback setters ---

    def set_on_start_camera(self, callback: Callable[[], None]) -> None:
        """Set the callback for the Start Camera button.

        Args:
            callback: Function to call when Start is clicked.
        """
        self._on_start_camera = callback

    def set_on_stop_camera(self, callback: Callable[[], None]) -> None:
        """Set the callback for the Stop Camera button.

        Args:
            callback: Function to call when Stop is clicked.
        """
        self._on_stop_camera = callback

    def set_on_code_selected(self, callback: Callable[[int], None]) -> None:
        """Set the callback for code list selection.

        Args:
            callback: Function called with the selected index.
        """
        self._on_code_selected = callback

    def set_on_copy(self, callback: Callable[[], None]) -> None:
        """Set the callback for the Copy button.

        Args:
            callback: Function to call when Copy is clicked.
        """
        self._on_copy = callback

    def set_on_clear(self, callback: Callable[[], None]) -> None:
        """Set the callback for the Clear button.

        Args:
            callback: Function to call when Clear is clicked.
        """
        self._on_clear = callback

    def set_on_close(self, callback: Callable[[], None]) -> None:
        """Set the callback for the window close event.

        Args:
            callback: Function to call when window is closed.
        """
        self._on_close = callback

    # --- Internal event handlers ---

    def _handle_start_camera(self) -> None:
        """Handle Start Camera button click."""
        if self._on_start_camera:
            self._on_start_camera()

    def _handle_stop_camera(self) -> None:
        """Handle Stop Camera button click."""
        if self._on_stop_camera:
            self._on_stop_camera()

    def _handle_list_selection(self, event: tk.Event) -> None:
        """Handle list selection event.

        Args:
            event: The Tkinter event object.
        """
        selection = self._code_listbox.curselection()
        if selection and self._on_code_selected:
            self._on_code_selected(selection[0])

    def _handle_copy(self) -> None:
        """Handle Copy button click."""
        if self._on_copy:
            self._on_copy()

    def _handle_clear(self) -> None:
        """Handle Clear button click."""
        if self._on_clear:
            self._on_clear()

    def _handle_close(self) -> None:
        """Handle window close event."""
        if self._on_close:
            self._on_close()
        else:
            self._root.destroy()
