import adsk.core, adsk.fusion

def get_parent(entity):
    candidate_attrs = ["parentSketch", "body", "parentComponent", "component", "assemblyContext"]
    for attr in candidate_attrs:
        if hasattr(entity, attr):
            try:
                val = getattr(entity, attr)
            except:
                val = None
            if val is not None:
                return val
    return None

def describe_entity(ent, indent=""):
    lines = []
    obj_type = ent.objectType if hasattr(ent, "objectType") else str(type(ent))
    name = getattr(ent, "name", None)
    token = getattr(ent, "entityToken", None)
    lines.append("%sType: %s" % (indent, obj_type))
    if name:
        lines.append("%sName: %s" % (indent, name))
    if token is not None:
        lines.append("%sentityToken: %s" % (indent, token))
    else:
        lines.append("%sentityToken: (not available for this entity type)" % indent)
    return lines

def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface
    selections = ui.activeSelections

    if selections.count == 0:
        ui.messageBox("No entity is currently selected. Please select an entity and run again.")
        return

    lines = []
    for i in range(selections.count):
        ent = selections.item(i).entity
        lines.append("Selection %d:" % (i + 1))
        lines.extend(describe_entity(ent, indent="  "))

        current = ent
        level = 1
        visited_tokens = set()
        own_token = getattr(ent, "entityToken", None)
        if own_token is not None:
            visited_tokens.add(own_token)

        while True:
            parent = get_parent(current)
            if parent is None:
                break
            p_token = getattr(parent, "entityToken", None)
            if p_token is not None and p_token in visited_tokens:
                lines.append("  (cycle detected, stopping walk)")
                break
            if p_token is not None:
                visited_tokens.add(p_token)
            lines.append("  Parent (level %d):" % level)
            lines.extend(describe_entity(parent, indent="    "))
            current = parent
            level += 1
            if level > 10:
                lines.append("  (reached maximum walk depth of 10, stopping)")
                break
        lines.append("")

    message = chr(10).join(lines)
    ui.messageBox(message)
