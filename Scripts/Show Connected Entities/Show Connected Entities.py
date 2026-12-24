import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface
    sels = ui.activeSelections

    # Use the first selected sketch point only
    pt = None
    for i in range(sels.count):
        pt = adsk.fusion.SketchPoint.cast(sels.item(i).entity)
        if pt:
            break
    if not pt:
        ui.messageBox('Please select a sketch point first.')
        return

    conn = pt.connectedEntities
    if not conn or len(conn) == 0:
        ui.messageBox('No entities are connected to this point.')
        return

    # Build the report
    lines = []
    for e in conn:
        kind = e.objectType.split('::')[-1]
        role = ''
        if kind in ('SketchArc', 'SketchCircle', 'SketchEllipse', 'SketchEllipticalArc'):
            if e.centerSketchPoint == pt:
                role = ' (point is CENTER)'
        lines.append(f'- {kind}{role}')

    # Replace the selection with the connected entities
    sels.clear()
    for e in conn:
        sels.add(e)

    ui.messageBox(f'{len(conn)} connected entit{"y" if len(conn) == 1 else "ies"} selected:\n\n' + '\n'.join(lines),
                  'Connected Entities')
