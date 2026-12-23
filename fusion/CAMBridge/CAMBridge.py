"""CAMBridge experimental Fusion add-in. Uses only the documented public API."""
import json
import traceback
from pathlib import Path
import adsk.core

ROOT = Path(__file__).resolve().parent
PALETTE_ID = 'CAMBridgePaletteV101'
_handlers = []
_ui = None
_palette = None

def _message(ok, message):
    return json.dumps({'ok': ok, 'message': message})

def _commands():
    return {item['id']: item for item in json.loads((ROOT / 'commands.json').read_text(encoding='utf-8'))}

def _candidates(workspace, names):
    """Match only explicitly approved names of visible Manufacture toolbar commands.
    Never guess an ID, traverse internal data, or accept arbitrary HTML command IDs.
    """
    wanted = {name.strip().casefold() for name in names}
    found = {}
    def scan(controls):
        for control in controls:
            if not control.isVisible:
                continue
            command = adsk.core.CommandControl.cast(control)
            if command:
                definition = command.commandDefinition
                if definition and definition.name.strip().casefold() in wanted and control.isEnabled:
                    found[definition.id] = definition
            else:
                dropdown = adsk.core.DropDownControl.cast(control)
                if dropdown:
                    scan(dropdown.controls)
    for panel in workspace.toolbarPanels:
        if panel.isVisible:
            scan(panel.controls)
    return list(found.values())

class PaletteHandler(adsk.core.HTMLEventHandler):
    def __init__(self):
        super().__init__()
    def notify(self, args):
        event = adsk.core.HTMLEventArgs.cast(args)
        try:
            if event.action != 'launch':
                event.returnData = _message(False, 'Unsupported action.')
                return
            data = json.loads(event.data)
            command = _commands().get(data.get('id'))
            if not command or command.get('launch') is not True:
                event.returnData = _message(False, 'This workflow is guidance-only.')
                return
            workspace = _ui.activeWorkspace
            if not workspace or workspace.id != 'CAMEnvironment':
                event.returnData = _message(False, 'Switch to Manufacture and the applicable Milling tab first.')
                return
            matches = _candidates(workspace, command['aliases'])
            if len(matches) != 1:
                event.returnData = _message(False, 'No unique enabled command was found in the active toolbar. Use the manual path shown. Matching commands: ' + str(len(matches)))
                return
            definition = matches[0]
            # Only allow listed dialog-oriented operations. No posting, simulation,
            # regeneration, direct parameter writes, or machine control.
            result = definition.execute()
            event.returnData = _message(bool(result), ('Requested native dialog: ' if result else 'Fusion declined to launch: ') + definition.name)
        except Exception:
            event.returnData = _message(False, 'Fusion could not launch this operation. Use the manual path. No automatic retry.')

def show_palette():
    global _palette
    _palette = _ui.palettes.itemById(PALETTE_ID)
    if not _palette:
        _palette = _ui.palettes.add(PALETTE_ID, 'CAMBridge', (ROOT / 'palette.html').as_uri(), True, True, True, 390, 730, True)
        handler = PaletteHandler()
        _palette.incomingFromHTML.add(handler)
        _handlers.append(handler)
        try:
            _palette.dockingState = adsk.core.PaletteDockingStates.PaletteDockStateRight
        except Exception:
            pass
    _palette.isVisible = True


def run(context):
    global _ui
    _ui = adsk.core.Application.get().userInterface
    try:
        show_palette()
    except Exception:
        error = traceback.format_exc()
        stop(context)
        _ui.messageBox('CAMBridge palette could not open.\n' + error)

def stop(context):
    global _palette
    try:
        if _palette and _palette.isValid:
            _palette.deleteMe()
    finally:
        _handlers.clear()
        _palette = None
