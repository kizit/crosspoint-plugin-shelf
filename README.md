# CrossPoint plugin shelf

A gallery of community plugins for CrossPoint e-readers: screenshots, needs, and likely compatibility per reader.

- `collect.py` fetches the plugin catalog, GitHub details, screenshots and the latest CrossPoint release, then writes `site/`. Needs Pillow and the `gh` command, signed in.
- `notes.tsv` holds the hand-written summaries (tab-separated: id, category, fit, summary, needs, compatibility note). Plugins without a line use their own description, and `collect.py` prints their names. Categories: books, articles, stats, sleep, tools, extras. Fit: ok, sized, unclear, newer, other (write `other:CrossNext` to name the firmware it needs).
- `readers.json` holds reader specs. A new reader in a CrossPoint release is added by name automatically; its specs need filling in here.
- `.github/workflows/update.yml` rebuilds and publishes daily once this is a GitHub repository with Pages set to "GitHub Actions".

To view it locally, open `site/index.html`.

## Emulator

`cards.py` builds a small memory card image for each openly licensed plugin that runs on the reader, and copies the current CrossPoint firmware (MIT) next to them. The "Try it in your browser" button passes both to [eink-qemu](https://github.com/serialx/eink-qemu). `captures/` holds screens taken in that emulator for plugins whose authors show none; they are only used while that is true. The capture workflow is on the `emulator-test` branch.
