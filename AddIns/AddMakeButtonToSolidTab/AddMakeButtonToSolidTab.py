import adsk.core, adsk.fusion, traceback

app = adsk.core.Application.get()
ui = app.userInterface

WORKSPACE_ID = "FusionSolidEnvironment"
TAB_ID = "SolidTab"
PANEL_ID = "SolidCreatePanel"
MAKE_CMD_ID = "ThreeDprintCmdDef"


def _get_panel():
    designWS = ui.workspaces.itemById(WORKSPACE_ID)
    solidTab = designWS.toolbarTabs.itemById(TAB_ID)
    return solidTab.toolbarPanels.itemById(PANEL_ID)


def run(context):
    try:
        panel = _get_panel()
        makeCmdDef = ui.commandDefinitions.itemById(MAKE_CMD_ID)
        if not makeCmdDef:
            app.log("AddMakeButtonToSolidTab: MAKE command definition not found.")
            return

        existing = panel.controls.itemById(MAKE_CMD_ID)
        if existing:
            app.log("AddMakeButtonToSolidTab: MAKE button already present.")
            return

        newControl = panel.controls.addCommand(makeCmdDef)
        if newControl:
            newControl.isPromoted = True
            newControl.isPromotedByDefault = True
            app.log("AddMakeButtonToSolidTab: MAKE button added to Solid tab Create panel.")
        else:
            app.log("AddMakeButtonToSolidTab: failed to add MAKE button control.")
    except:
        app.log("AddMakeButtonToSolidTab run failed:\n{}".format(traceback.format_exc()))


def stop(context):
    try:
        panel = _get_panel()
        existing = panel.controls.itemById(MAKE_CMD_ID)
        if existing:
            existing.deleteMe()
            app.log("AddMakeButtonToSolidTab: MAKE button control removed on stop.")
    except:
        app.log("AddMakeButtonToSolidTab stop failed:\n{}".format(traceback.format_exc()))
