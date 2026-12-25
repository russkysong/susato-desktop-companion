#!/bin/bash
# Set up Susato on macOS or Linux with one line:
#   curl -fsSL https://raw.githubusercontent.com/russkysong/susato-desktop-companion/main/install.sh | bash
# Everything goes into the susato-desktop-companion folder in your home folder.
# Safe to run again: it updates her. Options for install.py go after "bash -s --".

set -euo pipefail

SOURCE="${SUSATO_SOURCE:-https://github.com/russkysong/susato-desktop-companion.git}"
FOLDER="$HOME/susato-desktop-companion"
PYTHON_PAGE="https://www.python.org/downloads/"
WAIT="${SUSATO_WAIT:-5}"

stop() { echo "$1" >&2; exit 1; }

find_python() {
  local name path
  for name in python3 python3.14 python3.13 python3.12 \
    /usr/local/bin/python3 /opt/homebrew/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    path="$(command -v "$name" || true)"
    if [ -n "$path" ] && "$path" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
      echo "$path"
      return
    fi
  done
  return 1
}

# Everything is in main, so a download cut short runs nothing.
main() {
  local mac="" python
  if [ "$(uname -s)" = Darwin ]; then
    mac=1
    [ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || stop "Susato needs macOS 14 or newer."
    if ! xcode-select -p >/dev/null 2>&1; then
      echo "She needs Apple's free command line tools. Choose Install in the window that opens."
      echo "This continues by itself when they are ready. It can take a while."
      xcode-select --install >/dev/null 2>&1 || true
      until xcode-select -p >/dev/null 2>&1; do sleep "$WAIT"; done
    fi
  fi
  command -v git >/dev/null || stop "Install Git first, then run this line again."

  if ! python="$(find_python)"; then
    [ -n "$mac" ] || stop "Install Python 3.12 or newer first, then run this line again."
    echo "She needs Python 3.12 or newer. Download it from the page that opens and install it."
    echo "This continues by itself when it is ready."
    open "$PYTHON_PAGE"
    until python="$(find_python)"; do sleep "$WAIT"; done
  fi

  if [ -d "$FOLDER/.git" ]; then
    echo "Updating Susato ..."
    git -C "$FOLDER" pull --quiet --ff-only || stop "Her folder has changes of your own, so it was left alone: $FOLDER"
  elif [ -e "$FOLDER" ]; then
    stop "There is already something else at $FOLDER. Move it, then run this line again."
  else
    echo "Downloading Susato ..."
    git clone --quiet --depth 1 "$SOURCE" "$FOLDER"
  fi
  "$python" "$FOLDER/install.py" "$@"
}

main "$@"
