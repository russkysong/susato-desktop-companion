"""Build a named local macOS app using the existing Python environment.

Usage: .venv/bin/python -m tools.build_macos_app [output.app]
"""

from pathlib import Path
import json
import plistlib
import subprocess
import sys
import sysconfig
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_NAME = "Susato Desktop Companion"
APP_BUNDLE = PROJECT_ROOT / "build" / f"{APP_NAME}.app"


def build(bundle: Path = APP_BUNDLE) -> Path:
    if sys.platform != "darwin":
        raise RuntimeError("This launcher is for macOS")
    python = PROJECT_ROOT / ".venv" / "bin" / "python"
    if Path(sys.prefix).resolve() != python.parent.parent.resolve():
        raise RuntimeError("Build with the project's .venv/bin/python")
    # ponytail: local launcher links this Mac's Python; rebuild after moving the project or upgrading Python.
    library = Path(sys.base_prefix) / "Python"
    if not library.is_file():
        library = Path(sysconfig.get_config_var("LIBDIR")) / sysconfig.get_config_var("LDLIBRARY")
    source = r'''
#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (chdir(PROJECT_ROOT) != 0) { perror("Susato Desktop Companion project"); return 1; }
    unsetenv("PYTHONHOME");
    unsetenv("__PYVENV_LAUNCHER__");
    if (setenv("PYTHONPATH", PROJECT_ROOT, 1) != 0 ||
        setenv("QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM", "1", 1) != 0) {
        perror("Susato Desktop Companion environment"); return 1;
    }
    char *defaults[] = {VENV_PYTHON, "-m", "app.main", NULL};
    if (argc == 1) return Py_BytesMain(3, defaults);
    argv[0] = VENV_PYTHON;
    return Py_BytesMain(argc, argv);
}
'''
    contents = bundle.resolve() / "Contents"
    executable = contents / "MacOS" / APP_NAME
    executable.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        c_file = Path(temp) / "launcher.c"
        c_file.write_text(source, encoding="utf-8")
        sdk = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True, timeout=15).strip()
        subprocess.run([
            "xcrun", "clang", "-O2", "-isysroot", sdk, "-I", sysconfig.get_path("include"),
            f"-DPROJECT_ROOT={json.dumps(str(PROJECT_ROOT))}",
            f"-DVENV_PYTHON={json.dumps(str(python))}",
            str(c_file), str(library), "-o", str(executable),
        ], check=True, timeout=60)
    resources = contents / "Resources"
    resources.mkdir(exist_ok=True)
    from PySide6.QtGui import QImage
    if not QImage(str(PROJECT_ROOT / "assets" / "app" / "icon.png")).save(str(resources / "icon.icns")):
        raise RuntimeError("Could not write the Susato Desktop Companion icon")
    with (contents / "Info.plist").open("wb") as handle:
        plistlib.dump({
            "CFBundleName": APP_NAME,
            "CFBundleDisplayName": APP_NAME,
            "CFBundleExecutable": APP_NAME,
            "CFBundleIdentifier": "com.codingpet.desktop",
            "CFBundlePackageType": "APPL",
            "CFBundleVersion": "1",
            "CFBundleIconFile": "icon.icns",
            "LSUIElement": True,
            "NSHighResolutionCapable": True,
        }, handle)
    return bundle.resolve()


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else APP_BUNDLE))
