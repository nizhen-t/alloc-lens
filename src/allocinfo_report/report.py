import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys


ROW = re.compile(r"([0-9]+)\s+([0-9]+)\s+(\S+):([0-9]+)\s+(?:\[([^\]\s]+)\]\s+)?func:(\S+)(?:\s+(.*))?")
FIELD = re.compile(r"[^\s:]+:\S+")


def attribution(path, module, mappings):
    prefix = next((key for key in mappings if path.startswith(key)), None)
    if module:
        return 'module', module, f'module label [{module}]'
    if path.startswith(('mm/', 'net/', 'arch/arm64/mm/', 'arch/x86/mm/')):
        name = 'shared networking' if path.startswith('net/') else 'shared memory management'
        return 'shared', name, f'shared source path: {path.rsplit("/", 1)[0]}/'
    if prefix:
        return 'mapped', mappings[prefix], f'caller-provided source mapping: {prefix}'
    return 'unknown', 'unassigned', 'no module label or applicable source mapping'


def parse_ioctl(snapshot, mappings):
    source = json.loads(snapshot)
    if not isinstance(source, dict) or source.get('format') != 'allocinfo-ioctl-v1':
        raise ValueError('unsupported ioctl snapshot format')
    def uint64(value):
        return (isinstance(value, str) and re.fullmatch(r'0|[1-9][0-9]{0,19}', value)
                and int(value) < 2**64)

    raw_rows = source.get('rows')
    if (not isinstance(raw_rows, list) or not uint64(source.get('content_id'))
            or any(not isinstance(source.get(key), str) or not source[key]
                   for key in ('kernel', 'captured', 'finished'))):
        raise ValueError('invalid ioctl snapshot metadata')
    rows = []
    for index, row in enumerate(raw_rows):
        if (not isinstance(row, dict) or type(row.get('accurate')) is not bool
                or any(not isinstance(row.get(key), str) for key in ('path', 'module', 'function'))
                or any(not uint64(row.get(key)) for key in ('line', 'size', 'calls'))):
            raise ValueError(f'invalid ioctl record at index {index}')
        kind, name, basis = attribution(row['path'], row['module'], mappings)
        rows.append(dict(row, id=index, flagged=not row['accurate'], kind=kind, name=name, basis=basis))
    return dict(version='ioctl', format='allocinfo-ioctl-v1', content_id=source['content_id'], kernel=source['kernel'],
                captured=source['captured'], finished=source['finished'], rows=rows)


def parse(snapshot, mappings):
    lines = snapshot.splitlines()
    version = re.fullmatch(r"allocinfo - version: (1\.0|2\.0)", lines[0].strip()) if lines else None
    if not version:
        raise ValueError("line 1: missing or unsupported allocinfo version")
    if len(lines) < 2 or not re.fullmatch(r"#\s+<size>\s+<calls>\s+<tag info>", lines[1].strip()):
        raise ValueError("line 2: invalid column header")
    if len(lines) == 2:
        raise ValueError("line 3: no allocation records")
    rows = []
    for number, line in enumerate(lines[2:], 3):
        match = ROW.fullmatch(line.strip())
        if not match:
            raise ValueError(f"line {number}: invalid allocation record")
        size, calls, path, lineno, module, function, extra = match.groups()
        fields = extra.split() if extra else []
        if fields and (version[1] == '1.0' or any(not FIELD.fullmatch(field) for field in fields)):
            raise ValueError(f"line {number}: invalid extension fields")
        kind, name, basis = attribution(path, module, mappings)
        rows.append(dict(id=number, size=size, calls=calls, path=path, line=lineno,
                         module=module, function=function, extra=extra or '',
                         flagged='accurate:no' in fields, kind=kind, name=name, basis=basis))
    return version[1], rows


def main():
    parser = argparse.ArgumentParser(description='Generate a standalone allocinfo HTML report')
    parser.add_argument('input', help='snapshot path, or - for stdin')
    parser.add_argument('-o', '--output', required=True, type=Path)
    parser.add_argument('--kernel', default='')
    parser.add_argument('--captured', default='')
    parser.add_argument('--note', default='')
    parser.add_argument('--map', action='append', default=[], metavar='DIR/=NAME',
                        help='source prefix verified by the caller for this kernel')
    args = parser.parse_args()
    mappings = {}
    for mapping in args.map:
        prefix, separator, name = mapping.partition('=')
        if not separator or len(prefix) < 2 or not prefix.endswith('/') or not name.strip() or not args.kernel:
            parser.error('--map requires DIR/=NAME and --kernel')
        mappings[prefix] = name.strip()
    try:
        if args.input != '-' and args.output.resolve() == Path(args.input).resolve():
            raise ValueError('output must not overwrite the snapshot')
        text = sys.stdin.read() if args.input == '-' else Path(args.input).read_text(encoding='utf-8')
        mappings = dict(sorted(mappings.items(), key=lambda pair: -len(pair[0])))
        if text.lstrip().startswith('{'):
            data = parse_ioctl(text, mappings)
            if (args.kernel and args.kernel != data['kernel']) or args.captured:
                raise ValueError('ioctl kernel and capture time come from snapshot metadata')
        else:
            version, rows = parse(text, mappings)
            data = dict(version=version, rows=rows, kernel=args.kernel, captured=args.captured)
        data.update(note=args.note, generated=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        payload = json.dumps(data, separators=(',', ':')).replace('<', r'\u003c')
        template = Path(__file__).with_name('web').joinpath('report-template.html').read_text(encoding='utf-8')
        rendered, replacements = re.subn(
            r'const DATA = .*?;\nconst ROWS',
            lambda _: f'const DATA = {payload};\nconst ROWS',
            template,
            count=1,
        )
        if replacements != 1:
            raise ValueError('report template is missing the DATA placeholder')
        args.output.write_text(rendered, encoding='utf-8')
    except (OSError, ValueError) as error:
        parser.exit(1, f'allocinfo: {error}\n')


if __name__ == '__main__':
    main()
