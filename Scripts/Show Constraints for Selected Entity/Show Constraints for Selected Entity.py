import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface
    design = adsk.fusion.Design.cast(app.activeProduct)
    sels = ui.activeSelections

    targets = []
    for i in range(sels.count):
        e = sels.item(i).entity
        if isinstance(e, (adsk.fusion.SketchPoint, adsk.fusion.SketchCurve)):
            targets.append(e)
    if not targets:
        ui.messageBox('Select a sketch point or curve first.')
        return

    found = {}
    for e in targets:
        cons = list(e.geometricConstraints)
        if isinstance(e, adsk.fusion.SketchCurve):
            for pt in (e.startSketchPoint, e.endSketchPoint):
                cons += list(pt.geometricConstraints)
        for c in cons:
            found[c.entityToken] = (c, getattr(e, 'assemblyContext', None))

    sels.clear()
    count = 0
    for c, ctx in found.values():
        occ = ctx or design.activeOccurrence
        obj = c
        if occ is not None and hasattr(c, 'createForAssemblyContext'):
            p = c.createForAssemblyContext(occ)
            if p is not None:
                obj = p
        if sels.add(obj):
            count += 1

    if count == 0:
        ui.messageBox('No Constraints Found')
    else:
        ui.messageBox(f'{count} Constraints Found and Selected')
