"""install.sh, the one-line install, against a stand-in Mac or Linux."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "install.sh"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="macOS and Linux")
TOOLS = ("bash", "cat", "cut", "mkdir", "sleep", "touch")


class Computer:
    def __init__(self, root: Path, system: str, version: str = "15.1") -> None:
        self.home, self.bin, self.log = root / "home", root / "bin", root / "log"
        self.home.mkdir()
        self.bin.mkdir()
        for tool in TOOLS:
            real = next(p for p in (Path("/bin") / tool, Path("/usr/bin") / tool) if p.exists())
            (self.bin / tool).symlink_to(real)
        self.has("uname", f"echo {system}")
        self.has("sw_vers", f"echo {version}")
        self.has("xcode-select", f'[ "$1" = --install ] && echo tools >> "{self.log}" && touch "{root}/tools"; [ -e "{root}/tools" ]')
        self.has("git", f'echo "git $*" >> "{self.log}"; [ "$1" = clone ] && mkdir -p "${{@: -1}}/.git"; true')
        self.has("open", f'echo "open $1" >> "{self.log}"; echo "#!/bin/bash" > "{self.bin}/python3.13"; '
                         f'echo \'[ "$1" = -c ] || echo "python $*" >> "{self.log}"\' >> "{self.bin}/python3.13"; /bin/chmod +x "{self.bin}/python3.13"')
        self.tools = root / "tools"

    def has(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def has_python(self, new: bool = True) -> None:
        self.has("python3", f'[ "$1" = -c ] && exit {0 if new else 1}; echo "python $*" >> "{self.log}"')

    def install(self, *options: str) -> subprocess.CompletedProcess:
        # Only this folder is searched, so the real computer's Python stays out of it.
        script = SCRIPT.read_text(encoding="utf-8")
        for place in ("/usr/local/bin/", "/opt/homebrew/bin/", "/Library/Frameworks/"):
            script = script.replace(f"    {place}", f"    {self.bin}/none/").replace(f" {place}", f" {self.bin}/none/")
        env = {"HOME": str(self.home), "PATH": str(self.bin), "SUSATO_WAIT": "0.1"}
        return subprocess.run([str(self.bin / "bash"), "-s", "--", *options], input=script, env=env,
                              capture_output=True, text=True, timeout=30)

    def steps(self) -> list[str]:
        return [line.split()[0] for line in self.log.read_text(encoding="utf-8").splitlines()]


def test_a_new_mac_gets_everything_from_one_line(tmp_path):
    mac = Computer(tmp_path, "Darwin")
    result = mac.install("--no-start")
    assert result.returncode == 0, result.stderr
    assert mac.steps() == ["tools", "open", "git", "python"]
    assert mac.log.read_text(encoding="utf-8").splitlines()[-1] == f"python {mac.home}/susato-desktop-companion/install.py --no-start"


def test_running_it_again_updates_her(tmp_path):
    mac = Computer(tmp_path, "Darwin")
    mac.tools.touch()
    mac.has_python()
    assert mac.install().returncode == mac.install().returncode == 0
    lines = mac.log.read_text(encoding="utf-8")
    assert lines.count("git clone") == 1 and lines.count("pull --quiet --ff-only") == 1


def test_it_leaves_a_stranger_folder_alone(tmp_path):
    mac = Computer(tmp_path, "Darwin")
    mac.tools.touch()
    mac.has_python()
    (mac.home / "susato-desktop-companion").mkdir()
    result = mac.install()
    assert result.returncode == 1 and "Move it" in result.stderr and not mac.log.exists()


def test_it_says_what_is_missing(tmp_path):
    (tmp_path / "old").mkdir()
    old = Computer(tmp_path / "old", "Darwin", "13.6").install()
    assert old.returncode == 1 and "macOS 14" in old.stderr
    (tmp_path / "linux").mkdir()
    linux = Computer(tmp_path / "linux", "Linux")
    linux.has_python(new=False)
    result = linux.install()
    assert result.returncode == 1 and "Python 3.12" in result.stderr


def test_a_download_cut_short_does_nothing(tmp_path):
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.rstrip().endswith('main "$@"')
    env = {"HOME": str(tmp_path), "PATH": os.environ["PATH"]}
    subprocess.run(["/bin/bash"], input=text[: text.rindex('main "$@"')], env=env, text=True, timeout=30)
    assert not any(tmp_path.iterdir())
