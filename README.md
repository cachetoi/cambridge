# CAMBridge v0.1.1

Independent CAM workflow and accessibility companion for experienced machinists moving to Autodesk Fusion. Experimental: command mappings are advisory, and live Fusion compatibility is still being tested. Neither Autodesk nor Mastercam endorses this project.

## Install on Windows or macOS

1. Download the **CAMBridge-v0.1.1-fusion.zip** asset from [Releases](https://github.com/cachetoi/cambridge/releases), once published. The adjacent .sha256 file contains the expected SHA-256. On Windows, use `Get-FileHash -Algorithm SHA256 "path-to-zip"` and compare the full hash.
2. Extract the ZIP. Select the inner **CAMBridge** folder that contains CAMBridge.py, CAMBridge.manifest, commands.json, palette.html, update.py and Update-CAMBridge.cmd.
3. Keep a dedicated installed copy separate from the Git repository. With Fusion closed, copy the whole CAMBridge folder into:
   - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns`
   - macOS: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns`
   The CAMBridge subfolder will not exist until you copy it there.
4. Open Fusion and a document. In Design, use the Utilities or Tools toolbar tab → Add-Ins → Scripts and Add-Ins. Select Add-Ins, then CAMBridge, then Run. If using a custom location, use the plus/Add from Device button and select the **inner CAMBridge folder**. Do not select the entire repository or a single .py file. If using GitHub's Code → Download ZIP instead, the folder is `cambridge-main/fusion/CAMBridge`.
5. The palette opens directly on Run; v0.1.1 intentionally bypasses the custom toolbar panel that triggered an invalid parameter ID error. Switch to Manufacture for eligible commands. If closed, stop and run the add-in again. Run on startup is off by default.

## Updates

The palette checks GitHub's public latest full release when it opens, with an optional Check for updates button. Network work runs in a background thread. A failed check does not prevent use. It does not download or execute update code.

**Windows external updater (Python 3.9+ installed separately):**

1. Save your Fusion work and close all Fusion windows.
2. Open your installed CAMBridge folder, then double-click Update-CAMBridge.cmd. It checks for a newer published release and displays the proposed version.
3. Type UPDATE only if you want to install. No changes occur on cancellation. The updater downloads the exact versioned ZIP and checksum from the official repository, validates archive entries, version, size and Python syntax, stages files, and renames the current installation to a sibling backup before swapping in the new version. It verifies that Fusion appears closed. Keep Fusion closed during the update.
4. Reopen Fusion and run CAMBridge. Do not machine from unverified mappings.

For an offline update, open PowerShell outside the add-in folder. Put the release ZIP and matching .sha256 file together and run:
```powershell
py -3 "C:\path\to\CAMBridge\update.py" --zip "C:\path\to\CAMBridge-v0.1.2-fusion.zip"
```
The version in this example is illustrative. No network access is required for offline validation. The updater requires Python 3.9+ and the Windows tasklist command. The online update check works on macOS but automated installation is Windows-only.

The updater refuses Git working trees. It operates only on the identified CAMBridge installation; it does not modify Fusion files. It may reject locked folders or unexpected package formats. A failed or offline check does not imply the installed version is current. Normal releases must use stable numeric tags (vX.Y.Z); prereleases and drafts are ignored. The updater expects a public repository. HTTPS and SHA-256 protect delivery integrity but are not independent code signing or protection from compromise of the publishing account.

### Manual installation or recovery (no Python required)

Close Fusion. Verify the ZIP against the published sidecar, extract to a temporary directory, rename the existing installed CAMBridge directory to a unique name such as CAMBridge-manual-backup outside the AddIns directory, then copy the new inner CAMBridge folder into AddIns. Never merge files into an old installation. Reopen Fusion and run it. Keep the backup until you confirm the new version works.

### Rollback

If the automatic installation passes but the new add-in does not load, close Fusion and run from outside the add-in folder:
```powershell
py -3 "C:\path\to\CAMBridge\update.py" --rollback
```
Confirm ROLLBACK to restore the most recent retained backup. The replaced version is retained in a separate displaced folder. Alternatively, close Fusion and move the current folder out of AddIns, then rename the desired retained .CAMBridge-backup-* folder to CAMBridge. Backups contain the entire old installation (including any local files). Preferences held by Fusion's browser storage are separate and may not survive a version change.

If interrupted mid-swap, close Fusion and check the parent folder for .CAMBridge-backup-* and .CAMBridge-stage-* directories. If CAMBridge is missing, restore the original backup by renaming it CAMBridge. Remove .CAMBridge-update.lock only after confirming no update process is running. Never delete the only backup. A normal caught swap failure attempts to restore automatically; power loss or filesystem failure may require this manual recovery.

## Browser preview

Open index.html locally or enable GitHub Pages at the root. Search, favorites, mapping types and preferences are shared with the native palette. Browser actions are simulated and the update checker is shown only in Fusion.

## Development and release

- Canonical UI: src/template.html; command catalog: src/commands.json.
- Native package: fusion/CAMBridge.
- Build: `python src/build.py`.
- Tests: `python -m unittest discover -s tests -v`.
- Package: `python src/package_release.py --tag v0.1.1`.
- For a new release, update the manifest version, rebuild generated UI, run tests, commit and push main. Push a matching *new* version tag. GitHub Actions verifies the build and tests, produces the ZIP and SHA-256 sidecar, then publishes them to Releases. The release job requires permission to write repository contents. Review Actions and Releases to confirm success before directing testers there. Never move a previously published version tag.
- The manifest, ZIP name, release tag and displayed UI version must agree. A source ZIP from GitHub is not the install asset used by the updater.

v0.1.1 is an early public experimental build, not a production-certified manufacturing tool. Tests cover offline project integrity, release selection, archive validation, simulated installation failures and rollback, and mocked palette startup. Windows updater execution, the embedded Fusion browser and live native command launching still need verification. No automatic toolpath generation, parameter translation, NC code output, or machine control is provided.

## Official reference docs

- Fusion install instructions: https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/How-to-install-an-ADD-IN-and-Script-in-Fusion-360.html
- Fusion palettes: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Palettes_UM.htm
- Fusion command execution: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_CommandDefinition_execute.htm
- GitHub releases API: https://docs.github.com/en/rest/releases/releases
