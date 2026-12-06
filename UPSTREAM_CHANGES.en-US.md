# Change List Relative to Upstream (UPSTREAM_CHANGES)

[中文](./UPSTREAM_CHANGES.md) | English

- **Baseline**: [aandrew-me/ytDownloader](https://github.com/aandrew-me/ytDownloader) upstream main **6432bbe** (synced 2026-12-06; package.json version=**4.2.1**, i.e. the v4.2.0 release plus 10 further fixes/features). 54 upstream commits since v4.0.2 (872210d).
- **Runtime**: Electron **44.6.0**, taken from the official **v4.2.0** Windows package (`YTDownloader.exe` file version reports 4.2.0); app code is 4.2.1. The version gap is expected; auto-update is disabled.
- **Upstream shape**: since v4 this is a single-page app (pages merged into `html/index.html`, a `preload.js` contextIsolation bridge, playwright tests). What this repository tracks — `resources/app/` — is the installed-app layout (the Electron runtime sits at the repository root, untracked).
- **Time of changes**: v3.22.0 modifications = 2026-08-19 (DSH session); v4 upgrade & modification re-port = 2026-09-02; v4.2.1 sync = 2026-12-06.

## 1. In-app YouTube login with cookies export (core modification)

| File | Change | Purpose |
| --- | --- | --- |
| `resources/app/main.js` | Added the `open-youtube-login` IPC handler, `openLoginWindowAndWait()`, and `exportLoginCookies()`; `appState` gains `loginWindow`/`loginWaiters` | The settings page "Log in" button opens a built-in login window (`persist:ytdlp-login` dedicated partition, Google sign-in → YouTube); once navigation to the YouTube domain detects login-state cookies such as `SID/__Secure-3PSID/__Secure-3PAPISID/SAPISID/LOGIN_INFO`, the window auto-closes after a 1.5 s delay |
| `resources/app/main.js` | The exported Netscape-format text is returned to the renderer with the invoke result; a copy is also written to `<user home>\.ytDownloader\cookies.txt` (the path convention from the v3.22.0 mod) | Feeds the native cookies mechanism upstream already has, while keeping the out-of-app `yt-dlp.conf --cookies` usage working |
| `resources/app/html/index.html` | The cookies section gains a "Log in to YouTube & auto-import Cookies" button + status line; the **Browser source option is removed** | Upstream v4 ships a native "Netscape cookie blocks → userData/cookies.txt" sync mechanism, so the login export plugs straight into it; `--cookies-from-browser` fails with `Failed to decrypt with DPAPI` on newer Edge/Chrome (DPAPI/App-Bound encryption; yt-dlp issue #10927), so the whole path is removed |
| `resources/app/src/preferences.js` | Login button event: invoke the main-process login → replace the previous login-generated block by marker (manually pasted blocks untouched) → native persistence via `saveAndSyncCookieBlocks`; a legacy `cookieSource=browser` is force-migrated to `file` | The download-argument chains (`resources/app/src/renderer.js` / `resources/app/src/playlist.js`) read cookies.txt natively — no changes needed there |
| Outside repo | `<user home>\.ytDownloader\cookies.txt` + `yt-dlp.conf` (`--cookies`) | For calling yt-dlp directly (not committed) |

> Upstream 4.2.1 still has no in-app login/export; officially only "browser cookies" or "paste a Netscape block" exist.

## 2. Automatic audio format preference

| File | Change | Purpose |
| --- | --- | --- |
| `resources/app/src/renderer.js` | ① webm (opus) audio entries are no longer hidden in compact mode; ② with no explicit audio preference, `standaloneAudioPref` defaults to `"opus"` (an explicit choice still wins) | Upstream 4.2.1 still scores audio formats (bitrate weight ≈ size priority, language priority kept); the mod only adds "default to opus + never hide opus entries", everything else follows the upstream engine |

## 3. Fix: "Open file" only revealed the file instead of opening it

| File | Change | Purpose |
| --- | --- | --- |
| `resources/app/main.js` | Added `openFileWithFallback()`; both `show-file` handlers (`ipcMain.on` / `ipcMain.handle`) switched from `shell.showItemInFolder` (reveal) to `shell.openPath` (actually open), falling back to reveal on failure | Fixes an upstream mismatch between the label and the implementation |

- **Upstream problem (still present in 4.2.1)**: the `show-file` channel is reused in 4 places (history "Open", completed-download "Open", compression "click to open", desktop-notification click). The button labels say "Open" (`open` / `openFile` in translations), yet the implementation calls `shell.showItemInFolder()` — it opens a file manager and selects the file without opening the file itself.
- **Fixed semantics**: `shell.openPath(path)` returns `Promise<string>` — empty on success, an error description on failure. On failure it falls back to `showItemInFolder`, preserving the original "at least you can find the file" behaviour.
- **Side note**: this defect previously made it look as if a third-party file manager (Directory Opus) had hijacked the action; it was in fact a wrong API call here. Only after the fix do the action and the label agree.

## 4. Prefer the bundled node.exe as the JS runtime (added 2026-12-06)

| File | Change | Purpose |
| --- | --- | --- |
| `resources/app/src/utils.js` | `getJsRuntimePath()` gains a "bundled `node.exe` first" branch before Electron's `execPath` (non-Windows-Store builds); Electron reuse stays as fallback | Upstream 4.2.1 uses Electron itself as the Node runtime (`ELECTRON_RUN_AS_NODE=1`), but yt-dlp's EJS challenge solving fails under Electron 44 / Node 24 with `Requested format is not available`; the bundled Node 22.23.5 works |

- Upstream 4.2.1's packaging list no longer includes `node*`; this repository keeps `resources/app/node.exe` (~87 MB), otherwise in-app YouTube downloads fail.
- This branch is a mandatory re-port for every future sync.

## 5. Mod branding & maintenance policy

| File | Change | Purpose |
| --- | --- | --- |
| `resources/app/html/mod_notes.html` | In-app "Mod notes" page; its dependency `resources/app/assets/css/extra.css` (deleted upstream in v4) is kept in the repository | Makes the modifications visible inside the app |
| `resources/app/html/index.html` + `resources/app/src/common.js` | A "Mod notes" sidebar nav button (no `data-target`, so it stays out of view switching); clicking opens the standalone secondary window via `load-page` | Entry point |
| `resources/app/main.js` | Main/secondary window titles fixed to "YTDownloader魔改by简单", intercepting `page-title-updated` | Mod branding |
| `resources/app/main.js` | `triggerUpdateCheck()` returns immediately (auto-update fully off, including the manual check entry) | Auto-update off, so upstream releases cannot overwrite the modifications |

## 6. Runtime add-ons (not modifications)

- `ffmpeg/`, `node.exe`, `node_modules/` (yt-dlp-wrap-plus 2.5.0 etc.) are the installed app's runtime, committed for loss-proofing.
- Upstream 4.2.1 removed the root-level `patch-snap.js` and its `postinstall` hook; this repository no longer keeps that file.

## 7. Sync log

- **v4 upgrade** (2026-09-02): v3.22.0 → 4.0.2 (872210d), three modifications re-ported.
- **Open-file fix** (2026-09-18): corrected `show-file` semantics in `main.js`.
- **v4.2.1 sync** (2026-12-06): runtime replaced with Electron 44.6.0 from the official v4.2.0 package; app code at upstream/main 6432bbe (4.2.1, 54 commits); all modifications re-ported; new "bundled node.exe first" patch; yt-dlp bumped to 2026.12.06, fixing `The page needs to be reloaded`.
