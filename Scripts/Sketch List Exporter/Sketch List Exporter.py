# ---   Sketch listing utility

import adsk.core, adsk.fusion, csv, os, traceback

_handlers = []   # keep handler references alive for the lifetime of the dialog
CMD_ID = 'sketchReportCmd'

# ---------- report logic ----------

def find_external_components(design):
    """Components reached through a referenced (external) occurrence,
    including everything nested beneath one."""
    external = set()
    def walk(occs, inside_external):
        for occ in occs:
            is_ext = inside_external or occ.isReferencedComponent
            if is_ext:
                external.add(occ.component.entityToken)
            walk(occ.childOccurrences, is_ext)
    walk(design.rootComponent.occurrences, False)
    return external

def under_constrained_elements(sk):
    out = []
    for c in sk.sketchCurves:
        if getattr(c, 'isReference', False):
            continue  # projected/linked geometry cannot be constrained
        if not c.isFullyConstrained:
            kind = c.objectType.split('::')[-1]
            try:
                bb = c.boundingBox
                loc = ' near (%.3f, %.3f)' % ((bb.minPoint.x + bb.maxPoint.x) / 2,
                                              (bb.minPoint.y + bb.maxPoint.y) / 2)
            except:
                loc = ''
            out.append('%s%s%s' % (kind, ' construction' if c.isConstruction else '', loc))
    for p in sk.sketchPoints:
        if p.connectedEntities and p.connectedEntities.count > 0:
            continue  # endpoint of a curve, already covered
        if getattr(p, 'isReference', False):
            continue
        if not p.isFullyConstrained:
            g = p.geometry
            out.append('SketchPoint near (%.3f, %.3f)' % (g.x, g.y))
    return out

def build_report(app, include_external, only_under, list_elements, folder):
    design = adsk.fusion.Design.cast(app.activeProduct)
    external = find_external_components(design)
    rows, lines = [], []
    total = full = 0

    for comp in design.allComponents:
        is_ext = comp.entityToken in external
        if is_ext and not include_external:
            continue
        comp_lines = []
        # comp.sketches returns every sketch regardless of sketch or component visibility
        for sk in comp.sketches:
            total += 1
            ok = sk.isFullyConstrained
            full += 1 if ok else 0
            if ok and only_under:
                continue
            status = 'Fully constrained' if ok else 'Under-constrained'
            elems = under_constrained_elements(sk) if (list_elements and not ok) else []
            comp_lines.append('  %s | %s | %d curves | %d dims | sketch %s' % (
                sk.name, status, sk.sketchCurves.count, sk.sketchDimensions.count,
                'visible' if sk.isVisible else 'hidden'))
            for e in elems:
                comp_lines.append('      - ' + e)
            rows.append([comp.name, 'External' if is_ext else 'Local', sk.name, status,
                         sk.sketchCurves.count, sk.sketchDimensions.count,
                         sk.isVisible, '; '.join(elems)])
        if comp_lines:
            lines.append('\n[%s]%s' % (comp.name, ' (external)' if is_ext else ''))
            lines.extend(comp_lines)

    header = 'Document: %s\nSketches examined: %d (fully constrained: %d, under-constrained: %d)' % (
        app.activeDocument.name, total, full, total - full)

    txt_path = os.path.join(folder, 'sketch_report.txt')
    csv_path = os.path.join(folder, 'sketch_report.csv')
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(header + '\n' + '\n'.join(lines))
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Component', 'Origin', 'Sketch', 'Status', 'Curves', 'Dims',
                    'Sketch visible', 'Under-constrained elements'])
        w.writerows(rows)
    return header, len(rows), txt_path, csv_path

# ---------- dialog handlers ----------

class ExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        app = adsk.core.Application.get()
        ui = app.userInterface
        try:
            inputs = args.command.commandInputs
            include_external = inputs.itemById('includeExternal').value
            only_under = inputs.itemById('onlyUnder').value
            list_elements = inputs.itemById('listElements').value

            # Select destination folder
            folder_dialog = ui.createFolderDialog()
            folder_dialog.title = 'Select report destination folder'
            folder_dialog.initialDirectory = os.path.expanduser('~')
            if folder_dialog.showDialog() != adsk.core.DialogResults.DialogOK:
                return
            folder = folder_dialog.folder

            # Generate report
            header, n, txt_path, csv_path = build_report(app, include_external, only_under, list_elements, folder)
            ui.messageBox('%s\n\nSketches listed: %d\n\nSaved to:\n%s\n%s' %
                          (header, n, txt_path, csv_path), 'Sketch report')
        except:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

class DestroyHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        adsk.terminate()   # ends the script once the dialog closes

class CreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        cmd = args.command
        cmd.isOKButtonVisible = True
        cmd.okButtonText = 'Create report'
        inputs = cmd.commandInputs
        inputs.addBoolValueInput('includeExternal', 'Include external components', True, '', False)
        inputs.addBoolValueInput('onlyUnder', 'List only under-constrained sketches', True, '', False)
        inputs.addBoolValueInput('listElements', 'List under-constrained elements in each sketch', True, '', False)
        inputs.addTextBoxCommandInput('note', '', 'Hidden sketches and hidden components are always included.', 2, True)

        on_exec = ExecuteHandler()
        cmd.execute.add(on_exec)
        _handlers.append(on_exec)
        on_destroy = DestroyHandler()
        cmd.destroy.add(on_destroy)
        _handlers.append(on_destroy)

# ---------- entry point ----------

def run(_context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        if not adsk.fusion.Design.cast(app.activeProduct):
            ui.messageBox('Open a Fusion design first.')
            return
        cmd_def = ui.commandDefinitions.itemById(CMD_ID)
        if cmd_def:
            cmd_def.deleteMe()
        cmd_def = ui.commandDefinitions.addButtonDefinition(CMD_ID, 'Sketch Report', 'Report sketch constraint status')
        on_created = CreatedHandler()
        cmd_def.commandCreated.add(on_created)
        _handlers.append(on_created)
        cmd_def.execute()
        adsk.autoTerminate(False)   # keep the script alive while the dialog is open
    except:
        ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
