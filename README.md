# OU GUID Viewer

Windows desktop tool for browsing Active Directory Organizational Units and copying their `objectGUID` in the format you need: decimal bytes (`100;124;754;…;`), standard GUID, hex bytes or LDAP-escaped.

Works in any domain. Nothing is hardcoded, and it only queries AD when you ask it to.

---

## Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Running](#running)
4. [User guide](#user-guide)
5. [Keyboard shortcuts](#keyboard-shortcuts)
6. [GUID formats](#guid-formats)
7. [Building an .exe](#building-an-exe)
8. [Project structure](#project-structure)
9. [Architecture](#architecture)
10. [Extending](#extending)
11. [Troubleshooting](#troubleshooting)

---

## Features

| Area | What it does |
|---|---|
| **OU tree** | All OUs under a search base, nested like in AD. A filter switches to a flat list of matches. |
| **Copy anything** | Double-click a cell to copy that value. Each copy flashes the row green and shows a confirmation. |
| **Formats** | Decimal, Standard, Hex, LDAP. The details panel always shows all four with their own Copy buttons. |
| **Multi-copy** | Select several OUs and copy them joined one per line, on a single line, with spaces or with commas. |
| **Find GUID** | Paste a GUID in any format to jump to its OU. If the OU is outside the base, the tool searches the whole domain. |
| **Export** | Save all, visible (filtered) or selected OUs to Excel (.xlsx), CSV or JSON, with the columns you choose. |
| **Check list** | Paste a list of GUIDs (from a config, policy or script) and see which are found, outside the base, not OUs, or missing. |
| **Counts** | Users and computers per OU, both the whole subtree and directly in the OU. Optional. |
| **Info** | Description, created and modified dates, and *Protected from accidental deletion*. |
| **Favorites** | Pin frequently used OUs. Favorites are matched by GUID, so they survive renames and moves. |
| **History** | The last 50 copied values, so you can re-copy one with a double-click. |
| **Quick jump** | Type part of a sub-OU name to jump to it. |
| **Search base picker** | Browse the whole domain's OU tree and choose a base. |
| **Server** | Query a specific domain controller, or leave it on `(auto)`. |
| **Remembers** | Search base, server, format, column widths, window size, favorites and history. |

## Requirements

- Windows 10/11 or Windows Server
- Python 3.9+ with Tkinter (included in the standard python.org installer)
- **RSAT: Active Directory module for PowerShell**
  - Windows 10/11: *Settings → Apps → Optional features → RSAT: Active Directory Domain Services and Lightweight Directory Tools*
  - Server: `Install-WindowsFeature RSAT-AD-PowerShell`
- A domain-joined machine, logged on as a domain user with read access to AD

No third-party Python packages are needed.

## Running

```bat
python main.py
```

The window opens empty. Press **Load** (or F5).

- With an empty **Search base**, the tool detects the current domain root automatically.
- After the first load it remembers the base you used.

## User guide

### Loading OUs
1. Optionally choose a **Server**. The domain controller list is fetched the first time you open the dropdown, so open it a second time to choose.
2. Enter a **Search base** DN, or click **…** to pick one from the domain tree.
3. Click **Load**. User and computer counts load in the background afterwards. Untick *Load user/computer counts* to skip them in large domains.

### Copying
- **Double-click a cell:** the Name column copies the name, the DN column copies the DN, and any other column copies the GUID in the current format.
- **Ctrl+C:** copies the GUID of the selected OUs.
- **Right-click a row:** copy the GUID in any format, Name, DN, or Name + GUID (tab-separated, pastes into Excel as two columns).
- **Details panel:** a **Copy** button next to each value. Double-clicking a field there also copies it.
- **Multi-copy:** sets how several selected OUs are joined.

### Finding a GUID
Paste a GUID in any format into **Find GUID** and press Enter.
- If the OU is loaded, it gets selected.
- If not, the whole domain is searched. When it is an OU elsewhere, you are offered to load its parent as the search base. When it is another object type (a user, group, computer), the tool tells you what it is.

### Checking a list (Ctrl+L)
Paste GUIDs, one per line, in any mix of formats. A line can contain other text too, for example a name next to the GUID.

| Status | Meaning |
|---|---|
| ✔ Found | OU is in the loaded list |
| ⚠ OU outside search base | Exists, but under a different base |
| ⚠ Not an OU | GUID belongs to another object type |
| ✖ Missing in AD | No object with this GUID exists, probably deleted |
| ? Unrecognized | No GUID found on that line |

**Copy missing** copies only the inputs that no longer exist. **Copy results** copies the whole table, tab-separated for pasting into Excel. **Export…** saves the results to a file.

### Exporting (Ctrl+E)
Click **⬇ Export…**, or right-click → *Export selected…*.

1. **What to export:**
   - *All loaded OUs*
   - *Visible in the list*: only what matches the current filter
   - *Selected OUs*
2. **Columns:** Name, DN, the GUID in any of the 4 formats, Description, Created, Modified, Protected, and the user and computer counts. Your choice is remembered.
3. **File type:**

| Type | Notes |
|---|---|
| Excel (.xlsx) | Recommended. Bold header, frozen first row, filters, column widths. Counts are real numbers. No Excel or extra Python package needed to create it. |
| CSV (UTF-8) | Every field is quoted, because decimal GUIDs contain `;`. Excel shows Armenian and Cyrillic text correctly. |
| JSON | One object per OU, keyed by column header. |

The file opens automatically after export; untick *Open the file after export* to skip that. Count columns are empty unless the counts were loaded.

### Favorites and history
- **Ctrl+D** or right-click → *Add / remove favorite*. Favorites show with a gold ★.
- Clicking a favorite selects it in the tree. Double-clicking it copies its GUID, even when it is not under the current base.
- **History** keeps the last 50 copies. Double-click one to copy it again.

## Keyboard shortcuts

| Key | Action |
|---|---|
| Double-click | Copy the clicked value |
| Ctrl+C | Copy GUID of selected OU(s) |
| Ctrl+G | Go to the Find GUID box |
| Ctrl+F | Go to the Filter box |
| Esc | Clear the filter |
| Ctrl+D | Add/remove favorite |
| Ctrl+L | Open Check list |
| Ctrl+B | Choose search base |
| Ctrl+E | Export |
| F5 / Enter in Search base | Load |
| Ctrl+Enter (Check list) | Run the check |

## GUID formats

Using the same GUID `56e74e82-6016-4267-9a21-366deb50c438` as an example:

| Format | Example | Typical use |
|---|---|---|
| Decimal | `130;78;231;86;22;96;103;66;154;33;54;109;235;80;196;56;` | Products that take raw bytes as decimal |
| Standard | `56e74e82-6016-4267-9a21-366deb50c438` | PowerShell, `Get-ADObject -Identity` |
| Hex bytes | `82 4E E7 56 16 60 67 42 9A 21 36 6D EB 50 C4 38` | Binary/attribute editors |
| LDAP escaped | `\82\4e\e7\56\16\60\67\42\9a\21\36\6d\eb\50\c4\38` | Raw LDAP filters: `(objectGUID=\82\4e…)` |

The byte order is AD's own order, the same as `.ToByteArray()` in PowerShell. That is why the first four bytes look reversed compared to the standard form.

**Parsing:** Find GUID and Check list accept all four formats, with or without braces. A 32-character hex string with no dashes is ambiguous about byte order, so both interpretations are tried.

## Building an .exe

Run **`build.bat`**, or run the same commands by hand:

```bat
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --noupx --windowed ^
    --name OUGuidViewer ^
    --icon assets\app.ico ^
    --add-data "assets;assets" ^
    main.py
```

The output is `dist\OUGuidViewer\OUGuidViewer.exe`. Copy the whole folder.

- `--icon` sets the .exe icon in Explorer.
- `--add-data` bundles the icon so the window and taskbar show it too.

- `--onedir` starts faster and is less likely to be flagged by antivirus than `--onefile`.
- `--noupx` is recommended because UPX-packed binaries are often flagged by EDR products.
- Use `python -m PyInstaller` rather than `pyinstaller`, so the build uses the same interpreter as the project.

## Project structure

```
OUGuidViewer/
├── main.py                      Entry point
├── build.bat                    Builds the .exe with the icon
├── README.md
├── assets/
│   ├── app.ico                  Icon: 16–256 px, used for the .exe and window
│   └── app.png                  Icon: 256 px, fallback for non-Windows
├── tools/
│   └── make_icon.py             Regenerates the icon (needs Pillow)
└── ouguid/
    ├── __init__.py              Version
    ├── config.py                Constants, defaults, paths
    ├── core/                    Pure logic, no UI, no PowerShell, unit-testable
    │   ├── guid.py              fmt_guid(), parse_guids()
    │   ├── dn.py                split_dn(), parent_dn(), depth()
    │   ├── models.py            build_rows(), apply_counts(), filtering
    │   └── export_columns.py    Exportable columns and their values
    ├── services/                Outside world
    │   ├── powershell.py        Hidden PowerShell runner, OK:/ERR: protocol
    │   ├── ad_service.py        ADService: all AD queries
    │   ├── settings_service.py  SettingsStore: settings.json, favorites, history
    │   └── export_service.py    .xlsx / .csv / .json writers, no dependencies
    └── ui/                      Tkinter
        ├── theme.py             Colors, fonts, ttk styles, widget factories
        ├── task_runner.py       Runs service calls in threads, returns on Tk thread
        ├── main_window.py       Main window, wires everything together
        ├── sidebar.py           Quick jump, Favorites, History
        ├── details_panel.py     Selected OU panel
        ├── check_dialog.py      Check list dialog
        ├── export_dialog.py     Export dialog
        └── base_picker.py       Search base picker dialog
```

Settings are stored in `%APPDATA%\OUGuidViewer\settings.json`. Delete that file to reset everything.

## Architecture

```
  ui  ──calls──▶  services  ──uses──▶  core
   │                  │
   │                  └── powershell.exe (ActiveDirectory module)
   └── TaskRunner: service call in a worker thread → callback on Tk thread
```

The layers depend in one direction only:
- **core** has no imports from `ui` or `services`. Everything in it can be tested without Windows or AD.
- **services** never touch Tkinter. Every `ADService` method is blocking and returns `(ok, data_or_error)`.
- **ui** never builds PowerShell. It calls `ADService` through `TaskRunner.run(fn, callback, *args)`, so the window never freezes.

**AD access** goes through `powershell.exe` with `-EncodedCommand` and a hidden window. It inherits the logged-on user's Kerberos token, so no credentials are stored or prompted for. Each script prints exactly one line:

```
OK:<json>     success
ERR:<text>    failure (exception message)
```

`build_script()` wraps every query body with `Import-Module ActiveDirectory`, a `try/catch` block, and an `@sp` splat. The splat adds `-Server` only when a domain controller is chosen.

**Data model:** OUs are kept in `MainWindow.rows`, a dict keyed by lowercase standard GUID. Tree item ids are the GUIDs, so selection, favorites and lookups all use the same key.

## Extending

**Add a new AD query**
1. In `services/ad_service.py`, add a PowerShell body that ends with `'OK:' + (ConvertTo-Json -InputObject $r -Compress)`. Use `@sp` on every AD cmdlet.
2. Add an `ADService` method that calls `execute(body, server)`.
3. Call it from the UI with `self.tasks.run(self.ad.your_method, callback, args…)`.

Wrap result lists in `@( … )` so that a single result still serializes as a JSON array in PowerShell 5.1.

**Add a GUID format**
1. Add the formatting branch in `core/guid.py → fmt_guid()`.
2. Add its name to `FORMATS` and `FORMAT_SHORT` in `config.py`.
3. Teach `parse_guids()` to recognize it, if needed.

The details panel, the Format dropdown and the *Copy GUID as* menu pick it up automatically.

**Add an OU attribute**
1. Add it to `-Properties` and to the `[pscustomobject]` in the `_OUS` body.
2. Map it in `core/models.py → build_rows()`.
3. Show it in `ui/details_panel.py`, or as a tree column in `main_window.py → TREE_COLUMNS`.

**Add an export column:** add `(key, header, on_by_default)` to `COLUMNS` in `core/export_columns.py`. If the value isn't a row field, handle it in `value()`.

**Add an export file type:** add a writer in `services/export_service.py`, plus an entry in `FILE_TYPES` and a branch in `export_table()`.

**Change the icon:** replace `assets/app.ico` and `assets/app.png`, or edit `tools/make_icon.py` and run it.

**Change the look:** everything visual is in `ui/theme.py`.

**PowerShell 5.1 compatibility:** don't use `??`, `?.` or ternaries in the PowerShell bodies. Use plain `if` statements, as the existing bodies do.

## Troubleshooting

| Problem | Fix |
|---|---|
| `The specified module 'ActiveDirectory' was not loaded` | Install RSAT AD PowerShell (see Requirements). |
| `Unable to contact the server` | The machine is not on the domain network or VPN, or the chosen DC is down. Set Server to `(auto)`. |
| `Directory object not found` | The search base DN is wrong. Use the **…** picker. |
| Counts are slow | Untick *Load user/computer counts*, or load a smaller search base. |
| Armenian or Cyrillic names show as boxes | The Sylfaen font is missing. Change `DATA_FONT` in `ui/theme.py`. |
| The .exe shows the default icon in Explorer | Windows caches icons. Rename the .exe or restart Explorer. |
| The app was flagged by antivirus | Rebuild with `--onedir --noupx`, or run from source. |

*Created using [Claude](https://claude.ai)*
