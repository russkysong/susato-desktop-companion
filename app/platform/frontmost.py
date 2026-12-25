"""Frontmost application name (macOS)."""

from __future__ import annotations

import platform
from ctypes import CDLL, CFUNCTYPE, c_char_p, c_void_p
from functools import cache


@cache
def macos_runtime():
    """System Objective-C runtime, shared with the Dock policy setup."""
    CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
    objc = CDLL("/usr/lib/libobjc.A.dylib")
    objc.objc_getClass.argtypes = [c_char_p]
    objc.objc_getClass.restype = c_void_p
    objc.sel_registerName.argtypes = [c_char_p]
    objc.sel_registerName.restype = c_void_p
    return objc


def frontmost_app_name() -> str | None:
    """Return the localized name of the frontmost app, or None if unknown."""
    if platform.system() != "Darwin":
        return None
    try:
        objc = macos_runtime()
        send = CFUNCTYPE(c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
        utf8 = CFUNCTYPE(c_char_p, c_void_p, c_void_p)(("objc_msgSend", objc))
        workspace = send(objc.objc_getClass(b"NSWorkspace"), objc.sel_registerName(b"sharedWorkspace"))
        app = send(workspace, objc.sel_registerName(b"frontmostApplication"))
        name = send(app, objc.sel_registerName(b"localizedName"))
        raw = utf8(name, objc.sel_registerName(b"UTF8String"))
    except (OSError, AttributeError):
        return None
    return raw.decode("utf-8") if raw else None
