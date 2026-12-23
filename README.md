# CAMBridge v0.1.2

Independent CAM workflow and accessibility companion for experienced machinists moving to Autodesk Fusion. Experimental: command mappings are advisory, and live Fusion compatibility is still being tested. Neither Autodesk nor Mastercam endorses this project.

## Quick start — Windows

1. Open [the latest CAMBridge release](https://github.com/cachetoi/cambridge/releases/latest). Under **Assets**, download **CAMBridge-v0.1.2-windows-setup.zip** (or the newest equivalent). Do not download GitHub's Source code ZIP. Compare its SHA-256 using the matching .sha256 file if you want to independently verify the download.
2. Right-click the downloaded ZIP and select **Extract All**. Open the extracted folder.
3. Save your work and close Fusion completely. Double-click **Install-CAMBridge.cmd**, review the install path and type **INSTALL**. No separate Python installation or administrator privileges are needed on a standard Windows installation. No execution policy is changed.
4. Open Autodesk Fusion and a design. Switch to **Design**. In the top toolbar open **Utilities** (sometimes **Tools**) → **Add-Ins** → **Scripts and Add-Ins**. Select **Add-Ins**, find CAMBridge and choose **Run**. The palette opens directly. Switch to **Manufacture** when using machining command mappings.

That's it. No file copying, PowerShell commands, or custom folder selection needed. If you already have CAMBridge listed from an older custom folder in Downloads, stop/remove that registration in Scripts and Add-Ins (do not delete your project files), then run the new standard-location copy. Use the Add-Ins dialog's Details or Open File Location to confirm the registered path if there are duplicates.

## Updating on Windows

Download the newest **windows-setup.zip**, extract it, close Fusion and run **Install-CAMBridge.cmd** again. It refuses downgrades, verifies payload hashes, requires confirmation, stages the files and retains any previous standard-location install in the sibling `API/CAMBridge-backups` directory. The installer can also repair the same version. The Windows executable launcher uses standard PowerShell commands with no policy override. If your organization blocks the launcher, use the manual installation method or ask your administrator.

## Manual installation — Windows and macOS

1. Download the **fusion.zip** asset (the smaller native add-in ZIP) and matching SHA-256 file. Extract the ZIP.
2. With Fusion closed, copy the inner **CAMBridge** folder containing CAMBridge.py, CAMBridge.manifest, commands.json, palette.html, update.py and Update-CAMBridge.cmd to:
   - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns`
   - macOS: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns`
   The CAMBridge subfolder will not exist until you copy it. If replacing an existing folder, move the previous installation outside AddIns first.
3. Reopen Fusion, open a design and follow the Run steps above. Alternatively select **+ / Add from Device** in the Add-Ins dialog and select the whole inner CAMBridge folder. Never choose the full GitHub repository or just its Python file. GitHub source downloads contain the inner folder at `cambridge-main/fusion/CAMBridge`.

The v0.1.1 startup hotfix remains in place: CAMBridge opens as a palette, bypassing the toolbar panel that caused the invalid parameter ID error. Run on startup is off by default.

## Optional automatic download updater

The recommended simple update path is the Windows setup ZIP above. The existing Python-based external updater remains available for users with Python installed.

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
The ZIP version in this example is illustrative. No network access is required for offline validation. The updater requires Python 3.9+ and the Windows tasklist command. The online update check works on macOS but automated installation is Windows-only.

The updater refuses Git working trees. It operates only on the identified CAMBridge installation; it does not modify Fusion files. It may reject locked folders or unexpected package formats. A failed or offline check does not imply the installed version is current. Normal releases must use stable numeric tags (vX.Y.Z); prereleases and drafts are ignored. The updater expects a public repository. HTTPS and SHA-256 protect delivery integrity but are not independent code signing or protection from compromise of the publishing account.

### Manual installation or recovery (no Python required)

Close Fusion. Verify the ZIP against the published sidecar, extract to a temporary directory, rename the existing installed CAMBridge directory to a unique name such as CAMBridge-manual-backup outside the AddIns directory, then copy the new inner CAMBridge folder into AddIns. Never merge files into an old installation. Reopen Fusion and run it. Keep the backup until you confirm the new version works.

### Rollback

For installations using the Windows setup ZIP, close Fusion, move the current CAMBridge folder out of AddIns, and copy the desired previous folder from `API/CAMBridge-backups` into AddIns as CAMBridge. The Python updater rollback below applies to its own separately retained backups.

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
- Package: `python src/package_release.py --tag v0.1.2`.
- For a new release, update the manifest version, rebuild generated UI, run tests, commit and push main. Push a matching *new* version tag. GitHub Actions verifies the build and tests, produces both the native ZIP and Windows setup ZIP with SHA-256 sidecars. Publication also requires the Windows CI installer tests to pass. The release job requires permission to write repository contents. Review Actions and Releases to confirm success before directing testers there. Never move a previously published version tag.
- The manifest, ZIP name, release tag and displayed UI version must agree. A source ZIP from GitHub is not the install asset used by the updater.

v0.1.2 is an early public experimental build, not a production-certified manufacturing tool. Tests cover offline project integrity, release selection, archive validation, simulated installation failures and rollback, and mocked palette startup. Windows setup cancellation, installation, backup and tamper rejection are tested by the Windows CI job before publication; actual Windows CI has not run in this development workspace. Windows updater execution, the embedded Fusion browser and live native command launching still need verification. No automatic toolpath generation, parameter translation, NC code output, or machine control is provided.

## Official reference docs

- Fusion install instructions: https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/How-to-install-an-ADD-IN-and-Script-in-Fusion-360.html
- Fusion palettes: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Palettes_UM.htm
- Fusion command execution: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_CommandDefinition_execute.htm
- GitHub releases API: https://docs.github.com/en/rest/releases/releases
