"""Which physical camera is this? One stable key per camera, across replugs.

Order: the USB serial number; without one (or with a factory dummy like
"0001") the USB port it sits in; a phone or tablet camera that Windows adds
has its own id. A key never leaves this PC: it can hold a serial number.

    usb:<vid:pid>:<serial>    the same camera in any port
    port:<vid:pid>:<place>    no serial: this model in this port
    virt:<id>                 a Windows virtual camera (phone, tablet)
    name:<name>               nothing better is known
"""
import os
import re

_ALT = re.compile(r"(usb)#vid_([0-9a-f]{4})&pid_([0-9a-f]{4})(&mi_([0-9a-f]{2}))?#([^#]+)#", re.I)
_VIRT = re.compile(r"swd#[^#]+#([^#]+)#", re.I)
_DUMMY = {"000000000000", "123456789", "1234567890", "0123456789ABCDEF"}


def real_serial(text):
    """A serial worth trusting: Windows puts "&" in ids it made up itself."""
    s = (text or "").strip().upper()
    return bool(len(s) >= 6 and "&" not in s and len(set(s)) > 1 and s not in _DUMMY)


def parent_serial(vid, pid, instance):
    """The serial of the whole USB device one of its parts belongs to."""
    if os.name != "nt":
        return ""
    import winreg
    prefix = instance.rsplit("&", 1)[0].lower()
    base = r"SYSTEM\CurrentControlSet\Enum\USB\VID_%s&PID_%s" % (vid.upper(), pid.upper())
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as top:
            for i in range(winreg.QueryInfoKey(top)[0]):
                serial = winreg.EnumKey(top, i)
                try:
                    with winreg.OpenKey(top, serial) as key:
                        got = winreg.QueryValueEx(key, "ParentIdPrefix")[0]
                except OSError:
                    continue
                if str(got).lower() == prefix:
                    return serial
    except OSError:
        pass
    return ""


def key_for(name, alt_name, find_serial=parent_serial):
    """The key of one device as ffmpeg listed it (name + alternative name)."""
    alt = alt_name or ""
    m = _ALT.search(alt)
    if m:
        vid, pid, mi, instance = m.group(2).lower(), m.group(3).lower(), m.group(5), m.group(6)
        model = "%s:%s" % (vid, pid)
        serial = find_serial(vid, pid, instance) if mi else instance
        if real_serial(serial):
            return "usb:%s:%s%s" % (model, serial.lower(), ":" + mi if mi else "")
        return "port:%s:%s%s" % (model, instance.lower(), ":" + mi if mi else "")
    m = _VIRT.search(alt)
    if m:
        return "virt:" + m.group(1).lower()
    return "name:" + (name or "")


def model_of(key):
    """"vid:pid" of a port key, "" for every other kind."""
    parts = key.split(":")
    return ":".join(parts[1:3]) if parts[0] == "port" else ""
