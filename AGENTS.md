# Agent instructions

Practical notes for coding agents working on HeadeRSS. Read this before
testing in QEMU or preparing a release.

## Build

```bash
pebble build
```

After changing `package.json` `version`, run `pebble clean` first; otherwise
the cached `.pbw` keeps the old version label. Check the label with:

```bash
python3 -c "import zipfile,json;print(json.loads(zipfile.ZipFile('build/pebble-headerss.pbw').read('appinfo.json'))['versionLabel'])"
```

Targets: `basalt`, `chalk`, `diorite`, `emery`, `gabbro`.

- `chalk` = round 180×180 (`PBL_ROUND`).
- `gabbro` = round 260×260 (`PBL_ROUND`).
- `emery` = Pebble Time 2, rectangular 200×228 (non-round path).
- `basalt` / `diorite` use the 64 KB-class limits; keep `.text + .data +
  .bss` under 65535 B (the linker's `virtual_size` is a `uint16_t`) and keep
  draw/inbox callbacks shallow — the app stack is only 2 KB there.

`src/common.h` holds the shared RAM budgets and `BUILD_COMMIT`; update
`BUILD_COMMIT` with the release commit when preparing a release.

## QEMU / emulator testing

### Start and drive

```bash
pebble install --emulator gabbro --logs     # or chalk / emery
pebble emu-button --emulator gabbro click up
pebble emu-button --emulator gabbro click down
pebble emu-button --emulator gabbro click select
pebble emu-button --emulator gabbro click back
timeout 8 pebble screenshot --emulator gabbro /tmp/shot.png --no-open
```

Navigation:

- From the app list, `select` launches HeadeRSS.
- Main list: `back` exits the app; `up` on the first shortcut opens the
  sub-menu (Refresh / Mark all read / Auto mark read / Unread only / Theme /
  Important row / Progress line).
- Sub-menu `Refresh` requests the tree; `back` returns to the main list.
- Reader: `DOWN` advances, `UP` goes back, `SELECT` toggles read/unread,
  long `SELECT` stars. Long articles use hold `DOWN` to enter scroll mode.
- Touch is only compiled on `emery` and `gabbro`; verify the main-screen
  pull-down and reader gestures there.

### Phone-side config (emulator)

Connection settings are phone-side only (`clay-settings` / `headerssConfig`
in pypkjs localStorage). `pebble send-app-message` cannot set the FreshRSS
URL/user/password. Seed them with the emulator stopped:

```bash
python3 scripts/seed_emulator_config.py gabbro http://127.0.0.1:8765 test testpass
pebble install --emulator gabbro --logs
```

For a local server, start the included mock in another terminal:

```bash
python3 scripts/mock_freshrss.py 8765
```

The mock implements the small slice of the GReader API the app uses:
ClientLogin, subscription list, unread counts, stream contents/ids, item
contents, edit-tag and mark-all-as-read.

Known emulator quirk: the first `FetchTree` AppMessage can be sent before
`JS ready` and dropped. If the screen stays on "Fetching Feeds...", press
`up` then `select` to run **Refresh** once. On `emery` with SDK 4.33.1 the
live tree refresh faults on a clean baseline too (not caused by the round
work); a cached launch shows the menus/reader for visual screenshots.

### QEMU tips

- Emulator flash persists across `pebble kill`/restarts. `seed_emulator_config.py`
  rewrites the test config; wipe `~/.pebble-sdk/4.33.1/<platform>/qemu_spi_flash.bin`
  for a clean flash.
- `scripts/apply_pypkjs_patches.sh` is legacy. pebble-tool 5.5.0 pypkjs
  defaults to `block_private_addresses=False`, so localhost and LAN URLs work
  without patching the global install. Do not run that script unless using an
  old pebble-tool that actually blocks private addresses.
- `scripts/gen_store_screenshots.sh` uses `pebble screenshot --all-platforms`,
  which captures immediately after install without waiting for config/fetch.
  Use the manual launch + Refresh + screenshot flow for populated store shots,
  or update the script per platform.
- Stop emulators and mocks before finishing; do not leave QEMU/pypkjs or test
  servers running.

### Visual checks for round changes

- Verify **both** round sizes: `chalk` 180×180 and `gabbro` 260×260; also
  smoke-test `emery` for rectangular regressions.
- Check: main list (long names + badges), scrolled rows, sub-menu/mode/context
  menus, confirm/working/result dialogs, empty state, picker/reader heading,
  body wrap, sidebar indicators, progress line, `HOLD ▼` hints, article
  transitions, and touch gestures on gabbro.
- Derive round positions from `bounds` / layer bounds; never hardcode chalk
  pixels. Keep rectangular `#else` paths unchanged.
- Keep formatting buffers static or small in draw callbacks (2 KB stack).
- Check the linker output stays below 65535 B on every platform; if round
  code pushes `gabbro` over, trim the article ring buffer in `src/common.h`
  rather than exceeding `virtual_size`.

## Releases

The changelog, repo version, `.pbw` label, `BUILD_COMMIT`, and CloudPebble
project version are separate places. Keep them in sync.

1. Add a `## X.Y.Z` section at the top of `CHANGELOG.md` (there is also a
   "Store release notes" summary section to update for user-facing releases).
2. Bump both `package.json` and `package-lock.json`:
   ```bash
   npm version X.Y.Z --no-git-tag-version
   ```
3. Update `BUILD_COMMIT` in `src/common.h` to the release commit (or the
   commit before the version bump if following the existing convention).
4. `pebble clean && pebble build`; verify the `.pbw` `versionLabel`.
5. Verify chalk + gabbro + emery in QEMU (round + rectangular).
6. Commit and push.
7. In CloudPebble set **Settings → Version label** to the same `X.Y.Z`,
   verify target platforms/config, Compile, then publish from the Release
   page.

### CloudPebble version errors

`Version 0.3.45 already exists. Update version number.` means the published
store already has that version. A local `package.json` bump does not change
CloudPebble's release version: CloudPebble uses its own **Settings → Version
label** (and generates `package.json` from it). Set that field to the new
version, save, Compile, and publish again. If CloudPebble pushes back to the
repo, it overwrites the repo version from its Settings field.

Publishing is user-visible and cannot be undone; confirm before publishing if
not explicitly requested. Do not close tracking issues from release commits
or comments unless asked; use plain `Refs #N` links instead of `Fixes #N`
while an issue must stay open.
