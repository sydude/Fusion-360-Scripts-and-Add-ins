# Fusion360API Python script
import adsk.core, adsk.fusion, traceback

def run(context):
    ui = adsk.core.UserInterface.cast(None)
    try:
        app :adsk.fusion.Application = adsk.core.Application.get()
        ui = app.userInterface

        # mesh body
        msg :str = 'Select MeshBody'
        selFilter :str = 'MeshBodies'
        sel :adsk.core.Selection = selectEntity(msg, selFilter)
        if not sel: return
        mesh = adsk.fusion.MeshBody.cast(sel.entity)

        # guide curve
        msg :str = 'Select Guide Curve'
        selFilter :str = 'SketchCurves,SketchLines,SketchCircles'
        sel :adsk.core.Selection = selectEntity(msg, selFilter)
        if not sel: return
        guideCrv = adsk.fusion.SketchEntity.cast(sel.entity)
        
        # Ask user for number of divisions
        value, cancelled = ui.inputBox(
        'How many sections would you like to create? (1–20)',
        'Mesh Section Count',
        '10'   # default
        )
        
        if cancelled:
            return

        # Convert to integer
        count = int(value)
        
        # Enforce limits 1–20
        count = max(1, min(20, count))
        

        # mesh sections
        createMeshPlanarSections(mesh, guideCrv, count)

        # finish
        ui.messageBox('Done')

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))


def createMeshPlanarSections(
    mesh :adsk.fusion.MeshBody,
    guideCrv :adsk.fusion.SketchEntity,
    count :int):

    # --Support function--
    def createMeshSection(
        mesh :adsk.fusion.MeshBody,
        plane :adsk.fusion.ConstructionPlane):

        app = adsk.core.Application.get()
        ui = app.userInterface
        sels = ui.activeSelections

        app.executeTextCommand(u'Commands.Start ParaMeshPlanarSectionCommand')

        app.executeTextCommand(u'UI.EnableCommandInput infoBodyToModify')
        sels.add(mesh)

        app.executeTextCommand(u'UI.EnableCommandInput planeSelectionInfo')
        sels.add(plane)

        app.executeTextCommand(u'NuCommands.CommitCmd')
    # ----

    comp :adsk.fusion.Component = guideCrv.parentSketch.parentComponent

    # create ValueInput
    ValIpt = adsk.core.ValueInput
    valIpts = [ValIpt.createByReal(v/count) for v in range(count)]

    # create Section
    planes :adsk.fusion.ConstructionPlanes = comp.constructionPlanes

    for ratio in valIpts:
        # Plane
        planeIpt :adsk.fusion.ConstructionPlaneInput = planes.createInput()
        planeIpt.setByDistanceOnPath(guideCrv, ratio)
        plane :adsk.fusion.ConstructionPlane = planes.add(planeIpt)
        plane.isLightBulbOn = False

        # Mesh Section
        createMeshSection(mesh, plane)

        adsk.doEvents()

def selectEntity(
        msg :str, 
        filterStr :str) -> adsk.core.Selection :

    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        sel = ui.selectEntity(msg, filterStr)
        return sel
    except:
        return None