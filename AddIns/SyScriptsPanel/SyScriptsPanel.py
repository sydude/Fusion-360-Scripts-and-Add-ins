"""Personal script launchers in the SOLID and SKETCH tabs."""
import json
import os
import traceback
import adsk.core
import shutil

# Edit this list to add existing scripts and add-ins. Paths identify FOLDERS.
API_FOLDER = os.path.expanduser('~/Library/Application Support/Autodesk/Autodesk Fusion 360/API')
ENTRIES = [
    {
        'id': 'SketchListExport',
        'name': 'Sketch List Exporter',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Sketch List Exporter'),
        'tooltip': 'Exports all sketches to a CSV file',
    },
    {
        'id': 'ShowEntityConstraints',
        'name': 'Show Constraints for Selected Entity',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Constraints for Selected Entity'),
        'tooltip': 'Show constraints for the currently selected element',
    },
    {
        'id': 'ShowConnectedEntities',
        'name': 'Show Connected Entities',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Connected Entities'),
        'tooltip': 'Show entities connected to the currently selected element',
    },
    {
        'id': 'SelectedReferences',
        'name': 'Show Selected Element References',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Selected Element References'),
        'tooltip': 'Show references for the currently selected elements',
        'promoted': False,
    },
    {
        'id': 'ShowSimplifiedEntityTokenInfo',
        'name': 'Show Simplified Entity Token Info',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Simplified Entity Token Info'),
        'tooltip': 'Show simplified token info for the currently selected element',
    },
    {
        'id': 'ShowExtendedEntityTokenInfo',
        'name': 'Show Extended Entity Token Info',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Extended Entity Token Info'),
        'tooltip': 'Show extended token info for the currently selected element',
    },
    {
        'id': 'ShowExtrudeProfileIdentity',
        'name': 'Show Identity of Extrude Profile',
        'folder': os.path.join(API_FOLDER, 'Scripts', 'Show Identity of Extrude Profile'),
        'tooltip': 'Show identity of the currently selected profile',
    },
    {
        'id': 'ScriptsManager',
        'name': 'Scripts and Add-Ins...',
        'command_id': 'ScriptsManagerCommand',
        'promoted': True,
        'icon': 'resources/ScriptsManager',
    },
]
# These positions follow the marked-up screenshot: after Inspect, before Insert.
PANELS = (
    ('SolidTab', 'SyScriptsPanel_Solid', 'InspectPanel'),
    ('SketchTab', 'SyScriptsPanel_Sketch', 'InspectPanel'),
)
PREFIX = 'SyScriptsPanel_'
EVENT_ID = PREFIX + 'Launch'
app = adsk.core.Application.get()
ui = app.userInterface
_handlers = []
_panels = []
_definitions = []
_entries_by_command = {}
_custom_event = None

def report_error():
    details = traceback.format_exc()
    app.log('SyScriptsPanel:\n' + details)
    ui.messageBox(details, 'Scripts Panel Error')

class LaunchStartingHandler(adsk.core.ApplicationCommandEventHandler):
    def notify(self, args):
        try:
            if args.commandId not in _entries_by_command:
                return
            # This button only dispatches a script: don't start an empty command
            # that would terminate Select and clear the current selections.
            args.isCanceled = True
            app.fireCustomEvent(EVENT_ID, json.dumps({'id': args.commandId}))
        except Exception:
            report_error()

class LaunchHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        try:
            entry = _entries_by_command.get(json.loads(args.additionalInfo)['id'])
            if entry is None:
                return
            folder = os.path.abspath(os.path.expanduser(entry['folder']))
            if not os.path.isdir(folder):
                raise FileNotFoundError('Script/add-in folder does not exist:\n' + folder)
            script = app.scripts.itemByPath(folder)
            if script is None:
                script = app.scripts.addExisting(folder)
            if script is None:
                raise RuntimeError('Fusion could not load the script/add-in:\n' + folder)
            if script.isRunning:
                ui.messageBox(entry['name'] + ' is already running.', 'Scripts')
                return
            # Normal one-shot scripts finish synchronously. Add-ins and scripts
            # that intentionally stay alive must not be waited on.
            wait = not script.isAddIn and entry.get('wait_for_finish', True)
            if not script.run(wait):
                raise RuntimeError('Fusion could not start:\n' + entry['name'])
        except Exception:
            report_error()

def run(_context):
    global _custom_event
    if _panels:
        return
    try:
        workspace = ui.workspaces.itemById('FusionSolidEnvironment')
        if workspace is None:
            raise RuntimeError('The Design workspace was not found.')
        ids = [entry['id'] for entry in ENTRIES]
        if len(ids) != len(set(ids)):
            raise ValueError('Each ENTRIES item must have a unique id.')
        if sum(bool(entry.get('promoted', False)) for entry in ENTRIES) != 1:
            raise ValueError('Exactly one ENTRIES item must be promoted.')
        _custom_event = app.registerCustomEvent(EVENT_ID)
        if _custom_event is None:
            raise RuntimeError('Could not register the launcher event.')
        launcher = LaunchHandler()
        _custom_event.add(launcher)
        _handlers.append((_custom_event, launcher))
        starting = LaunchStartingHandler()
        ui.commandStarting.add(starting)
        _handlers.append((ui.commandStarting, starting))
        for entry in ENTRIES:
            if entry.get('command_id'):
                if entry.get('icon'):
                    definition = ui.commandDefinitions.itemById(entry['command_id'])
                    definition.resourceFolder = os.path.join(os.path.dirname(__file__), entry['icon'])
                continue
            command_id = PREFIX + entry['id']
            icon = ''
            source = os.path.join(entry['folder'], entry.get('icon', 'FusionScriptIcon.svg'))
            if os.path.isfile(source):
                icon = os.path.join(os.path.dirname(__file__), 'resources', entry['id'])
                os.makedirs(icon, exist_ok=True)
                for filename in ('16x16.svg', '32x32.svg'):
                    shutil.copyfile(source, os.path.join(icon, filename))
            definition = ui.commandDefinitions.addButtonDefinition(
                command_id, entry['name'], entry.get('tooltip', entry['name']), icon)
            if definition is None:
                raise RuntimeError('Could not create command: ' + command_id)
            _definitions.append(definition)
            _entries_by_command[command_id] = entry
        for tab_id, panel_id, after_id in PANELS:
            tab = workspace.toolbarTabs.itemById(tab_id)
            if tab is None:
                raise RuntimeError('Toolbar tab not found: ' + tab_id)
            panel = tab.toolbarPanels.add(panel_id, 'Scripts', after_id, False)
            if panel is None:
                raise RuntimeError('Could not create panel: ' + panel_id)
            _panels.append(panel)
            for entry in ENTRIES:
                command_id = entry.get('command_id') or PREFIX + entry['id']
                definition = ui.commandDefinitions.itemById(command_id)
                if definition is None:
                    raise RuntimeError('Command not found: ' + command_id)
                control = panel.controls.addCommand(definition)
                promoted = entry.get('promoted', False)
                control.isPromotedByDefault = promoted
                control.isPromoted = promoted
    except Exception:
        report_error()
        stop(_context)

def stop(_context):
    global _custom_event
    for event, handler in reversed(_handlers):
        try:
            event.remove(handler)
        except Exception:
            app.log(traceback.format_exc())
    _handlers.clear()
    for collection in (_panels, _definitions):
        for item in reversed(collection):
            try:
                if item.isValid:
                    item.deleteMe()
            except Exception:
                app.log(traceback.format_exc())
        collection.clear()
    _entries_by_command.clear()
    if _custom_event is not None:
        app.unregisterCustomEvent(EVENT_ID)
        _custom_event = None
