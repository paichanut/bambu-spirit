# Pai Handy

A web app for a Bambu Lab printer in LAN Only / Developer Mode (made on a P2S): a small Python server
(`tools/handy/server.py`) that talks to the printer over the LAN, and one page (`index.html`) laid out like Bambu Studio,
with **Printer Spirit**: a chat with the printer that also looks at the first layer of every print.

Sign-in codes, API keys and the printer's access code live in files outside the repository.

## What it looks like

Try it without a printer: open `/demo` on a running server. It is the same page with `demo.js` answering every call in the
browser with made-up data. The pictures below are from that demo.

| | |
|---|---|
| **Models**: recently printed, MakerWorld search, links to the other model sites | **Prepare**: STL / 3MF / OBJ on the plate, all process settings, slicing on the PC |
| ![Models](tools/handy/docs/models.jpg) | ![Prepare](tools/handy/docs/prepare.jpg) |
| **Preview**: the sliced plate, time and filament, then print | **Device**: camera, progress, pause / stop, temperatures, movement |
| ![Preview](tools/handy/docs/preview.jpg) | ![Device](tools/handy/docs/device.jpg) |
| **Inventory**: next spool code per material, add a spool, all spools | **History**: every logged print, last camera photo, model files |
| ![Inventory](tools/handy/docs/inventory.jpg) | ![History](tools/handy/docs/history.jpg) |
| **Settings**: printer options, automatic AMS drying, dark mode | **Printer Spirit**: chat with Hermes about the printer; takes links, files and pictures |
| ![Settings](tools/handy/docs/settings.jpg) | ![Printer Spirit](tools/handy/docs/machine-spirit.jpg) |
| **Orders**: shop orders, what has to be printed, which spools go into the AMS | |
| ![Orders](tools/handy/docs/orders.jpg) | |

## Install

For a Bambu Lab printer in **LAN Only mode with Developer Mode on** (made on a P2S), and a Windows PC on the same network.

1. Python 3.12 or newer, then `pip install -r requirements.txt` (only `paho-mqtt`; the server itself is standard library).
2. Start it: `python tools\handy\server.py --port 8791`, and open `http://localhost:8791`.
3. The sign-in code is made on the first start: `python tools\handy\server.py --show-code`.
4. In the app: **Settings > Printer setup**. Type the printer's address (IP), serial number and access code (all three are on
   the printer's screen) and press *Save and connect*. They are kept in `~\.bambu.local.env` on the PC, outside this folder,
   and the access code is never sent back to a browser.

Optional parts; the app runs without them:

- **Camera**: `ffmpeg` on the PATH.
- **Slicing** (Prepare > Slice plate): Bambu Studio installed, and the `bambu-studio-ai` agent skill in
  `.agents\skills\bambu-studio-ai` (not part of this repository). Without it, upload files that are already sliced
  (`.gcode.3mf`).
- **Printer Spirit** (chat and the first-layer check): the Hermes agent,
  installed so that `hermes chat` works in a terminal. If it is not on the PATH, put its full path as `"hermes": "C:\\...\\hermes.exe"`
  in `~\.pai_handy.json`. Switch it off in Settings > Printer setup; with no Hermes the chat says so and nothing else changes.
- **Telegram messages**: a script `notify-line-telegram.ps1 -Text <message>` in the top folder. Without it nothing is sent.

Data the app keeps in this folder: `filaments\inventory.json` (spools, starts empty), `filaments\print_log.json` (History),
`captures\` (camera photos), `Printed_model\` (finished projects). To look around without a printer, open `/demo`.

No licence has been chosen yet.
## Parts

- **Preview**: picture of the sliced plate, layer-by-layer view, time and filament, then *Print plate* (slots, a look at the
  bed, plate type). *Check only* runs every check without sending anything.
- **Wake Up & Ready**: in the send dialog, set when the print must be finished. The AMS dries first; the print starts by
  itself when the AMS humidity is at the drying limit, and at the latest in time to be finished. It does not start when
  another print ran in between (the bed may not be empty). Telegram says when it starts, when it could not, and at the
  finish time only if the print is not done.
- **Orders**: shop orders sent in with `POST /api/v1/orders` (control key; any platform, the same order number is taken
  once). Each product is looked up by its SKU in `SKU\index.json` and `SKU\<SKU>_<name>\product.json` (colours, AMS plan,
  picture, model files; that folder is not part of this repository). The tab shows what to print, opens the model in
  Prepare, and compares the AMS plan with the spools in the printer: keep, swap or load. A new order calls
  `notify-line-telegram.ps1` once, without the customer's name. No shop platform is connected here; it only takes orders.
- **Bed check**: after a print a watcher script can let Hermes look at the camera every 15 minutes until the bed is empty,
  then stop until the next print ends. It writes `bed` (clear / not_empty) into `captures\watch_api_state.json`; the Device
  tab then says whether the bed is ready, the status has `bed_check.ready`, and Settings has the switch. The watcher script
  is not part of this repository; without that file the page shows nothing about the bed.
- **API**: `/api/v1` (status, camera frame, control with a control key, print jobs with slicing). `GET /api/v1` lists it.
- **Chat**: questions go to `hermes chat` on the PC with the printer status in front; it answers, it does not act.

## Files

- `tools/bambu_api/`: the printer client (MQTT, FTPS, camera), AMS drying and the command list.
- `tools/handy/server.py`: everything on the server. `orders.py`: the Orders tab's store and AMS comparison. `slice_job.py`, `make_process_schema.py`, `process_schema.json`: slicing with
  Bambu Studio's command line and its process settings.
- `index.html`: the page. The `*_patch.py` files are the record of how each feature was added to it
  (`python -I <patch>.py index.html`; every replacement must match exactly once). They are already applied.
- `tools/handy/docs/`: the screenshots above.

A change to `index.html` is live at once; a change to `server.py` needs the server restarted.

## Credits

`demo-benchy.stl` is the 3DBenchy by Creative Tools (3dbenchy.com), unchanged, as shipped with Bambu Studio. It is only used by the demo page.
