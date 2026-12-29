"""Remove this computer's user folder name from files before they are published.

Blender writes the path of the .blend file into every PNG it renders, and leaves
bits of old paths inside .blend files.  Run from anywhere:

    python build/scrub.py          clean the project in place
    python build/scrub.py --check  only report; exit code 1 if something is left

PNG: text chunks that hold such a path are dropped (the pixels are not touched).
.blend: the user name inside the path is overwritten with x, same length.
Logs and .blend1 backups are not cleaned: .gitignore keeps them out of the repo.
"""
import os
import re
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = re.compile(rb'([A-Za-z]:[\\/]+Users[\\/]+|/Users/|/home/)([^\\/\x00-\x1f"<>|:*?]{1,40})')
SKIP = ('.log', '.blend1')
PNG = b'\x89PNG\r\n\x1a\n'


def named(data):
    """Home paths with a real user name (not one already scrubbed)."""
    return [m for m in HOME.finditer(data) if set(m.group(2)) != {ord('x')}]


def text_of(kind, body):
    """Readable content of a PNG text chunk, unpacked if it is compressed."""
    try:
        if kind == b'zTXt':
            key, rest = body.split(b'\0', 1)
            return key + b' ' + zlib.decompress(rest[1:])
        if kind == b'iTXt':
            key, rest = body.split(b'\0', 1)
            packed = rest[0]
            rest = rest[2:].split(b'\0', 2)[2]
            return key + b' ' + (zlib.decompress(rest) if packed else rest)
    except (ValueError, IndexError, zlib.error):
        pass
    return body


def clean_png(data):
    out, i, dropped = [PNG], len(PNG), 0
    while i + 12 <= len(data):
        n, kind = struct.unpack('>I4s', data[i:i + 8])
        chunk = data[i:i + 12 + n]
        if kind in (b'tEXt', b'zTXt', b'iTXt') and named(text_of(kind, chunk[8:8 + n])):
            dropped += 1
        else:
            out.append(chunk)
        i += 12 + n
    return b''.join(out), dropped


def clean_blend(data):
    return HOME.subn(lambda m: m.group(1) + b'x' * len(m.group(2)), data)


def main(check):
    left = changed = 0
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', '__pycache__')]
        for name in files:
            path = os.path.join(folder, name)
            if name.endswith(SKIP) or name == 'scrub.py' or os.path.getsize(path) > 2**31:
                continue
            with open(path, 'rb') as f:
                data = f.read()
            if not named(data):
                continue
            rel = os.path.relpath(path, ROOT)
            if check:
                left += 1
                print('has a user folder path:', rel)
                continue
            if data.startswith(PNG):
                new, n = clean_png(data)
            elif name.endswith('.blend'):
                new, n = clean_blend(data)
            else:
                new, n = data, 0
            if named(new):
                left += 1
                print('could not clean:', rel)
                continue
            with open(path + '.tmp', 'wb') as f:
                f.write(new)
            os.replace(path + '.tmp', path)
            changed += 1
            print('cleaned %-44s %d place%s' % (rel, n, '' if n == 1 else 's'))
    print('%d file%s cleaned, %d left' % (changed, '' if changed == 1 else 's', left))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
