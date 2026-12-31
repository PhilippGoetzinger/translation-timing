"""Portable example of the matching rule. Static PHP parsing and MO decoding only."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import zipfile

BASE = Path(__file__).resolve().parent


def digest(values):
    payload = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def keys(slug, files):
    rules = json.loads((BASE / "calls.json").read_text())
    stream = b"".join(base64.b64encode(text) + b"\n" for text in files)
    data = subprocess.run(["php", "-n", "-d", "memory_limit=384M", str(BASE/"literals.php"),
                           json.dumps(rules["calls"]), slug], input=stream, timeout=80,
                          capture_output=True, check=True)
    if data.stderr:
        raise ValueError("PHP tokenizer error")
    return set(json.loads(data.stdout)["menge"])


def from_zip(slug, path):
    ignored = json.loads((BASE / "calls.json").read_text())["ignore"]
    blocks, size = [], 0
    with zipfile.ZipFile(path) as src:
        for obj in src.infolist():
            name = obj.filename
            if (obj.is_dir() or not name.startswith(slug + "/") or not name.endswith(".php")
                    or any("/" + d + "/" in name[len(slug):] for d in ignored)
                    or obj.file_size > 4 * 1024**2):
                continue
            size += obj.file_size
            if size > 100 * 1024**2:
                raise ValueError("PHP input too large")
            blocks.append(src.read(obj))
    return keys(slug, blocks)


def catalog(blob):
    """Read the UTF-8 GNU MO 0.0 string table. Skip metadata and all-empty forms."""
    endian = {b'\xde\x12\x04\x95': '<', b'\x95\x04\x12\xde': '>'}.get(blob[:4])
    if not endian or len(blob) < 28:
        raise ValueError("Missing MO header")
    version, n, src, dst = struct.unpack_from(endian+"4I", blob, 4)
    if version != 0 or min(src,dst) < 28 or max(src,dst)+8*n > len(blob):
        raise ValueError("Unexpected MO layout")
    size = 0

    def text(table, i):
        nonlocal size
        length, start = struct.unpack_from(endian+"2I", blob, table+8*i)
        size += length
        if size > len(blob) or start+length >= len(blob) or blob[start+length] != 0:
            raise ValueError("Invalid MO string table")
        return blob[start:start+length].decode("utf-8")

    values = {}
    for i in range(n):
        message, translation = text(src,i), text(dst,i)
        if not message:
            continue
        singular, _, plural = message.partition("\0")
        context, _, singular = singular.rpartition("\x04")
        forms = translation.split("\0")
        if not singular or "\0" in plural:
            raise ValueError("Invalid key")
        if not any(forms):
            continue
        key = digest([context, singular, plural])
        if key in values:
            raise ValueError("Duplicate key")
        values[key] = (digest(forms), any(f and f not in (singular, plural) for f in forms))
    return values


def test():
    # A fixture authored for the replication package. No third-party plugin code.
    text = b"""<?php
    __('Save','fixture'); esc_html_e('Save','fixture');
    _x('Export','action','fixture');
    _n('Item','Items',4,'fixture');
    __('Unknown', $domain); __('Other','test'); _e($dynamic,'fixture');
    // __('Ignore','fixture');
    """
    assert keys("fixture", [text]) == {digest(t) for t in
           [("", "Save", ""), ("action", "Export", ""), ("", "Item", "Items")]}
    po = (b'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
          b'msgid "Save"\nmsgstr "Save"\n\n'
          b'msgctxt "action"\nmsgid "Export"\nmsgstr "Exportieren"\n\n'
          b'msgid "Item"\nmsgid_plural "Items"\nmsgstr[0] "Item"\nmsgstr[1] "Artikel"\n')
    mo = subprocess.run(["msgfmt","-","-o","-"], input=po, check=True,
                        capture_output=True, timeout=10).stdout
    data = catalog(mo)
    assert len(data) == 3 and sum(data[k][1] for k in data) == 2
    assert not data[digest(["","Save",""])][1]
    assert data[digest(["action","Export",""])][1]
    print("Literal extraction and MO comparison passed.")


if __name__ == "__main__":
    test()
