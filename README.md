# AllocLens

> A visual lens for Linux kernel Memory Allocation Profiling.

AllocLens turns a Linux kernel `allocinfo` ioctl snapshot into a self-contained HTML report. It makes allocation hot spots easy to inspect: which subsystem owns the bytes, which allocation sites dominate, and where those sites live in the kernel source.

Select any allocation row to inspect its source location and jump directly to the corresponding kernel file and line in Elixir.

![AllocLens report](docs/assets/alloc-lens-demo.png)

## How it works

1. The collector reads the structured `allocinfo` ioctl ABI from `/proc/allocinfo` with `ALLOCINFO_IOC_GET_NEXT`.
2. The report generator validates the snapshot and embeds it into one HTML file.
3. The browser aggregates, filters, sorts, and visualizes the snapshot locally.

Each row represents an allocation site with these dimensions:

`module` · `function` · `path` · `line` · `size` · `calls` · `accurate`

## Quick start

### View the demo

[Open the live demo on GitHub Pages](https://nizhen-t.github.io/alloc-lens/) or open [`examples/demo.html`](examples/demo.html) directly in a browser.

### Use your own data

Copy [`tools/alloclens-collect`](tools/alloclens-collect) to any Linux system with access to `/proc/allocinfo`. It does not require the AllocLens repository.

On the target system, run:

```sh
python3 alloclens-collect -o snapshot.json
```

Copy `snapshot.json` back to the analysis machine. Install AllocLens from the cloned repository, then generate a report:

```sh
python3 -m pip install /path/to/alloc-lens
alloclens-report snapshot.json -o report.html
```

Open `report.html`.

## Development

Run the checks with `make test`.

## Project layout

```text
src/allocinfo_report/   internal implementation and embedded UI
tests/                  parser tests and a small committed fixture
examples/               generated demo report
docs/assets/            README screenshot
data/raw/               collected snapshots, ignored by Git
data/reports/           generated reports, ignored by Git
```

## License

Apache-2.0. See [LICENSE](LICENSE).
