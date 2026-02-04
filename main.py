"""QR Code Scanner - Professional Edition.

Main application entry point that orchestrates all components.
Sets up the dependency injection container, creates the UI,
wires callbacks, and manages the application lifecycle.

Usage:
    python main.py [--camera INDEX] [--width WIDTH] [--height HEIGHT]
"""

import argparse
import logging
import sys
import tkinter as tk
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageTk

from domain.entities import DetectionResult
from infrastructure.camera import CameraManager
from infrastructure.container import Container
from presentation.presenters import MainPresenter
from presentation.views import MainView

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class Application:
    """Main application controller.

    Coordinates between the camera, presenter, and view.
    Manages the application lifecycle and event flow.
    """

    FRAME_UPDATE_INTERVAL_MS: int = 33  # ~30 FPS

    def __init__(
        self,
        camera_index: int = 0,
        frame_width: int = 640,
        frame_height: int = 480,
    ) -> None:
        """Initialize the application with configuration.

        Args:
            camera_index: The camera device index to use.
            frame_width: Desired capture frame width.
            frame_height: Desired capture frame height.
        """
        self._camera_index = camera_index
        self._frame_width = frame_width
        self._frame_height = frame_height

        # Components
        self._container: Optional[Container] = None
        self._camera_manager: Optional[CameraManager] = None
        self._presenter: Optional[MainPresenter] = None
        self._view: Optional[MainView] = None
        self._root: Optional[tk.Tk] = None

        # Frame handling
        self._latest_frame: Optional[np.ndarray] = None
        self._frame_update_id: Optional[str] = None

        logger.info("Application initialized")

    def run(self) -> None:
        """Start the application.

        Creates all components, wires them together, and
        starts the Tkinter main loop.
        """
        try:
            self._setup()
            logger.info("Starting main loop")
            self._root.mainloop()
        except Exception as e:
            logger.error("Application error: %s", e)
            raise
        finally:
            self._cleanup()

    def _setup(self) -> None:
        """Set up all application components."""
        # Create the DI container
        self._container = Container(
            camera_index=self._camera_index,
            frame_width=self._frame_width,
            frame_height=self._frame_height,
        )

        # Get the camera manager
        self._camera_manager = self._container.camera_manager

        # Create Tkinter root
        self._root = tk.Tk()

        # Create the view
        self._view = MainView(self._root)

        # Create the presenter
        self._presenter = MainPresenter(
            process_detection=self._container.process_detection_use_case,
            copy_code=self._container.copy_code_use_case,
            get_code_detail=self._container.get_code_detail_use_case,
            clear_history=self._container.clear_history_use_case,
        )

        # Wire callbacks
        self._wire_callbacks()

        logger.info("Application setup complete")

    def _wire_callbacks(self) -> None:
        """Wire all callbacks between components."""
        # View -> Application
        self._view.set_on_start_camera(self._on_start_camera)
        self._view.set_on_stop_camera(self._on_stop_camera)
        self._view.set_on_code_selected(self._on_code_selected)
        self._view.set_on_copy(self._on_copy)
        self._view.set_on_clear(self._on_clear)
        self._view.set_on_close(self._on_close)

        # Presenter -> View
        self._presenter.set_codes_updated_callback(self._on_codes_updated)
        self._presenter.set_code_selected_callback(self._on_code_detail)
        self._presenter.set_status_changed_callback(self._on_status_changed)
        self._presenter.set_selection_cleared_callback(self._on_selection_cleared)

        # Camera -> Application
        self._camera_manager.set_detection_callback(self._on_detection)
        self._camera_manager.set_frame_callback(self._on_frame)
        self._camera_manager.set_error_callback(self._on_camera_error)

    # --- Camera control ---

    def _on_start_camera(self) -> None:
        """Handle the start camera action."""
        self._view.update_status("Starting camera...")

        success = self._camera_manager.start()
        if success:
            self._presenter.camera_active = True
            self._view.set_camera_started()
            self._view.update_status("Camera active - Show QR codes to scan")
            self._start_frame_updates()
        else:
            self._view.update_status(
                "Failed to start camera. Check camera connection."
            )

    def _on_stop_camera(self) -> None:
        """Handle the stop camera action."""
        self._stop_frame_updates()
        self._camera_manager.stop()
        self._presenter.camera_active = False
        self._view.set_camera_stopped()
        self._view.update_status("Camera stopped")
        self._latest_frame = None

    # --- Frame display ---

    def _on_frame(self, frame: np.ndarray) -> None:
        """Handle a new frame from the camera (called from camera thread).

        Args:
            frame: The OpenCV BGR frame.
        """
        self._latest_frame = frame

    def _start_frame_updates(self) -> None:
        """Start the periodic frame update cycle in the UI thread."""
        self._update_display_frame()

    def _stop_frame_updates(self) -> None:
        """Stop the periodic frame update cycle."""
        if self._frame_update_id is not None:
            self._root.after_cancel(self._frame_update_id)
            self._frame_update_id = None

    def _update_display_frame(self) -> None:
        """Update the camera display with the latest frame.

        This runs in the UI thread via Tkinter's after() mechanism.
        """
        if not self._presenter.camera_active:
            return

        frame = self._latest_frame
        if frame is not None:
            try:
                # Convert BGR to RGB
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Resize to display dimensions
                display_width = MainView.CAMERA_DISPLAY_WIDTH
                display_height = MainView.CAMERA_DISPLAY_HEIGHT
                resized = cv2.resize(rgb_frame, (display_width, display_height))

                # Convert to PIL Image then to PhotoImage
                pil_image = Image.fromarray(resized)
                photo = ImageTk.PhotoImage(image=pil_image)

                self._view.update_camera_frame(photo)
            except Exception as e:
                logger.error("Frame display error: %s", e)

        # Schedule next update
        self._frame_update_id = self._root.after(
            self.FRAME_UPDATE_INTERVAL_MS, self._update_display_frame
        )

    # --- Detection handling ---

    def _on_detection(
        self, detection_result: DetectionResult, frame: np.ndarray
    ) -> None:
        """Handle QR code detection from the camera thread.

        Uses root.after() to safely update UI from the camera thread.

        Args:
            detection_result: The detection result.
            frame: The frame where detection occurred.
        """
        # Draw overlays on the detection frame
        for code in detection_result.codes:
            if code.bounding_box:
                CameraManager.draw_detection_overlay(
                    frame, code.bounding_box, code.short_display
                )

        # Schedule UI update on the main thread
        self._root.after(0, self._presenter.handle_detection, detection_result)

    # --- User interactions ---

    def _on_code_selected(self, index: int) -> None:
        """Handle code selection from the list.

        Args:
            index: The selected index.
        """
        self._presenter.handle_code_selection(index)

    def _on_copy(self) -> None:
        """Handle copy button click."""
        self._presenter.handle_copy()

    def _on_clear(self) -> None:
        """Handle clear button click."""
        self._presenter.handle_clear()

    # --- Presenter callbacks ---

    def _on_codes_updated(self, codes: list) -> None:
        """Handle updated codes list from the presenter.

        Args:
            codes: The updated list of QR code DTOs.
        """
        self._view.update_code_list(codes)

    def _on_code_detail(self, code) -> None:
        """Handle code detail from the presenter.

        Args:
            code: The QR code DTO with full details.
        """
        self._view.show_code_detail(code)

    def _on_status_changed(self, message: str) -> None:
        """Handle status message change from the presenter.

        Args:
            message: The new status message.
        """
        self._view.update_status(message)

    def _on_selection_cleared(self) -> None:
        """Handle selection cleared event from the presenter."""
        self._view.clear_detail()

    def _on_camera_error(self, error_msg: str) -> None:
        """Handle camera error.

        Args:
            error_msg: The error message from the camera.
        """
        logger.error("Camera error: %s", error_msg)
        if self._root:
            self._root.after(0, self._view.update_status, f"Error: {error_msg}")

    # --- Lifecycle ---

    def _on_close(self) -> None:
        """Handle application close."""
        logger.info("Application closing")
        self._stop_frame_updates()

        if self._camera_manager and self._camera_manager.is_running:
            self._camera_manager.stop()

        if self._root:
            self._root.destroy()

    def _cleanup(self) -> None:
        """Clean up all resources."""
        if self._camera_manager and self._camera_manager.is_running:
            self._camera_manager.stop()
        logger.info("Application cleanup complete")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments.

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        description="QR Code Scanner - Professional Edition",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera device index (default: 0)",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=640,
        help="Camera frame width (default: 640)",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=480,
        help="Camera frame height (default: 480)",
    )
    return parser.parse_args()


def main() -> None:
    """Application entry point."""
    args = parse_args()

    logger.info(
        "Starting QR Code Scanner (camera=%d, %dx%d)",
        args.camera,
        args.width,
        args.height,
    )

    app = Application(
        camera_index=args.camera,
        frame_width=args.width,
        frame_height=args.height,
    )
    app.run()


if __name__ == "__main__":
    main()
