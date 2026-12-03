# AllocLens

**A visual lens for Linux kernel Memory Allocation Profiling.**

AllocLens is an offline HTML report for Linux kernel allocation profiling. The UI template is `src/allocinfo_report/web/report-template.html`; it provides filters, subsystem aggregation, allocation-size distribution, sortable rows, a details drawer, CSV/JSON export, bilingual labels, and light/dark themes.

Open `examples/demo.html` directly in a browser. The generated report embeds its data and does not need a server or JavaScript dependencies.

`guest-allocinfo-ioctl.json` is the structured snapshot collected from the QEMU test guest at `2026-12-02T11:29:13+00:00` (guest clock), kernel `7.4.0-rc5-00025-g19cc08c1a6a6`. `guest-allocinfo.txt` is the older text snapshot, retained for comparison and still accepted by the generator.

Regenerate the demo with Python 3:

```sh
PYTHONPATH=src python3 src/allocinfo_report/report.py tests/fixtures/guest-allocinfo-ioctl-sample.json -o examples/demo.html --note 'QEMU guest'
```

Run the project checks:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

To collect on an x86_64 or arm64 Linux guest with the allocinfo ioctl ABI:

```sh
sudo python3 src/allocinfo_report/collect_ioctl.py > data/raw/guest-allocinfo-ioctl.json
```

The collector opens `/proc/allocinfo` as an ioctl endpoint, without reading its text. It collects all tags with `ALLOCINFO_IOC_GET_NEXT` and checks `ALLOCINFO_IOC_CONTENT_ID` before and after. Matching IDs check the tag layout, not whether counters stayed constant during collection. The ioctl ABI supports kernel-side filtering via `GET_AT`; this demo collects the full layout for offline filtering and totals. The ABI can return only the suffix of long source, function, and module names.

Module labels take precedence. Shared memory/network paths are grouped separately; other entries without evidence remain unassigned. For a kernel with independently verified component paths, pass `--kernel` and repeat `--map DIR/=NAME` as needed. Reports describe allocation accounting, not guest RAM usage.

## Repository workflow

Changes are validated by GitHub Actions on every push and pull request. The workflow runs the parser tests and rebuilds a report from the checked-in fixture. Keep generated demos and fixtures reproducible from the command above; do not commit credentials, VM disk images, or temporary captures.

## Layout

`src/allocinfo_report/` contains the Python package and embedded UI template. `tests/fixtures/` contains the small committed ioctl fixture used by CI. `examples/` contains a browsable generated report. `docs/reference/` contains visual references only. `data/raw/` is for local guest captures and is ignored by Git.
