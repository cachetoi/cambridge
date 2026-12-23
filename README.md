# CAMBridge v0.1.0

An independent workflow translator for machinists moving between CAM environments. This early prototype provides an original, accessible companion interface rather than reproducing either company's interface. Fusion remains responsible for all machining operations.

## Try it without installing Autodesk Fusion

1. Extract this ZIP.
2. Double-click `index.html` (Chrome, Edge, Firefox, Safari). No internet connection, npm, backend or Autodesk account is needed for the demo.
3. Search for Dynamic Mill, pocket, WCS, or Backplot. Filter by task or mapping confidence, save favorites, change theme and font size, and preview dialog requests.
4. The demo never invokes Fusion or creates a toolpath. The status after a preview explicitly says that no Fusion command ran.

## Host it on GitHub Pages

Create a new repository under your own GitHub account, e.g. `cambridge` (name not cleared for commercial use). Upload the contents of this directory, including the top-level index.html. In Settings → Pages, select **Deploy from a branch**, **main**, and **/ (root)**. GitHub will show the actual published URL. You may instead use GitHub Desktop to commit and push. No external dependencies or build step are needed for Pages.

With a configured GitHub CLI/account, from the extracted folder:

```sh
git init
git add .
git commit -m "Initial CAM workflow companion prototype"
git branch -M main
gh repo create cambridge --private --source=. --remote=origin --push
```

Use a public repo for free public Pages, or a compatible GitHub plan for private repos. Review rights and permissions before making the project public. These commands are instructions, not an already-created repository.

## Install the experimental native add-in

Fusion is required for this part. Use the version and license appropriate for your use.
1. Copy the complete `fusion/CAMBridge` directory to a local folder.
2. In Fusion open Utilities → Scripts and Add-Ins → Add-Ins.
3. Use the add-from-device / plus button to select the **CAMBridge directory**, or place it in the user add-ins location and refresh.
   - Windows default: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\CAMBridge`
   - macOS common location: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/CAMBridge`
   The UI varies between builds; prefer the add-from-device route.
4. Select CAMBridge and Run. Go to Manufacture; use the CAMBridge tab → Open CAMBridge. The palette is resizable. If it opens automatically, use it normally.
5. In the applicable native Milling toolbar/tab, select a workflow and choose Open native dialog. The add-in checks actual exposed toolbar controls for an exact approved name and executes only a unique enabled match. It does not fabricate command IDs. If unavailable, use the displayed manual path.
6. Stop the add-in from Scripts and Add-Ins to remove its controls. Run on startup is disabled by default.

**Native integration has not yet been smoke-tested in Autodesk Fusion.** A local browser cannot validate the embedded Fusion browser, tab/palette compatibility, or command execution. Test on a disposable project first. Command labels, paths and availability vary by Fusion version, language and license. This release assumes English.

## Safety & scope

- 15 candidate mappings, not authoritative equivalence. Expert validation required.
- No automatic toolpath generation, machine control, G-code export, cuts, or parameter translation.
- Native dialog requests only for explicitly allowlisted operation categories, with ambiguity rejected and guidance-only fallback.
- No credentials, external network calls, proprietary vendor assets, internals, or license workarounds.
- Browser preferences are local only; favorites/theme/font may not be shared between browsers.
- The interface is keyboard accessible by design; formal accessibility and native compatibility remain unverified.
- Autodesk Fusion and Mastercam names refer to respective products. Independent project, no affiliation or endorsement. Review current licenses, trademark usage and marketplace terms before public distribution or sale.

## Project structure

- `index.html`: complete standalone demo, also the GitHub Pages entry point.
- `fusion/CAMBridge/`: native add-in, manifest, embedded interface and mapping file.
- `src/commands.json`: canonical command mapping catalog.
- `src/template.html`: canonical UI.
- `src/build.py`: generates both browser and embedded HTML and native mapping data.
- `tests/test_project.py`: offline integrity tests.

Rebuild: `python src/build.py`  
Test: `python -m unittest discover -s tests -v`

## Reference documentation

- Fusion UI: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/UserInterface_UM.htm
- Palette integration: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Palettes_UM.htm
- Command execution: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_CommandDefinition_execute.htm
- CAM API: https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/cam_CAM.htm
- 2D Adaptive Roughing: https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/GUIDA73542E9-ED9C-4BD9-A87D-3A0ECA8BEB41.htm
- 2D Offset Roughing: https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/GUID67DC60DE-EE42-4BC4-B50D-B28D938D146E.htm

Prototype source for evaluation; no vendor code or artwork is included. Verify licensing strategy before release.
