"""Build the installer for people without Python: python -m tools.build_release_app

macOS writes dist/Susato-Mac.dmg, with an uninstaller beside the app. Windows writes
dist/Susato-Windows-Setup.exe and needs Inno Setup 6. Linux writes a .tar.gz.
Each can only be built on its own system.
"""

from __future__ import annotations

from pathlib import Path
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RELEASE = PROJECT_ROOT / "tools" / "release"
APP_NAME = "Susato Desktop Companion"
UNINSTALLER_NAME = "Uninstall Susato"
BUNDLE_ID = "com.codingpet.desktop"
VERSION = "1.0.0"
DIST = PROJECT_ROOT / "dist"
DATA = ("assets/skins", "assets/app/icon.png", "config/settings.toml", "LICENSE")


def runs_on_intel_and_apple() -> bool:
    built_for = subprocess.check_output(["lipo", "-archs", os.path.realpath(sys.executable)], text=True).split()
    return {"arm64", "x86_64"} <= set(built_for)


def pyinstaller_command(work: Path, icon: Path) -> list[str]:
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
        "--name", APP_NAME, "--icon", str(icon), "--paths", str(PROJECT_ROOT),
        "--distpath", str(work / "dist"), "--workpath", str(work / "work"), "--specpath", str(work),
    ]
    if sys.platform == "darwin":
        command += ["--osx-bundle-identifier", BUNDLE_ID]
        if runs_on_intel_and_apple():
            command += ["--target-arch", "universal2"]
    for name in DATA:
        source = PROJECT_ROOT / name
        folder = name if source.is_dir() else str(Path(name).parent)
        command += ["--add-data", f"{source}{os.pathsep}{folder}"]
    return [*command, str(RELEASE / "entry.py")]


def write_icon(path: Path) -> Path:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    image = QImage(str(PROJECT_ROOT / "assets" / "app" / "icon.png"))
    if path.suffix == ".ico":
        image = image.scaled(256, 256, mode=Qt.TransformationMode.SmoothTransformation)
    if not image.save(str(path)):
        raise RuntimeError(f"Could not write {path.name}")
    return path


def _change_info(app: Path, **values: object) -> None:
    info = app / "Contents" / "Info.plist"
    info.write_bytes(plistlib.dumps(plistlib.loads(info.read_bytes()) | values))
    # A change breaks the signature, and Apple silicon refuses to run an app without a valid one.
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)], check=True)


def build_mac_uninstaller(folder: Path) -> Path:
    app = folder / f"{UNINSTALLER_NAME}.app"
    subprocess.run(["osacompile", "-o", str(app), str(RELEASE / "uninstall_mac.applescript")], check=True)
    shutil.copy(RELEASE / "uninstall_mac.sh", app / "Contents" / "Resources")
    _change_info(app, CFBundleIdentifier=f"{BUNDLE_ID}.uninstall")
    return app


def package_mac(work: Path, dist: Path) -> Path:
    window = work / "Susato"
    window.mkdir()
    app = window / f"{APP_NAME}.app"
    shutil.move(work / "dist" / app.name, app)
    _change_info(app, LSUIElement=True, NSHighResolutionCapable=True, CFBundleShortVersionString=VERSION)
    build_mac_uninstaller(window)
    (window / "Applications").symlink_to("/Applications")
    image = dist / "Susato-Mac.dmg"
    subprocess.run([
        "hdiutil", "create", "-quiet", "-ov", "-volname", "Susato", "-srcfolder", str(window),
        "-format", "UDZO", str(image),
    ], check=True)
    return image


def inno_setup() -> str:
    found = shutil.which("ISCC")
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        candidate = Path(root or "") / "Inno Setup 6" / "ISCC.exe"
        if not found and candidate.is_file():
            found = str(candidate)
    if not found:
        raise SystemExit("Install Inno Setup 6 first: https://jrsoftware.org/isdl.php")
    return found


def package_windows(work: Path, dist: Path, icon: Path) -> Path:
    subprocess.run([
        inno_setup(), "/Q", f"/DAppFolder={work / 'dist' / APP_NAME}", f"/DIconFile={icon}",
        f"/DOutputFolder={dist}", f"/DVersion={VERSION}", str(RELEASE / "windows.iss"),
    ], check=True)
    return dist / "Susato-Windows-Setup.exe"


def build(dist: Path = DIST) -> Path:
    dist = dist.resolve()
    dist.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        inno_setup()  # say so before the long build, not after it
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        icon = write_icon(work / ("icon.icns" if sys.platform == "darwin" else "icon.ico"))
        subprocess.run(pyinstaller_command(work, icon), check=True, cwd=PROJECT_ROOT)
        if sys.platform == "darwin":
            return package_mac(work, dist)
        if sys.platform == "win32":
            return package_windows(work, dist, icon)
        name = dist / f"Susato-Linux-{platform.machine().lower()}"
        return Path(shutil.make_archive(str(name), "gztar", work / "dist", APP_NAME))


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else DIST))
