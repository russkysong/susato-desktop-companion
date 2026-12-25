"""Keep macOS from napping the companion while she is on screen.

Her app is never the frontmost one, so App Nap and timer coalescing may stretch
the 16 ms animation timer and make her motion stutter. While she is shown we hold
an NSProcessInfo activity that opts out of that; idle system sleep stays allowed.
"""

from __future__ import annotations

import logging
import sys
from ctypes import CFUNCTYPE, c_uint64, c_void_p

_logger = logging.getLogger(__name__)

# NSActivityUserInitiatedAllowingIdleSystemSleep
_USER_INITIATED_ALLOWING_SLEEP = 0x00EFFFFF

_token: int | None = None


def _objc():
    from app.platform.frontmost import macos_runtime

    return macos_runtime()


def hold_animation_activity(active: bool) -> None:
    """Begin (active=True) or end the no-nap activity. Safe to call repeatedly."""
    global _token
    if sys.platform != "darwin" or active == (_token is not None):
        return
    try:
        objc = _objc()
        send = CFUNCTYPE(c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
        info = send(c_void_p(objc.objc_getClass(b"NSProcessInfo")), objc.sel_registerName(b"processInfo"))
        if active:
            ns_string = objc.objc_getClass(b"NSString")
            make = CFUNCTYPE(c_void_p, c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
            reason = make(c_void_p(ns_string), objc.sel_registerName(b"stringWithUTF8String:"), b"Companion animation")
            begin = CFUNCTYPE(c_void_p, c_void_p, c_void_p, c_uint64, c_void_p)(("objc_msgSend", objc))
            token = begin(info, objc.sel_registerName(b"beginActivityWithOptions:reason:"),
                          _USER_INITIATED_ALLOWING_SLEEP, reason)
            if token:
                send(c_void_p(token), objc.sel_registerName(b"retain"))
                _token = token
        else:
            end = CFUNCTYPE(None, c_void_p, c_void_p, c_void_p)(("objc_msgSend", objc))
            end(info, objc.sel_registerName(b"endActivity:"), c_void_p(_token))
            send(c_void_p(_token), objc.sel_registerName(b"release"))
            _token = None
    except (OSError, AttributeError, ValueError):
        _logger.warning("Could not change the App Nap activity", exc_info=True)
