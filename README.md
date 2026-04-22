# chimera_tools

`cbz_extract.py` is an opinionated CBZ extractor:

- each archive becomes `volume_XX`
- internal chapter folders are flattened
- pages are renamed into one continuous sequence like `000.png`, `001.png`, `002.png`

## Using uv

Create a virtual environment and run the script:

```bash
uv venv
uv run cbz_extract.py /path/to/cbz-dir --dry-run
uv run cbz_extract.py /path/to/cbz-dir
```

You can also run it through the project entrypoint:

```bash
uv run cbz-extract /path/to/cbz-dir --dry-run
```

## Building an executable

Install the build dependency and create a standalone binary:

```bash
uv sync --extra build
uv run pyinstaller --onefile cbz_extract.py
```

The executable will be written to `dist/cbz_extract`.
# chimera_tools
