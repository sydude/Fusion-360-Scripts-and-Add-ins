import adsk.core
import adsk.fusion

def run(_context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    sel = ui.activeSelections

    if sel.count == 0:
        ui.messageBox('Nothing selected. Select a projected sketch element first.')
        return

    output = []

    for i in range(sel.count):
        e = sel.item(i).entity
        output.append(f'[{i}] {type(e).__name__}')

        # Parent sketch
        if hasattr(e, 'parentSketch') and e.parentSketch:
            output.append(f'  Sketch: {e.parentSketch.name}')

        # Referenced entity (the projection source)
        if hasattr(e, 'referencedEntity'):
            try:
                ref = e.referencedEntity
                if ref is None:
                    output.append('  referencedEntity: None (not projected)')
                else:
                    output.append(f'  referencedEntity: {type(ref).__name__}')
                    if hasattr(ref, 'body') and ref.body:
                        body = ref.body
                        output.append(f'    Body: {body.name}')
                        if hasattr(body, 'parentComponent') and body.parentComponent:
                            output.append(f'    Component: {body.parentComponent.name}')
                    if hasattr(ref, 'assemblyContext') and ref.assemblyContext:
                        output.append(f'    Assembly context: {ref.assemblyContext.name}')
            except Exception as ex:
                output.append(f'  referencedEntity: (error) {ex}')
        else:
            output.append('  No referencedEntity property')

        output.append('')

    print('\n'.join(output))
    ui.messageBox('\n'.join(output), 'Projection Source')
