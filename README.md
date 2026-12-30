# CrossPoint plugin shelf

A gallery of community plugins for CrossPoint e-readers: screenshots, needs, and likely compatibility per reader.

- `collect.py` fetches the plugin catalog, GitHub details, screenshots and the latest CrossPoint release, then writes `site/`. Needs Pillow and the `gh` command, signed in.
- `notes.tsv` holds the summaries and compatibility notes, mostly written by AI from each plugin’s documentation (tab-separated: id, category, fit, summary, needs, compatibility note). Plugins without a line use their own description, and `collect.py` prints their names. Categories: books, articles, stats, sleep, tools, extras. Fit: ok, sized, unclear, newer, other (write `other:CrossNext` to name the firmware it needs, or `sized:480x800,528x792` to list the screens it is drawn for).
- `readers.json` holds reader specs. A new reader in a CrossPoint release is added by name automatically; its specs need filling in here.
- `.github/workflows/update.yml` rebuilds and publishes daily once this is a GitHub repository with Pages set to "GitHub Actions".

To view it locally, open `site/index.html`.

## Captured screenshots

`captures/` holds screens taken in the [eink-qemu](https://github.com/serialx/eink-qemu) emulator for plugins whose authors show none. They are only used while that is true. The capture workflow is on the `emulator-test` branch.

## Mistakes, removals and credits

Open an issue to report a mistake or ask for something to be removed. This is an independent fan project, not affiliated with CrossPoint, the plugin authors or any reader maker. Screenshots belong to each plugin's author. The fonts in `site/fonts/` are Instrument Sans and Literata, under the SIL Open Font License.

## License

The code, summaries and notes in this repository are under the [MIT License](LICENSE). It doesn't cover plugin authors' screenshots, the screens in `captures/` (which show other people's plugins and content), or the fonts, which have their own license.
