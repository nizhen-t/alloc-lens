#!/usr/bin/env python3
import argparse
import errno
import fcntl
import json
import os
import platform
from pathlib import Path
import struct
import sys
from datetime import datetime, timezone


CONTENT = struct.Struct('=Q')
TAG = struct.Struct('=64s64s64sQQQB7x')


def read_ioctl(fd, number, layout):
    request = (2 << 30) | (layout.size << 16) | (0xA6 << 8) | number
    buffer = bytearray(layout.size)
    while True:
        try:
            fcntl.ioctl(fd, request, buffer)
            return layout.unpack(buffer)
        except OSError as error:
            if error.errno != errno.EINTR:
                raise


def name(raw):
    return raw.split(b'\0', 1)[0].decode('utf-8', errors='surrogateescape')


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def collect():
    if platform.system() != 'Linux' or platform.machine() not in ('aarch64', 'x86_64'):
        raise ValueError('collector supports Linux aarch64 and x86_64')
    for attempt in range(3):
        started = timestamp()
        fd = os.open('/proc/allocinfo', os.O_RDONLY | os.O_CLOEXEC)
        try:
            content_id, = read_ioctl(fd, 0, CONTENT)
            rows = []
            while True:
                try:
                    module, function, path, line, size, calls, accurate = read_ioctl(fd, 2, TAG)
                except OSError as error:
                    if error.errno != errno.ENOENT:
                        raise
                    break
                if accurate not in (0, 1):
                    raise ValueError('unexpected ioctl accuracy value')
                rows.append(dict(module=name(module), function=name(function), path=name(path),
                                 line=str(line), size=str(size), calls=str(calls), accurate=bool(accurate)))
            end_id, = read_ioctl(fd, 0, CONTENT)
        finally:
            os.close(fd)
        if content_id == end_id:
            return dict(format='allocinfo-ioctl-v1', content_id=str(content_id),
                        kernel=platform.release(), captured=started, finished=timestamp(), rows=rows)
    raise ValueError('allocation tag layout changed during all three attempts')


def main():
    parser = argparse.ArgumentParser(description='Collect a Linux allocinfo ioctl snapshot')
    parser.add_argument('-o', '--output', default='-', help='snapshot path, or - for stdout')
    args = parser.parse_args()
    try:
        payload = json.dumps(collect(), separators=(',', ':')) + '\n'
        if args.output == '-':
            sys.stdout.write(payload)
        else:
            output = Path(args.output)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(payload, encoding='utf-8')
    except (OSError, ValueError) as error:
        parser.exit(1, f'allocinfo ioctl: {error}\n')


if __name__ == '__main__':
    main()
