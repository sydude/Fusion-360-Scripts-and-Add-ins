import adsk.core, adsk.fusion, traceback

app = adsk.core.Application.get()
ui = app.userInterface

try:
    ws = ui.workspaces.itemById('FusionSolidEnvironment')
    
    text = "Panels in FusionSolidEnvironment:\n\n"

    for i in range(ws.toolbarPanels.count):
        panel = ws.toolbarPanels.item(i)
        text += f"ID: {panel.id}   |   Name: {panel.name}\n"

    ui.messageBox(text)

except:
    ui.messageBox("ERROR:\n" + traceback.format_exc())