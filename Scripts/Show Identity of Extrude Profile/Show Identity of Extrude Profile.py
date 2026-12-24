import adsk.core, adsk.fusion

def describe_profile_item(item):
    lines = []
    if isinstance(item, adsk.fusion.Profile):
        sketch = item.parentSketch
        sketch_name = sketch.name if sketch else "Unknown Sketch"
        comp_name = sketch.parentComponent.name if sketch and sketch.parentComponent else "Unknown Component"
        try:
            idx = -1
            for i in range(sketch.profiles.count):
                if sketch.profiles.item(i) == item:
                    idx = i
                    break
        except:
            idx = -1
        loops = item.profileLoops
        loop_count = loops.count if loops else 0
        try:
            ap = item.areaProperties()
            area = ap.area
            cx, cy, cz = ap.centroid.x, ap.centroid.y, ap.centroid.z
        except:
            area = None
            cx = cy = cz = None
        lines.append("  Profile type: Sketch Profile")
        lines.append("    Component: %s" % comp_name)
        lines.append("    Sketch: %s" % sketch_name)
        lines.append("    Profile index in sketch.profiles: %s" % idx)
        lines.append("    Loop count: %s" % loop_count)
        if area is not None:
            lines.append("    Area: %.6f cm^2" % area)
            lines.append("    Centroid: (%.4f, %.4f, %.4f) cm" % (cx, cy, cz))
    elif isinstance(item, adsk.fusion.BRepFace):
        body = item.body
        body_name = body.name if body else "Unknown Body"
        comp = body.parentComponent.name if body and body.parentComponent else "Unknown Component"
        area = item.area
        try:
            centroid = item.centroid
            cx, cy, cz = centroid.x, centroid.y, centroid.z
        except:
            cx = cy = cz = None
        lines.append("  Profile type: Planar Face")
        lines.append("    Component: %s" % comp)
        lines.append("    Body: %s" % body_name)
        lines.append("    Face token: %s" % item.entityToken)
        lines.append("    Area: %.6f cm^2" % area)
        if cx is not None:
            lines.append("    Centroid: (%.4f, %.4f, %.4f) cm" % (cx, cy, cz))
    else:
        lines.append("  Profile type: Unknown (%s)" % type(item))
    return lines

def describe_extrude(extrude):
    out = []
    out.append("Extrude Feature: %s" % extrude.name)
    prof = extrude.profile
    if prof is None:
        out.append("  profile is None (feature may be non-parametric)")
        return out
    if isinstance(prof, adsk.core.ObjectCollection):
        out.append("  profile is an ObjectCollection with %d item(s):" % prof.count)
        for i in range(prof.count):
            item = prof.item(i)
            out.append("  Item %d:" % i)
            out.extend(describe_profile_item(item))
    else:
        out.append("  profile is a single item:")
        out.extend(describe_profile_item(prof))
    return out

def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        app.userInterface.messageBox("Active product is not a Design.")
        return

    ui = app.userInterface
    selections = ui.activeSelections
    target_extrudes = []

    for i in range(selections.count):
        ent = selections.item(i).entity
        if isinstance(ent, adsk.fusion.ExtrudeFeature):
            target_extrudes.append(ent)

    report = []
    if target_extrudes:
        report.append("Reporting on %d selected extrude feature(s):" % len(target_extrudes))
        for ext in target_extrudes:
            report.extend(describe_extrude(ext))
            report.append("")
    else:
        report.append("No extrude feature currently selected. Reporting on all extrude features in the design:")
        seen_ids = set()
        def walk(comp):
            if id(comp) in seen_ids:
                return
            seen_ids.add(id(comp))
            feats = comp.features.extrudeFeatures
            for i in range(feats.count):
                report.extend(describe_extrude(feats.item(i)))
                report.append("")
        walk(design.rootComponent)
        for occ in design.rootComponent.allOccurrences:
            walk(occ.component)

    ui.messageBox(chr(10).join(report))
