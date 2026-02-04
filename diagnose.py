"""Dependency diagnostic tool for the QR Code Scanner.

Checks that all required libraries are available and the system
is ready to run the application.

Usage:
    python diagnose.py
"""

import sys
import importlib


def check_python_version() -> bool:
    """Check that Python version meets the minimum requirement.

    Returns:
        True if Python 3.8+ is available.
    """
    major, minor = sys.version_info[:2]
    version_str = f"{major}.{minor}.{sys.version_info[2]}"
    if major >= 3 and minor >= 8:
        print(f"[OK]   Python {version_str}")
        return True
    else:
        print(f"[FAIL] Python {version_str} (need 3.8+)")
        return False


def check_module(module_name: str, display_name: str) -> bool:
    """Check if a Python module can be imported.

    Args:
        module_name: The module to import.
        display_name: Human-friendly name for display.

    Returns:
        True if the module imported successfully.
    """
    try:
        mod = importlib.import_module(module_name)
        version = getattr(mod, "__version__", "unknown")
        print(f"[OK]   {display_name} (version: {version})")
        return True
    except ImportError as e:
        print(f"[FAIL] {display_name} - {e}")
        return False


def check_tkinter() -> bool:
    """Check if Tkinter is available.

    Returns:
        True if tkinter can be imported.
    """
    try:
        import tkinter
        version = tkinter.TkVersion
        print(f"[OK]   Tkinter (version: {version})")
        return True
    except ImportError:
        print("[FAIL] Tkinter - not available")
        return False


def main() -> None:
    """Run all diagnostic checks."""
    print("=" * 50)
    print("QR Code Scanner - Dependency Diagnostic")
    print("=" * 50)
    print()

    results = []

    print("-- Python --")
    results.append(check_python_version())
    print()

    print("-- Built-in Libraries --")
    results.append(check_tkinter())
    print()

    print("-- Required Packages --")
    results.append(check_module("cv2", "OpenCV (opencv-python)"))
    results.append(check_module("pyzbar", "pyzbar"))
    results.append(check_module("PIL", "Pillow"))
    results.append(check_module("pyperclip", "pyperclip"))
    print()

    print("-- Application Modules --")
    results.append(check_module("domain.entities", "domain.entities"))
    results.append(check_module("domain.repositories", "domain.repositories"))
    results.append(check_module("application.use_cases", "application.use_cases"))
    results.append(check_module("application.dtos", "application.dtos"))
    results.append(check_module("infrastructure.repositories_impl", "infrastructure.repositories_impl"))
    results.append(check_module("infrastructure.camera", "infrastructure.camera"))
    results.append(check_module("infrastructure.container", "infrastructure.container"))
    results.append(check_module("presentation.presenters", "presentation.presenters"))
    results.append(check_module("presentation.views", "presentation.views"))
    print()

    print("=" * 50)
    passed = sum(results)
    total = len(results)
    if all(results):
        print(f"All {total} checks passed. Ready to run!")
        print("Start with: python main.py")
    else:
        failed = total - passed
        print(f"{passed}/{total} checks passed. {failed} failed.")
        print("Install missing packages: pip install -r requirements.txt")
    print("=" * 50)


if __name__ == "__main__":
    main()
