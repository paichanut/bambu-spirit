# Pai Handy

A web app for the Bambu Lab P2S on this PC: a small Python server (`server.py`, standard library only) that talks to the
printer over the LAN (Developer Mode), and one page (`index.html`) laid out like Bambu Studio. It runs on port 8791 and is
started with Windows by the task "Pai printer autostart" (`start.ps1`).

Sign-in codes, API keys and the printer's access code live in files outside the repository.

## What it looks like

Try it without a printer: open `/demo` on a running server. It is the same page with `demo.js` answering every call in the
browser with made-up data. The pictures below are from that demo.

| | |
|---|---|
| **Models**: recently printed, MakerWorld search, links to the other model sites | **Prepare**: STL / 3MF / OBJ on the plate, all process settings, slicing on the PC |
| ![Models](docs/models.jpg) | ![Prepare](docs/prepare.jpg) |
| **Preview**: the sliced plate, time and filament, then print | **Device**: camera, progress, pause / stop, temperatures, movement |
| ![Preview](docs/preview.jpg) | ![Device](docs/device.jpg) |
| **Inventory**: next spool code per material, add a spool, all spools | **History**: every logged print, last camera photo, model files |
| ![Inventory](docs/inventory.jpg) | ![History](docs/history.jpg) |
| **Settings**: printer options, automatic AMS drying, dark mode | **Machine Spirit**: chat with Hermes about the printer; takes links, files and pictures |
| ![Settings](docs/settings.jpg) | ![Machine Spirit](docs/machine-spirit.jpg) |

## What is not in this repository

This is the web app only. `server.py` imports the printer client (`bambu.py`, `ams_dry.py`, kept in `..\bambu_api`) and reads
the filament inventory and print log of the project it was cut from, so it does not start on its own. No licence has been
chosen yet.
## Parts

- **Preview**: picture of the sliced plate, layer-by-layer view, time and filament, then *Print plate* (slots, a look at the
  bed, plate type). *Check only* runs every check without sending anything.
- **Wake Up & Ready**: in the send dialog, set when the print must be finished. The AMS dries first; the print starts by
  itself when the AMS humidity is at the drying limit, and at the latest in time to be finished. It does not start when
  another print ran in between (the bed may not be empty). Telegram says when it starts, when it could not, and at the
  finish time only if the print is not done.
- **API**: `/api/v1` (status, camera frame, control with a control key, print jobs with slicing). `GET /api/v1` lists it.
- **Chat**: questions go to `hermes chat` on the PC with the printer status in front; it answers, it does not act.

## Files

- `server.py`: everything on the server. `slice_job.py`, `make_process_schema.py`, `process_schema.json`: slicing with
  Bambu Studio's command line and its process settings.
- `index.html`: the page. The `*_patch.py` files are the record of how each feature was added to it
  (`python -I <patch>.py index.html`; every replacement must match exactly once). They are already applied.
- `docs/`: the screenshots above.

A change to `index.html` is live at once; a change to `server.py` needs the server restarted.

## Credits

`demo-benchy.stl` is the 3DBenchy by Creative Tools (3dbenchy.com), unchanged, as shipped with Bambu Studio. It is only used by the demo page.
