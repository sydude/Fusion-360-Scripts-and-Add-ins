import adsk.core, adsk.fusion, traceback, json, os, tempfile

ADDIN_NAME = "ProfileDuplicator"
CMD_ID     = "profileDuplicatorCmd"
PANEL_ID   = "SolidScriptsAddinsPanel"
STATE_FILE = os.path.join(tempfile.gettempdir(), "pd_state.json")
_handlers  = []

PLANE_TYPES = [
    "Offset Plane",
    "Plane at Angle",
    "Plane Along Path",
    "Midplane",
    "Tangent Plane",
    "Through Two Edges",
    "Through Three Points",
    "Perpendicular Plane",
]

# IDs of all plane-basis inputs grouped by plane type
PLANE_BASIS_IDS = {
    "Offset Plane"         : ["pb_face",  "pb_offset"],
    "Plane at Angle"       : ["pb_edge",  "pb_plane", "pb_angle"],
    "Plane Along Path"     : ["pb_path",  "pb_pdist"],
    "Midplane"             : ["pb_mid1",  "pb_mid2"],
    "Tangent Plane"        : ["pb_cyl",   "pb_tref"],
    "Through Two Edges"    : ["pb_edg1",  "pb_edg2"],
    "Through Three Points" : ["pb_pt1",   "pb_pt2",  "pb_pt3"],
    "Perpendicular Plane"  : ["pb_pedge", "pb_ppt"],
}
ALL_PB_IDS = [iid for ids in PLANE_BASIS_IDS.values() for iid in ids]
ALL_PB_IDS = list(dict.fromkeys(ALL_PB_IDS))  # dedupe, preserve order

# ---- geometry helpers ----
def read_selected_curves(sel_input):
    lines, arcs = [], []
    for i in range(sel_input.selectionCount):
        ent  = sel_input.selection(i).entity
        line = adsk.fusion.SketchLine.cast(ent)
        arc  = adsk.fusion.SketchArc.cast(ent)
        if line and not line.isConstruction:
            sp = line.startSketchPoint.geometry
            ep = line.endSketchPoint.geometry
            lines.append((sp.x, sp.y, ep.x, ep.y))
        elif arc and not arc.isConstruction:
            ctr = arc.centerSketchPoint.geometry
            sp  = arc.startSketchPoint.geometry
            ep  = arc.endSketchPoint.geometry
            arcs.append((ctr.x, ctr.y, arc.radius, sp.x, sp.y, ep.x, ep.y))
    return lines, arcs

def read_whole_sketch(sketch):
    lines, arcs = [], []
    for i in range(sketch.sketchCurves.sketchLines.count):
        l = sketch.sketchCurves.sketchLines.item(i)
        if not l.isConstruction:
            sp = l.startSketchPoint.geometry
            ep = l.endSketchPoint.geometry
            lines.append((sp.x, sp.y, ep.x, ep.y))
    for i in range(sketch.sketchCurves.sketchArcs.count):
        a = sketch.sketchCurves.sketchArcs.item(i)
        if not a.isConstruction:
            ctr = a.centerSketchPoint.geometry
            sp  = a.startSketchPoint.geometry
            ep  = a.endSketchPoint.geometry
            arcs.append((ctr.x, ctr.y, a.radius, sp.x, sp.y, ep.x, ep.y))
    return lines, arcs

def paste_geometry(sketch, lines, arcs):
    slo = sketch.sketchCurves.sketchLines
    sao = sketch.sketchCurves.sketchArcs
    for sx,sy,ex,ey in lines:
        slo.addByTwoPoints(
            adsk.core.Point3D.create(sx,sy,0),
            adsk.core.Point3D.create(ex,ey,0))
    for cx,cy,r,sax,say,eax,eay in arcs:
        sao.addByCenterStartEnd(
            adsk.core.Point3D.create(cx, cy,  0),
            adsk.core.Point3D.create(sax,say, 0),
            adsk.core.Point3D.create(eax,eay, 0))

# ---- show/hide plane-basis inputs based on selected type ----
def refresh_plane_basis(inputs, plane_type):
    wanted = PLANE_BASIS_IDS.get(plane_type, [])
    for iid in ALL_PB_IDS:
        item = inputs.itemById(iid)
        if item:
            visible = (iid in wanted)
            item.isVisible = visible
            # Hidden selection inputs must have min=0 or they block OK
            sel = adsk.core.SelectionCommandInput.cast(item)
            if sel is not None:
                if visible:
                    sel.setSelectionLimits(1, 1)
                else:
                    sel.setSelectionLimits(0, 1)

# ---- build the plane via API from the dialog inputs ----
def build_plane(comp, plane_type, inputs):
    cp = comp.constructionPlanes.createInput()
    if plane_type == "Offset Plane":
        ent  = inputs.itemById("pb_face").selection(0).entity
        dist = adsk.core.ValueInput.createByString(
            inputs.itemById("pb_offset").expression)
        cp.setByOffset(ent, dist)
    elif plane_type == "Plane at Angle":
        edge  = inputs.itemById("pb_edge").selection(0).entity
        plane = inputs.itemById("pb_plane").selection(0).entity
        ang   = adsk.core.ValueInput.createByString(
            inputs.itemById("pb_angle").expression)
        cp.setByAngle(edge, ang, plane)
    elif plane_type == "Plane Along Path":
        path_ent = inputs.itemById("pb_path").selection(0).entity
        path_obj = adsk.fusion.Path.create(
            path_ent, adsk.fusion.ChainedCurveOptions.noChainedCurves)
        dist = adsk.core.ValueInput.createByString(
            inputs.itemById("pb_pdist").expression)
        cp.setByPath(path_obj,
            adsk.fusion.PathDistanceTypes.ProportionalPathDistanceType, dist)
    elif plane_type == "Midplane":
        p1 = inputs.itemById("pb_mid1").selection(0).entity
        p2 = inputs.itemById("pb_mid2").selection(0).entity
        cp.setByTwoPlanes(p1, p2)
    elif plane_type == "Tangent Plane":
        cyl = adsk.fusion.BRepFace.cast(
            inputs.itemById("pb_cyl").selection(0).entity)
        ref = inputs.itemById("pb_tref").selection(0).entity
        cp.setByTangent(cyl, adsk.core.ValueInput.createByReal(0.0), ref)
    elif plane_type == "Through Two Edges":
        e1 = inputs.itemById("pb_edg1").selection(0).entity
        e2 = inputs.itemById("pb_edg2").selection(0).entity
        cp.setByTwoEdges(e1, e2)
    elif plane_type == "Through Three Points":
        p1 = inputs.itemById("pb_pt1").selection(0).entity
        p2 = inputs.itemById("pb_pt2").selection(0).entity
        p3 = inputs.itemById("pb_pt3").selection(0).entity
        cp.setByThreePoints(p1, p2, p3)
    elif plane_type == "Perpendicular Plane":
        edge = inputs.itemById("pb_pedge").selection(0).entity
        pt   = inputs.itemById("pb_ppt").selection(0).entity
        cp.setByDistanceOnPath(edge,
            adsk.core.ValueInput.createByReal(0.0))
    return comp.constructionPlanes.add(cp)

# ---- find component that owns a sketch ----
def find_sketch_owner(design, sketch):
    try:
        comp = sketch.parentComponent
        if comp is not None:
            return comp
    except:
        pass
    return design.rootComponent

# ---- CommandCreated: build full dialog in correct order ----
class CmdCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = adsk.core.Command.cast(args.command)
            cmd.isRepeatable = False
            i   = cmd.commandInputs

            # 1. Source sketch
            ss = i.addSelectionInput(
                "selSketch", "1  Source Sketch",
                "Select the sketch to copy geometry from")
            ss.addSelectionFilter("Sketches")
            ss.setSelectionLimits(1, 1)

            # 2. Geometry to copy (hidden until sketch chosen)
            sg = i.addSelectionInput(
                "selGeo", "2  Geometry to Copy",
                "Select curves to copy, or leave empty to copy whole sketch")
            sg.addSelectionFilter("SketchCurves")
            sg.setSelectionLimits(0, 0)
            sg.isVisible = False

            # 3. Plane type (hidden until sketch chosen)
            dd = i.addDropDownCommandInput(
                "planeType", "3  Plane Type",
                adsk.core.DropDownStyles.TextListDropDownStyle)
            for pt in PLANE_TYPES:
                dd.listItems.add(pt, False)
            dd.listItems.item(0).isSelected = True
            dd.isVisible = False

            # 4. Plane basis inputs (all hidden; shown dynamically by type)
            # -- Offset Plane --
            s = i.addSelectionInput("pb_face",
                "4  Face or Plane",
                "Select a planar face or construction plane")
            s.addSelectionFilter("PlanarFaces")
            s.addSelectionFilter("ConstructionPlanes")
            s.setSelectionLimits(0,1); s.isVisible = False
            v = i.addValueInput("pb_offset", "    Offset Distance", "mm",
                adsk.core.ValueInput.createByReal(0))
            v.isVisible = False

            # -- Plane at Angle --
            s = i.addSelectionInput("pb_edge",
                "4  Edge or Axis",
                "Select a linear edge or construction axis")
            s.addSelectionFilter("LinearEdges")
            s.addSelectionFilter("ConstructionLines")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_plane",
                "    Reference Plane",
                "Select a planar face or construction plane")
            s.addSelectionFilter("PlanarFaces")
            s.addSelectionFilter("ConstructionPlanes")
            s.setSelectionLimits(0,1); s.isVisible = False
            v = i.addValueInput("pb_angle", "    Angle", "deg",
                adsk.core.ValueInput.createByReal(0))
            v.isVisible = False

            # -- Plane Along Path --
            s = i.addSelectionInput("pb_path",
                "4  Path Edge or Curve",
                "Select an edge or sketch curve")
            s.addSelectionFilter("Edges")
            s.addSelectionFilter("SketchCurves")
            s.setSelectionLimits(0,1); s.isVisible = False
            v = i.addValueInput("pb_pdist", "    Position (0 to 1)", "",
                adsk.core.ValueInput.createByReal(0))
            v.isVisible = False

            # -- Midplane --
            s = i.addSelectionInput("pb_mid1",
                "4  First Plane",
                "Select first planar face or construction plane")
            s.addSelectionFilter("PlanarFaces")
            s.addSelectionFilter("ConstructionPlanes")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_mid2",
                "    Second Plane",
                "Select second planar face or construction plane")
            s.addSelectionFilter("PlanarFaces")
            s.addSelectionFilter("ConstructionPlanes")
            s.setSelectionLimits(0,1); s.isVisible = False

            # -- Tangent Plane --
            s = i.addSelectionInput("pb_cyl",
                "4  Cylindrical Face",
                "Select a cylindrical or conical face")
            s.addSelectionFilter("CylindricalFaces")
            s.addSelectionFilter("ConicalFaces")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_tref",
                "    Reference Plane",
                "Select a planar face or construction plane")
            s.addSelectionFilter("PlanarFaces")
            s.addSelectionFilter("ConstructionPlanes")
            s.setSelectionLimits(0,1); s.isVisible = False

            # -- Through Two Edges --
            s = i.addSelectionInput("pb_edg1",
                "4  First Edge",
                "Select first edge")
            s.addSelectionFilter("Edges")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_edg2",
                "    Second Edge",
                "Select second edge")
            s.addSelectionFilter("Edges")
            s.setSelectionLimits(0,1); s.isVisible = False

            # -- Through Three Points --
            s = i.addSelectionInput("pb_pt1",
                "4  Point 1", "Select first point")
            s.addSelectionFilter("Vertices")
            s.addSelectionFilter("SketchPoints")
            s.addSelectionFilter("ConstructionPoints")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_pt2",
                "    Point 2", "Select second point")
            s.addSelectionFilter("Vertices")
            s.addSelectionFilter("SketchPoints")
            s.addSelectionFilter("ConstructionPoints")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_pt3",
                "    Point 3", "Select third point")
            s.addSelectionFilter("Vertices")
            s.addSelectionFilter("SketchPoints")
            s.addSelectionFilter("ConstructionPoints")
            s.setSelectionLimits(0,1); s.isVisible = False

            # -- Perpendicular Plane --
            s = i.addSelectionInput("pb_pedge",
                "4  Edge", "Select an edge")
            s.addSelectionFilter("Edges")
            s.setSelectionLimits(0,1); s.isVisible = False
            s = i.addSelectionInput("pb_ppt",
                "    Point on Edge", "Select a point")
            s.addSelectionFilter("Vertices")
            s.addSelectionFilter("SketchPoints")
            s.addSelectionFilter("ConstructionPoints")
            s.setSelectionLimits(0,1); s.isVisible = False

            # 5. Base name (hidden until sketch chosen)
            bn = i.addStringValueInput("baseName", "5  Base Name", "Profile Copy")
            bn.isVisible = False

            h_ic = InputChangedHandler()
            h_ex = ExecuteHandler()
            h_va = ValidateHandler()
            cmd.inputChanged.add(h_ic)
            cmd.execute.add(h_ex)
            cmd.validateInputs.add(h_va)
            _handlers.extend([h_ic, h_ex, h_va])

        except:
            adsk.core.Application.get().userInterface.messageBox(
                traceback.format_exc(), ADDIN_NAME)

# ---- InputChanged: drive visibility ----
class InputChangedHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            inputs  = args.inputs
            changed = args.input
            ss = inputs.itemById("selSketch")
            sg = inputs.itemById("selGeo")
            dd = inputs.itemById("planeType")
            bn = inputs.itemById("baseName")

            # Once sketch is selected, reveal everything else
            if changed.id == "selSketch" and ss.selectionCount == 1:
                sg.isVisible = True
                sg.hasFocus  = True
                dd.isVisible = True
                bn.isVisible = True
                refresh_plane_basis(inputs, dd.selectedItem.name)

            # When plane type changes, swap the plane-basis inputs
            if changed.id == "planeType":
                refresh_plane_basis(inputs, dd.selectedItem.name)

        except:
            adsk.core.Application.get().userInterface.messageBox(
                traceback.format_exc(), ADDIN_NAME)

# ---- Validate ----
class ValidateHandler(adsk.core.ValidateInputsEventHandler):
    def notify(self, args):
        try:
            inputs = args.inputs
            # Must have a sketch
            ss = inputs.itemById("selSketch")
            if ss is None or ss.selectionCount != 1:
                args.areInputsValid = False
                return
            # Must have plane type visible (sketch was selected)
            dd = inputs.itemById("planeType")
            if dd is None or not dd.isVisible:
                args.areInputsValid = False
                return
            # All required SELECTION inputs for the chosen plane type must have a selection
            plane_type = dd.selectedItem.name
            required   = PLANE_BASIS_IDS.get(plane_type, [])
            for iid in required:
                item = inputs.itemById(iid)
                if item is None:
                    args.areInputsValid = False
                    return
                sel = adsk.core.SelectionCommandInput.cast(item)
                if sel is not None and sel.selectionCount < 1:
                    args.areInputsValid = False
                    return
            args.areInputsValid = True
        except:
            args.areInputsValid = False

# ---- Execute ----
class ExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            app    = adsk.core.Application.get()
            ui     = app.userInterface
            design = adsk.fusion.Design.cast(app.activeProduct)
            root   = design.rootComponent
            inputs = args.command.commandInputs

            ss         = inputs.itemById("selSketch")
            sg         = inputs.itemById("selGeo")
            plane_type = inputs.itemById("planeType").selectedItem.name
            base_name  = inputs.itemById("baseName").value.strip() or "Profile Copy"

            sketch = adsk.fusion.Sketch.cast(ss.selection(0).entity)
            if sg.isVisible and sg.selectionCount > 0:
                copied_lines, copied_arcs = read_selected_curves(sg)
            else:
                copied_lines, copied_arcs = read_whole_sketch(sketch)

            if not copied_lines and not copied_arcs:
                ui.messageBox("No geometry found to copy.", ADDIN_NAME)
                return

            full_name      = base_name + " 1"
            owner_comp     = find_sketch_owner(design, sketch)
            new_plane      = build_plane(owner_comp, plane_type, inputs)
            new_plane.name = full_name
            new_sk         = owner_comp.sketches.add(new_plane)
            new_sk.name    = full_name
            paste_geometry(new_sk, copied_lines, copied_arcs)

            state = {
                "lines"        : copied_lines,
                "arcs"         : copied_arcs,
                "base_name"    : base_name,
                "plane_type"   : plane_type,
                "iteration"    : 1,
                "sketch_token" : sketch.entityToken,
            }
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f)

            msg = ("Created: " + full_name
                   + chr(10) + str(len(copied_lines)) + " lines  +  "
                   + str(len(copied_arcs)) + " arcs pasted."
                   + chr(10) + chr(10)
                   + "Create another with base name: " + base_name + "?")
            res = ui.messageBox(msg, ADDIN_NAME,
                adsk.core.MessageBoxButtonTypes.YesNoButtonType,
                adsk.core.MessageBoxIconTypes.QuestionIconType)
            if res == adsk.core.DialogResults.DialogYes:
                _launch_repeat(ui, state)

        except:
            adsk.core.Application.get().userInterface.messageBox(
                traceback.format_exc(), ADDIN_NAME)

# ---- repeat: re-open dialog showing only plane-basis inputs ----
def _launch_repeat(ui, state):
    state["iteration"] += 1
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)
    cid = CMD_ID + "_repeat"
    cd  = ui.commandDefinitions.itemById(cid)
    if not cd:
        cd = ui.commandDefinitions.addButtonDefinition(cid, "Profile Duplicator Repeat", "")
    h = RepeatCreatedHandler()
    cd.commandCreated.add(h)
    _handlers.append(h)
    cd.execute()


class RepeatCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = adsk.core.Command.cast(args.command)
            cmd.isRepeatable = False
            i   = cmd.commandInputs

            with open(STATE_FILE, encoding="utf-8") as f:
                state = json.load(f)
            plane_type = state["plane_type"]
            base_name  = state["base_name"]
            iteration  = state["iteration"]
            full_name  = base_name + " " + str(iteration)

            i.addTextBoxCommandInput("rpt_info", "",
                "<b>Creating: " + full_name + "</b><br>Plane type: " + plane_type,
                2, True)

            # Add only the plane-basis inputs for this type
            wanted = PLANE_BASIS_IDS.get(plane_type, [])
            _add_pb_inputs(i, plane_type)

            h_ex = RepeatExecHandler()
            h_va = RepeatValidateHandler()
            cmd.execute.add(h_ex)
            cmd.validateInputs.add(h_va)
            _handlers.extend([h_ex, h_va])
        except:
            adsk.core.Application.get().userInterface.messageBox(
                traceback.format_exc(), ADDIN_NAME)


def _add_pb_inputs(i, plane_type):
    if plane_type == "Offset Plane":
        s=i.addSelectionInput("pb_face","Face or Plane","Select face or construction plane")
        s.addSelectionFilter("PlanarFaces"); s.addSelectionFilter("ConstructionPlanes")
        s.setSelectionLimits(1,1)
        i.addValueInput("pb_offset","Offset Distance","mm",adsk.core.ValueInput.createByReal(0))
    elif plane_type == "Plane at Angle":
        s=i.addSelectionInput("pb_edge","Edge or Axis","Select linear edge or axis")
        s.addSelectionFilter("LinearEdges"); s.addSelectionFilter("ConstructionLines")
        s.setSelectionLimits(1,1)
        s=i.addSelectionInput("pb_plane","Reference Plane","Select reference plane")
        s.addSelectionFilter("PlanarFaces"); s.addSelectionFilter("ConstructionPlanes")
        s.setSelectionLimits(1,1)
        i.addValueInput("pb_angle","Angle","deg",adsk.core.ValueInput.createByReal(0))
    elif plane_type == "Plane Along Path":
        s=i.addSelectionInput("pb_path","Path Edge or Curve","Select edge or curve")
        s.addSelectionFilter("Edges"); s.addSelectionFilter("SketchCurves")
        s.setSelectionLimits(1,1)
        i.addValueInput("pb_pdist","Position (0 to 1)","",adsk.core.ValueInput.createByReal(0))
    elif plane_type == "Midplane":
        s=i.addSelectionInput("pb_mid1","First Plane","Select first plane")
        s.addSelectionFilter("PlanarFaces"); s.addSelectionFilter("ConstructionPlanes")
        s.setSelectionLimits(1,1)
        s=i.addSelectionInput("pb_mid2","Second Plane","Select second plane")
        s.addSelectionFilter("PlanarFaces"); s.addSelectionFilter("ConstructionPlanes")
        s.setSelectionLimits(1,1)
    elif plane_type == "Tangent Plane":
        s=i.addSelectionInput("pb_cyl","Cylindrical Face","Select cylindrical or conical face")
        s.addSelectionFilter("CylindricalFaces"); s.addSelectionFilter("ConicalFaces")
        s.setSelectionLimits(1,1)
        s=i.addSelectionInput("pb_tref","Reference Plane","Select reference plane")
        s.addSelectionFilter("PlanarFaces"); s.addSelectionFilter("ConstructionPlanes")
        s.setSelectionLimits(1,1)
    elif plane_type == "Through Two Edges":
        s=i.addSelectionInput("pb_edg1","First Edge","Select first edge")
        s.addSelectionFilter("Edges"); s.setSelectionLimits(1,1)
        s=i.addSelectionInput("pb_edg2","Second Edge","Select second edge")
        s.addSelectionFilter("Edges"); s.setSelectionLimits(1,1)
    elif plane_type == "Through Three Points":
        for pid,lbl in [("pb_pt1","Point 1"),("pb_pt2","Point 2"),("pb_pt3","Point 3")]:
            s=i.addSelectionInput(pid,lbl,"Select point")
            s.addSelectionFilter("Vertices")
            s.addSelectionFilter("SketchPoints")
            s.addSelectionFilter("ConstructionPoints")
            s.setSelectionLimits(1,1)
    elif plane_type == "Perpendicular Plane":
        s=i.addSelectionInput("pb_pedge","Edge","Select edge")
        s.addSelectionFilter("Edges"); s.setSelectionLimits(1,1)
        s=i.addSelectionInput("pb_ppt","Point on Edge","Select point")
        s.addSelectionFilter("Vertices")
        s.addSelectionFilter("SketchPoints")
        s.addSelectionFilter("ConstructionPoints")
        s.setSelectionLimits(1,1)


class RepeatValidateHandler(adsk.core.ValidateInputsEventHandler):
    def notify(self, args):
        args.areInputsValid = True


class RepeatExecHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            app    = adsk.core.Application.get()
            ui     = app.userInterface
            design = adsk.fusion.Design.cast(app.activeProduct)
            root   = design.rootComponent
            inputs = args.command.commandInputs
            with open(STATE_FILE, encoding="utf-8") as f:
                state = json.load(f)
            plane_type   = state["plane_type"]
            base_name    = state["base_name"]
            iteration    = state["iteration"]
            copied_lines = [tuple(x) for x in state["lines"]]
            copied_arcs  = [tuple(x) for x in state["arcs"]]
            full_name    = base_name + " " + str(iteration)
            sk_token     = state.get("sketch_token", "")
            owner_comp   = root
            if sk_token:
                sk_ents = design.findEntityByToken(sk_token)
                if sk_ents:
                    owner_comp = find_sketch_owner(
                        design, adsk.fusion.Sketch.cast(sk_ents[0]))
            new_plane      = build_plane(owner_comp, plane_type, inputs)
            new_plane.name = full_name
            new_sk         = owner_comp.sketches.add(new_plane)
            new_sk.name    = full_name
            paste_geometry(new_sk, copied_lines, copied_arcs)
            msg = ("Created: " + full_name
                   + chr(10) + str(len(copied_lines)) + " lines  +  "
                   + str(len(copied_arcs)) + " arcs pasted."
                   + chr(10) + chr(10)
                   + "Create another with base name: " + base_name + "?")
            res = ui.messageBox(msg, ADDIN_NAME,
                adsk.core.MessageBoxButtonTypes.YesNoButtonType,
                adsk.core.MessageBoxIconTypes.QuestionIconType)
            if res == adsk.core.DialogResults.DialogYes:
                _launch_repeat(ui, state)
        except:
            adsk.core.Application.get().userInterface.messageBox(
                traceback.format_exc(), ADDIN_NAME)

# ---- entry points ----
def run(context):
    app = adsk.core.Application.get()
    ui  = app.userInterface
    try:
        stop(context)
        cd = ui.commandDefinitions.itemById(CMD_ID)
        if not cd:
            cd = ui.commandDefinitions.addButtonDefinition(
                CMD_ID, "Profile Duplicator",
                "Copy sketch geometry to new planes and sketches", "")
        h = CmdCreatedHandler()
        cd.commandCreated.add(h)
        _handlers.append(h)
        panel = ui.allToolbarPanels.itemById(PANEL_ID)
        if panel and not panel.controls.itemById(CMD_ID):
            panel.controls.addCommand(cd)
        ui.messageBox("Profile Duplicator loaded.", ADDIN_NAME)
    except:
        ui.messageBox(traceback.format_exc(), ADDIN_NAME)


def stop(context):
    app = adsk.core.Application.get()
    ui  = app.userInterface
    try:
        _handlers.clear()
        panel = ui.allToolbarPanels.itemById(PANEL_ID)
        if panel:
            ctrl = panel.controls.itemById(CMD_ID)
            if ctrl: ctrl.deleteMe()
        for cid in [CMD_ID, CMD_ID + "_repeat"]:
            cd = ui.commandDefinitions.itemById(cid)
            if cd: cd.deleteMe()
    except:
        pass
