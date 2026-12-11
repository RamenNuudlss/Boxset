"""The disc's name and picture as players list it: BDMV/META/DL/bdmt_eng.xml.

Without this file a PS5 (and many other players) only says "Blu-ray Disc" on its
home screen; with it they show the name, and some the picture too. It changes
nothing about how the disc plays.
"""
from __future__ import annotations

import os
import subprocess
from datetime import date
from xml.sax.saxutils import quoteattr, escape

from PIL import Image

SIZES = ((640, 360), (416, 240))       # the two thumbnail sizes commercial discs carry


def _picture(source: str | None) -> Image.Image | None:
    """The menu's background as a still: the picture itself, or a frame of the video."""
    if not source or not os.path.exists(source):
        return None
    try:
        with Image.open(source) as im:
            return im.convert("RGB")
    except Exception:
        pass
    try:
        from .probe import need
        out = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", "2", "-i", source, "-frames:v", "1",
                              "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, timeout=60)
        if out.returncode == 0 and out.stdout:
            import io
            return Image.open(io.BytesIO(out.stdout)).convert("RGB")
    except Exception:
        pass
    return None


def _fit(im: Image.Image, w: int, h: int) -> Image.Image:
    """Fill w x h, cropping the middle."""
    scale = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * scale)), max(h, round(im.height * scale))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def write(disc_folder: str, name: str, picture: str | None = None) -> str:
    """Write the disc's name (and, given one, a picture) into disc_folder/BDMV/META/DL."""
    folder = os.path.join(disc_folder, "BDMV", "META", "DL")
    os.makedirs(folder, exist_ok=True)
    name = " ".join((name or "Blu-ray").split())[:255]
    thumbs = ""
    still = _picture(picture)
    if still is not None:
        for w, h in SIZES:
            file = f"thumb_{w}x{h}.jpg"
            _fit(still, w, h).save(os.path.join(folder, file), "JPEG", quality=90)
            thumbs += f'      <di:thumbnail href={quoteattr(file)} size="{w}x{h}"/>\n'
    xml = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<disclib xmlns="urn:BDA:bdmv;disclib" xmlns:di="urn:BDA:bdmv;discinfo">\n'
           '  <di:discinfo>\n'
           f'    <di:date>{date.today().isoformat()}</di:date>\n'
           '    <di:title>\n'
           f'      <di:name>{escape(name)}</di:name>\n'
           '    </di:title>\n'
           + ('    <di:description>\n' + thumbs + '    </di:description>\n' if thumbs else '') +
           '    <di:language>eng</di:language>\n'
           '  </di:discinfo>\n'
           '</disclib>\n')
    path = os.path.join(folder, "bdmt_eng.xml")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    return path
