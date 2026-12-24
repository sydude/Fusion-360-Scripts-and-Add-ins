import adsk.core, adsk.fusion, traceback

app = adsk.core.Application.get()
ui = app.userInterface

try:
    ws = ui.workspaces.itemById('FusionSolidEnvironment')
    if not ws:
        ui.messageBox("Solid workspace not found.")
        raise ValueError()

    panel = ws.toolbarPanels.itemById('SolidScriptsAddinsPanel')
    if not panel:
        ui.messageBox("Panel not found.")
        raise ValueError()

    dead = panel.controls.itemById('MeshPlanarSectionsCmd_Control')

    if dead:
        try:
            dead.deleteMe()
            ui.messageBox("Stale control FOUND and DELETED.")
        except:
            ui.messageBox("Stale control exists but could NOT be deleted. (Fusion bug)")
    else:
        ui.messageBox("No stale control found.")

except:
    ui.messageBox(traceback.format_exc())
