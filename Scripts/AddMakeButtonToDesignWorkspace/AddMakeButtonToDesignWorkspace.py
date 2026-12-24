import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface

    designWS = ui.workspaces.itemById("FusionSolidEnvironment")
    solidTab = designWS.toolbarTabs.itemById("SolidTab")
    createPanel = solidTab.toolbarPanels.itemById("SolidCreatePanel")

    makeCmdDef = ui.commandDefinitions.itemById("ThreeDprintCmdDef")
    if not makeCmdDef:
        ui.messageBox("MAKE command definition (ThreeDprintCmdDef) not found.")
        return

    existing = createPanel.controls.itemById("ThreeDprintCmdDef")
    if existing:
        ui.messageBox("MAKE button already exists in the Solid tab Create panel.")
        return

    newControl = createPanel.controls.addCommand(makeCmdDef)
    if newControl:
        newControl.isPromoted = True
        newControl.isPromotedByDefault = True
        ui.messageBox("Added MAKE button to the Solid tab Create panel.")
    else:
        ui.messageBox("Failed to add MAKE button control.")
