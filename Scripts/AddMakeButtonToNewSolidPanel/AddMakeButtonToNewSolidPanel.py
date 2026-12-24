import adsk.core, adsk.fusion, traceback
def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        # Get Design workspace and Solid tab
        designWS = ui.workspaces.itemById("FusionSolidEnvironment")
        solidTab = designWS.toolbarTabs.itemById("SolidTab")
        # Find the existing MAKE command
        makeCmdDef = ui.commandDefinitions.itemById("ThreeDprintCmdDef")
        if not makeCmdDef:
            ui.messageBox(
                "MAKE command definition (ThreeDprintCmdDef) not found."
            )
            return
        # Define our custom panel
        panelId = "CustomMakePanel"
        panelName = "MAKE"
        # Check whether the panel already exists
        makePanel = solidTab.toolbarPanels.itemById(panelId)
        if not makePanel:
            # Create the panel after the Position panel
            makePanel = solidTab.toolbarPanels.add(
                panelId,
                panelName,
                "SnapshotPanel",
                False
            )
        # Check whether the command already exists in our panel
        existing = makePanel.controls.itemById("ThreeDprintCmdDef")
        if existing:
            ui.messageBox(
                "MAKE command already exists in the custom MAKE panel."
            )
            return
        # Add the MAKE command
        newControl = makePanel.controls.addCommand(makeCmdDef)
        if newControl:
            newControl.isPromoted = True
            newControl.isPromotedByDefault = True
            ui.messageBox(
                "Successfully created the MAKE panel and added the MAKE command."
            )
        else:
            ui.messageBox("Failed to add MAKE command.")
    except:
        ui.messageBox(
            "Execution failed:\n{}".format(traceback.format_exc())
        )

def stop(context):
    app = adsk.core.Application.get()
    ui = app.userInterface

    designWS = ui.workspaces.itemById("FusionSolidEnvironment")
    solidTab = designWS.toolbarTabs.itemById("SolidTab")

    makePanel = solidTab.toolbarPanels.itemById("CustomMakePanel")

    if makePanel:
        makePanel.deleteMe()