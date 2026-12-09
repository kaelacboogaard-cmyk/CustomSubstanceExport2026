#os is python's built in a os module that used to access folders and files.
import os
#re is python's built in module for "regular expressions": patterns used to match text, like file names.
import re

# Substance 3D Painter API modules
import substance_painter.ui #imports Painter's interface.
import substance_painter.export #imports Painter's texture esport.
import substance_painter.project #imports information about the open painter project
import substance_painter.textureset #imports access to Painter's texture set of the open project
import substance_painter.resource #finds shelf assets, such as export presets.

# PySide module to build custom UI
from PySide6 import QtWidgets
from PySide6 import QtGui #QtGui.QImageReader checks if an image has an alpha channel
from PySide6.QtGui import QAction
from PySide6.QtCore import QSettings #saves small values on the computer so they are remembered after Painter closes
from PySide6 import QtCore #QtCore.Qt holds Qt's settings names, e.g. how toolbar buttons show text and pictures

#Where the plugin remembers its choices. On Windows, Qt keeps these in the registry under
#HKEY_CURRENT_USER\Software\CustomTextureExporter\custom_export
settings = QSettings("CustomTextureExporter", "custom_export")

plugin_widgets = []
#stores an empty list of everything the plugin adds to Painter's interface and removes it when the plugin is turned off.

#Maya connection
#socket lets Painter talk to other programs over the network (here: Maya on the same computer).
#base64 turns text into a safe single line of letters and numbers so it can be sent in one message.
import socket
import base64

#The port Maya listens on. In Maya, open it with:  cmds.commandPort(name=":7001", sourceType="python")
MAYA_PORT = 7001

#This code is sent to Maya and runs INSIDE Maya (where maya.cmds works). It defines functions that
#find the material and connect the base color and normal textures to it. It is plain text here in Painter.
MAYA_CODE = '''
import maya.cmds as cmds
import re

def cte_connect(source, destination, force=True):
    # Connects two attributes, but skips it if they are already connected (avoids warnings when re-exporting)
    if not cmds.isConnected(source, destination):
        cmds.connectAttr(source, destination, force=force)

def cte_find_material(material_names):
    # Finds a material in the Maya scene whose name matches one of the names from Painter
    # (split(":")[-1] ignores namespaces, e.g. "frog:Bronze_Mat" matches "Bronze_Mat")
    for name in material_names:
        for node in cmds.ls(materials=True):
            if node.split(":")[-1] == name:
                return node
    return None

def cte_make_file_node(name):
    # Makes a file texture node plus a place2dTexture node, wired together the way the Hypershade does it
    file_node = cmds.shadingNode("file", asTexture=True, isColorManaged=True, name=name)
    place = cmds.shadingNode("place2dTexture", asUtility=True, name=name + "_place2d")
    for attr in ("coverage", "translateFrame", "rotateFrame", "mirrorU", "mirrorV", "stagger", "wrapU", "wrapV",
                 "repeatUV", "offset", "rotateUV", "noiseUV", "vertexUvOne", "vertexUvTwo", "vertexUvThree",
                 "vertexCameraOne"):
        cte_connect(place + "." + attr, file_node + "." + attr, force=True)
    cte_connect(place + ".outUV", file_node + ".uvCoord", force=True)
    cte_connect(place + ".outUvFilterSize", file_node + ".uvFilterSize", force=True)
    return file_node

def cte_raw_space():
    # The name of the "raw" (no color conversion) color space. ACES configs call it "Utility - Raw",
    # Maya's default config calls it "Raw". This picks whichever one the open scene has.
    available = cmds.colorManagementPrefs(query=True, inputSpaceNames=True) or []
    for name in ("Utility - Raw", "Raw"):
        if name in available:
            return name
    return "Raw"

def cte_set_file(file_node, texture_path, color_space):
    # Points the file node at the exported texture and sets its color space.
    # A path with the <UDIM> tag (e.g. Bronze_Mat_BaseColor.<UDIM>.png) means one image per UV tile, so the
    # node's UV Tiling Mode is set to "UDIM (Mari)" (3) and Maya loads every tile. Otherwise it is set back
    # to "Off" (0), so the same node works when switching between UDIM and normal exports.
    cmds.setAttr(file_node + ".uvTilingMode", 3 if "<UDIM>" in texture_path else 0)
    cmds.setAttr(file_node + ".fileTextureName", texture_path, type="string")
    try:
        cmds.setAttr(file_node + ".ignoreColorSpaceFileRules", True) # stops Maya's rules from changing it back
        cmds.setAttr(file_node + ".colorSpace", color_space, type="string")
    except Exception:
        pass  # some color management setups name this differently; Maya then picks one itself

def cte_find_attribute(node, names):
    # Returns the first attribute in names that the node has, or None
    for name in names:
        if cmds.attributeQuery(name, node=node, exists=True):
            return name
    return None

def cte_color_attribute(material):
    # The material's color attribute: baseColor (Standard Surface / aiStandardSurface / OpenPBR) or color (Lambert, Blinn, Phong)
    return cte_find_attribute(material, ("baseColor", "color"))

def cte_connect_base_color(material_names, texture_path):
    material = cte_find_material(material_names)
    if not material:
        return "ERROR: No material named " + " or ".join(material_names) + " was found in the open Maya scene."

    attribute = cte_color_attribute(material)
    if not attribute:
        return "ERROR: The material " + material + " has no baseColor or color attribute."

    target = material + "." + attribute

    # An older version of this plugin put an AO multiply node between the base color and the material.
    # If it's there, take the base color file out of it and delete the multiply node.
    multiply = material + "_AO_multiply"
    existing = []
    if cmds.objExists(multiply):
        existing = cmds.listConnections(multiply + ".input1", source=True, destination=False, type="file") or []
        cmds.delete(multiply)

    # Reuses a file texture already plugged into the base color, or makes a new one
    existing = existing or cmds.listConnections(target, source=True, destination=False, type="file") or []
    file_node = existing[0] if existing else cte_make_file_node(material + "_BaseColor")
    cte_set_file(file_node, texture_path, "sRGB") # color images are sRGB

    # Connects the texture's RGB (outColor) to the material's RGB color
    cte_connect(file_node + ".outColor", target, force=True)
    return "OK: Connected " + file_node + ".outColor to " + target

# Emission attributes: the color (where the emissive texture goes) and the intensity (a number).
# aiStandardSurface / standardSurface use emissionColor + emission; OpenPBR uses emissionColor + emissionLuminance.
CTE_EMISSION_COLOR = ("emissionColor",)
CTE_EMISSION_INTENSITY = ("emission", "emissionLuminance")

def cte_strength_node(material):
    # Returns the emission strength node feeding this material's emissionColor, or None if there isn't one.
    # It is recognised by its custom "strength" attribute (see cte_connect_emissive).
    if not cmds.attributeQuery("emissionColor", node=material, exists=True):
        return None
    sources = cmds.listConnections(material + ".emissionColor", source=True, destination=False) or []
    if sources and cmds.attributeQuery("strength", node=sources[0], exists=True):
        return sources[0]
    return None

def cte_show_emission_window():
    # Opens a small Maya window with one slider per emission strength node.
    # Each slider is linked to that node's Strength attribute: moving the slider changes the node,
    # and changing the node in the Node Editor / Attribute Editor moves the slider.
    window = "cteEmissionWindow" # a fixed name, so there is only ever one of these windows
    if cmds.window(window, exists=True):
        cmds.deleteUI(window) # closes the old one, so it is rebuilt with the current materials

    # Finds every material that has an emission strength node
    pairs = [] # (material, strength node)
    for material in cmds.ls(materials=True):
        node = cte_strength_node(material)
        if node:
            pairs.append((material, node))
    if not pairs:
        return "OK: No materials with an emissive texture, so the emission window was not opened."

    cmds.window(window, title="Emission Strength", widthHeight=(420, 60 + 30 * len(pairs)))
    cmds.columnLayout(adjustableColumn=True, rowSpacing=6, columnAttach=("both", 8))
    cmds.text(label="Drag a slider to change how strongly each material glows.", align="left")
    cmds.separator(style="in")
    for material, node in pairs:
        # attrFieldSliderGrp is a label, number field and slider that is linked to an attribute
        cmds.attrFieldSliderGrp(attribute=node + ".strength", label=material,
                                min=0.0, max=10.0, fieldMinValue=0.0, fieldMaxValue=1000.0,
                                precision=2, columnWidth3=(140, 70, 190))
    cmds.showWindow(window)
    return "OK: Opened the Emission Strength window in Maya for " + ", ".join(material for material, node in pairs)

def cte_connect_emissive(material_names, texture_path):
    # Builds:  emissive file --outColor--> input1 [<material>_EmissionStrength] output --> material.emissionColor
    #          the node's own Strength attribute --> input2 X, Y and Z
    # so the texture is multiplied by Strength, and Strength can be changed in the Node Editor or the slider window.
    material = cte_find_material(material_names)
    if not material:
        return "ERROR: No material named " + " or ".join(material_names) + " was found in the open Maya scene."
    attribute = cte_find_attribute(material, CTE_EMISSION_COLOR)
    if not attribute:
        return "ERROR: The material " + material + " has no emissionColor attribute."
    target = material + "." + attribute

    # Reuses the strength node if this material already has one, or makes a new one
    node = cte_strength_node(material)
    if not node:
        node = cmds.shadingNode("multiplyDivide", asUtility=True, name=material + "_EmissionStrength")
        cmds.setAttr(node + ".operation", 1) # 1 = multiply
        # A custom attribute that shows up in the Attribute Editor (under Extra Attributes) and the Channel Box
        cmds.addAttr(node, longName="strength", niceName="Strength", attributeType="float",
                     defaultValue=1.0, minValue=0.0, softMaxValue=10.0, keyable=True)
        for axis in ("X", "Y", "Z"):
            cte_connect(node + ".strength", node + ".input2" + axis, force=True)

    # Finds the emissive file texture: already in the strength node, or plugged straight into the material
    # (as an older version of this plugin did). Otherwise makes a new one.
    existing = (cmds.listConnections(node + ".input1", source=True, destination=False, type="file") or
                cmds.listConnections(target, source=True, destination=False, type="file") or [])
    file_node = existing[0] if existing else cte_make_file_node(material + "_Emissive")
    cte_set_file(file_node, texture_path, "sRGB") # emissive maps are colors, so sRGB like the base color

    # file -> strength node -> material
    cte_connect(file_node + ".outColor", node + ".input1", force=True)
    cte_connect(node + ".output", target, force=True)

    # aiStandardSurface starts with its emission weight at 0, which would hide the glow. Set it to 1 so the
    # Strength node is what controls brightness. Only when it is 0, so a weight you set yourself is kept.
    weight = cte_find_attribute(material, CTE_EMISSION_INTENSITY)
    if weight and cmds.getAttr(material + "." + weight) == 0:
        cmds.setAttr(material + "." + weight, 1.0)
    return "OK: Connected " + file_node + ".outColor to " + node + ".input1 and " + node + ".output to " + target

def cte_without_tile(path):
    # The path without its UDIM tile part, so "X_ORM.<UDIM>.png", "X_ORM.1001.png" and "X_ORM.png" all count as
    # the same image. Switching between UDIM and normal exports then reuses the same file node.
    path = path.replace("\\\\", "/").lower()
    return re.sub(r"[._](<udim>|1\\d{3})(?=\\.[^./]+$)", "", path)

def cte_data_file_node(material, texture_path, channel="L"):
    # Finds a file node that already loads this image (so a packed ORM image is loaded only once
    # and reused for AO, roughness and metallic), or makes a new one. Data maps are Raw.
    wanted = cte_without_tile(texture_path)
    for node in cmds.ls(type="file"):
        if cte_without_tile(cmds.getAttr(node + ".fileTextureName") or "") == wanted:
            # Only the alpha channel is used from an image that is already loaded, e.g. opacity stored in the
            # base color's alpha. Alpha is never color converted, so keep that image's color space (sRGB for a
            # base color); switching it to Raw would wash out the base color.
            if channel == "A":
                return node
            file_node = node
            break
    else: # the for loop finished without break: no file node has this image yet
        stem = texture_path.replace("\\\\", "/").split("/")[-1].rsplit(".", 1)[0] # file name without folder or extension
        stem = re.sub(r"[._](<UDIM>|1\\d{3})$", "", stem) # and without the tile part ("<" isn't allowed in node names)
        file_node = cte_make_file_node(stem)
    cte_set_file(file_node, texture_path, cte_raw_space())
    return file_node

# Which file output attribute holds each channel. "L" is a grayscale image, where red = green = blue.
CTE_CHANNEL_OUTPUT = {"R": "outColorR", "G": "outColorG", "B": "outColorB", "A": "outAlpha", "L": "outColorR"}

def cte_connect_value(material, attribute_names, texture_path, channel, label):
    # Connects one channel of a data map (metallic or roughness) to a single-value material attribute
    attribute = cte_find_attribute(material, attribute_names)
    if not attribute:
        return "ERROR: The material " + material + " has no " + label + " attribute (" + " or ".join(attribute_names) + ")."
    file_node = cte_data_file_node(material, texture_path)
    output = file_node + "." + CTE_CHANNEL_OUTPUT.get(channel, "outColorR")
    cte_connect(output, material + "." + attribute, force=True)
    return "OK: Connected " + output + " to " + material + "." + attribute

def cte_connect_ao(material, texture_path, channel):
    # Connects the AO channel straight to the material's ambient occlusion attribute, if it has one
    # (any attribute with "occlusion" in its name, e.g. on game-engine shaders).
    attribute = None
    for attr in cmds.listAttr(material, connectable=True, scalar=True) or []:
        if "occlusion" in attr.lower():
            attribute = attr
            break
    file_node = cte_data_file_node(material, texture_path) # loads the packed image either way, as Raw
    output = file_node + "." + CTE_CHANNEL_OUTPUT.get(channel, "outColorR")
    if not attribute:
        # aiStandardSurface / standardSurface have no AO input: Arnold works out occlusion itself when rendering.
        # The channel is left unconnected instead of being multiplied into the base color.
        return "OK: " + material + " (" + cmds.nodeType(material) + ") has no ambient occlusion input, so " + output + " was left unconnected."
    cte_connect(output, material + "." + attribute, force=True)
    return "OK: Connected " + output + " to " + material + "." + attribute

def cte_shading_groups(material):
    # The shading groups (shadingEngine nodes) this material is plugged into. A shading group is what
    # links a material to meshes.
    return cmds.listConnections(material + ".outColor", type="shadingEngine") or []

def cte_material_shapes(material):
    # Every mesh shape that uses this material, found through its shading groups
    shapes = []
    for shading_group in cte_shading_groups(material):
        for member in cmds.ls(cmds.sets(shading_group, query=True) or [], objectsOnly=True):
            # a member can be a shape, or a transform whose shapes we need
            shapes += [member] if cmds.objectType(member, isAType="shape") else (cmds.listRelatives(member, shapes=True, fullPath=True) or [])
    return sorted(set(shapes))

def cte_connect_opacity(material, texture_path, channel):
    # Connects the opacity map to the material's opacity.
    # aiStandardSurface / standardSurface: "opacity" is a color (R, G, B), so the one grayscale channel goes to all three.
    # OpenPBR: "geometryOpacity" is a single number, so the channel goes straight in.
    attribute = cte_find_attribute(material, ("opacity", "geometryOpacity"))
    if not attribute:
        return "ERROR: The material " + material + " has no opacity attribute."
    file_node = cte_data_file_node(material, texture_path, channel) # opacity is data (how see-through), so Raw
    output = file_node + "." + CTE_CHANNEL_OUTPUT.get(channel, "outColorR")

    children = cmds.attributeQuery(attribute, node=material, listChildren=True) or [] # e.g. opacityR, opacityG, opacityB
    for target in (children or [attribute]):
        cte_connect(output, material + "." + target, force=True)

    # Arnold renders every mesh as fully solid unless its "Opaque" setting (aiOpaque) is turned off,
    # so the opacity map would do nothing. This turns it off on every mesh that uses this material.
    changed = []
    for shape in cte_material_shapes(material):
        if cmds.attributeQuery("aiOpaque", node=shape, exists=True) and cmds.getAttr(shape + ".aiOpaque"):
            cmds.setAttr(shape + ".aiOpaque", False)
            changed.append(shape.split("|")[-1])
    note = (" (turned off Arnold Opaque on " + ", ".join(changed) + ")") if changed else ""
    return "OK: Connected " + output + " to " + material + "." + attribute + note

def cte_connect_masks(material_names, items):
    # items is a list of dictionaries from Painter, one per map: {"role": "metallic", "path": "...", "channel": "B"}
    material = cte_find_material(material_names)
    if not material:
        return "ERROR: No material named " + " or ".join(material_names) + " was found in the open Maya scene."
    results = []
    for item in items:
        if item["role"] == "metallic":
            results.append(cte_connect_value(material, ("metalness", "baseMetalness"), item["path"], item["channel"], "metalness"))
        elif item["role"] == "roughness":
            results.append(cte_connect_value(material, ("specularRoughness",), item["path"], item["channel"], "roughness"))
        elif item["role"] == "ao":
            results.append(cte_connect_ao(material, item["path"], item["channel"]))
        elif item["role"] == "opacity":
            results.append(cte_connect_opacity(material, item["path"], item["channel"]))
    # One reply for all of them: "OK" only if every connection worked
    status = "OK" if all(r.startswith("OK") for r in results) else "ERROR"
    return status + ": " + "\\n".join(r.split(": ", 1)[-1] for r in results)

def cte_connect_normal(material_names, texture_path, invert_y):
    material = cte_find_material(material_names)
    if not material:
        return "ERROR: No material named " + " or ".join(material_names) + " was found in the open Maya scene."
    if not cmds.attributeQuery("normalCamera", node=material, exists=True):
        return "ERROR: The material " + material + " has no normalCamera attribute."

    # aiNormalMap is an Arnold node, so the Arnold plug-in (mtoa) must be loaded
    if not cmds.pluginInfo("mtoa", query=True, loaded=True):
        try:
            cmds.loadPlugin("mtoa")
        except Exception:
            return "ERROR: The Arnold plug-in (mtoa) could not be loaded, so aiNormalMap is not available."

    # Reuses an aiNormalMap already plugged into the material, or makes a new one
    normal_nodes = cmds.listConnections(material + ".normalCamera", source=True, destination=False, type="aiNormalMap") or []
    normal_node = normal_nodes[0] if normal_nodes else cmds.shadingNode("aiNormalMap", asUtility=True, name=material + "_aiNormalMap")

    # Reuses a file texture already plugged into the aiNormalMap, or makes a new one
    existing = cmds.listConnections(normal_node + ".input", source=True, destination=False, type="file") or []
    file_node = existing[0] if existing else cte_make_file_node(material + "_Normal")
    cte_set_file(file_node, texture_path, cte_raw_space()) # normal maps store directions, not colors, so they must be Raw

    # DirectX normal maps have their green (Y) channel flipped compared with what Arnold expects
    cmds.setAttr(normal_node + ".invertY", invert_y)

    # file RGB -> aiNormalMap input, then aiNormalMap -> material's normal
    cte_connect(file_node + ".outColor", normal_node + ".input", force=True)
    cte_connect(normal_node + ".outValue", material + ".normalCamera", force=True)
    return ("OK: Connected " + file_node + ".outColor to " + normal_node + ".input and " + normal_node +
            ".outValue to " + material + ".normalCamera" + (" (Invert Y on, for DirectX)" if invert_y else ""))

# The material inputs this plugin connects textures to. Used by Refresh to find the old texture nodes.
CTE_MANAGED_INPUTS = ("baseColor", "color", "normalCamera", "metalness", "baseMetalness", "specularRoughness",
                      "opacity", "geometryOpacity", "emissionColor")
# Nodes the plugin puts between a texture and the material (normal map, emission strength, the old AO multiply,
# a bump node). Refresh looks through these to find the file textures behind them, and keeps the nodes themselves.
CTE_IN_BETWEEN_TYPES = ("aiNormalMap", "bump2d", "multiplyDivide")

def cte_clear_material(material_names):
    # Refresh, step 1: deletes the file texture nodes (and their place2dTexture nodes) plugged into this
    # material's base color, normal, metalness, roughness, opacity, emission and AO inputs, so the connect
    # functions build brand new ones. New file nodes always load the image fresh from disk.
    # aiNormalMap and the Emission Strength node are kept, so Invert Y and your Strength value stay as they are.
    material = cte_find_material(material_names)
    if not material:
        return "ERROR: No material named " + " or ".join(material_names) + " was found in the open Maya scene."

    # connections=True, plugs=True gives pairs: [material input, what feeds it, material input, what feeds it, ...]
    pairs = cmds.listConnections(material, source=True, destination=False, connections=True, plugs=True) or []
    sources = []
    for destination, source in zip(pairs[0::2], pairs[1::2]):
        attribute = destination.split(".", 1)[1]
        # startswith also catches the child inputs, e.g. opacityR or emissionColorG
        if attribute.startswith(CTE_MANAGED_INPUTS) or "occlusion" in attribute.lower():
            node = source.split(".")[0]
            if node not in sources:
                sources.append(node)

    files = []
    for node in sources:
        if cmds.nodeType(node) == "file":
            files.append(node)
        elif cmds.nodeType(node) in CTE_IN_BETWEEN_TYPES: # look one step further back, through the in-between node
            files += cmds.listConnections(node, source=True, destination=False, type="file") or []
    files = sorted(set(files))

    deleted = []
    for file_node in files:
        place_nodes = cmds.listConnections(file_node, source=True, destination=False, type="place2dTexture") or []
        cmds.delete(file_node)
        deleted.append(file_node)
        for place in set(place_nodes):
            # only delete the place2dTexture if no other file texture still uses it
            if cmds.objExists(place) and not cmds.listConnections(place, destination=True, source=False, type="file"):
                cmds.delete(place)
    if not deleted:
        return "OK: " + material + " had no texture nodes to remove."
    return "OK: Removed the old texture nodes from " + material + ": " + ", ".join(deleted)

def cte_run(function_name, *args):
    # Runs one of the functions above. If anything goes wrong inside Maya, it returns the error as text
    # (starting with "ERROR:") so Painter can show it, instead of the error only appearing in Maya.
    try:
        return globals()[function_name](*args)
    except Exception as error:
        return "ERROR: " + function_name + " failed in Maya: " + type(error).__name__ + ": " + str(error)
'''

def send_to_maya(command):
    #Opens a connection to Maya's command port, sends one line of Python, and returns Maya's reply as text.
    #timeout=5 means it gives up after 5 seconds instead of freezing Painter.
    with socket.create_connection(("localhost", MAYA_PORT), timeout=5) as connection:
        connection.sendall(command.encode("utf-8"))
        reply = connection.recv(4096)
    return reply.decode("utf-8", "replace").strip("\x00\n\r ") #removes the invisible characters Maya adds at the end

def send_maya_code():
    #Sends MAYA_CODE to Maya, which defines the cte_ functions there.
    #The code is base64-encoded so it travels as one line, then Maya decodes and runs it with exec().
    #exec(..., __main__.__dict__) runs it in Maya's main namespace. Without that, Maya runs it in a temporary
    #namespace and the functions can't find each other (cte_connect_normal couldn't see cte_find_material).
    encoded = base64.b64encode(MAYA_CODE.encode("utf-8")).decode("ascii")
    send_to_maya("import base64; exec(base64.b64decode('" + encoded + "').decode('utf-8'), __import__('__main__').__dict__)")

def connect_textures_in_maya(material_names, base_color_path, normal_path, invert_y, mask_items, emissive_path, refresh=False):
    #Step 1: makes sure Maya has the cte_ functions
    send_maya_code()

    #Step 2: calls the functions in Maya for each texture that was found. repr() adds quotes and escapes,
    #so names and paths are sent safely. Each reply is collected in a list.
    replies = []
    if refresh: #Refresh: delete the material's old texture nodes first, so everything below is rebuilt from scratch
        replies.append(send_to_maya("__import__('__main__').cte_run('cte_clear_material', " + repr(material_names) + ")"))
    if base_color_path:
        replies.append(send_to_maya("__import__('__main__').cte_run('cte_connect_base_color', " +
                                    repr(material_names) + ", " + repr(base_color_path) + ")"))
    if normal_path:
        replies.append(send_to_maya("__import__('__main__').cte_run('cte_connect_normal', " +
                                    repr(material_names) + ", " + repr(normal_path) + ", " + repr(invert_y) + ")"))
    if mask_items: #metallic, roughness and AO, all sent in one go
        replies.append(send_to_maya("__import__('__main__').cte_run('cte_connect_masks', " +
                                    repr(material_names) + ", " + repr(mask_items) + ")"))
    if emissive_path:
        replies.append(send_to_maya("__import__('__main__').cte_run('cte_connect_emissive', " +
                                    repr(material_names) + ", " + repr(emissive_path) + ")"))
    return replies

def maya_material_names(texture_set_name):
    #The Maya material's name for a texture set: its name when the mesh was imported (that comes from the
    #Maya material), plus its current name in case it was renamed in Painter. Either one can match.
    texture_set = substance_painter.textureset.TextureSet.from_name(texture_set_name)
    names = [str(texture_set.original_name)]
    if str(texture_set.name) not in names:
        names.append(str(texture_set.name))
    return names

def show_emission_window_in_maya():
    #Asks Maya to open its Emission Strength window (one slider per material with an emissive texture).
    #Returns Maya's reply as text.
    return send_to_maya("__import__('__main__').cte_run('cte_show_emission_window')")

def open_emission_window():
    #Runs when the "Emission Strength Window" button in the panel is clicked. Opens (or brings back) the
    #window in Maya, without exporting anything. Shows a message box in Painter if something goes wrong.
    try:
        send_maya_code() #Maya may have been restarted since the last export, so send the cte_ functions again
        reply = show_emission_window_in_maya()
    except OSError: #Maya isn't open, or its command port isn't open
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "Can't Reach Maya",
            "Painter couldn't connect to Maya.\n\n"
            "Make sure Maya is open, then run this in Maya's Script Editor (Python tab):\n\n"
            "import maya.cmds as cmds\n"
            "cmds.commandPort(name=\":" + str(MAYA_PORT) + "\", sourceType=\"python\")")
        return
    print("Maya: " + reply)
    if not reply.startswith("OK"):
        QtWidgets.QMessageBox.warning(substance_painter.ui.get_main_window(), "Emission Strength Window",
                                      reply.split(": ", 1)[-1])
    elif "not opened" in reply: #Maya answered, but no material has an emission strength node yet
        QtWidgets.QMessageBox.information(substance_painter.ui.get_main_window(), "Emission Strength Window",
                                          reply.split(": ", 1)[-1] + "\n\nExport with \"Connect Textures to Material in Maya\" "
                                          "ticked and an emissive map in your template first.")
    #when it worked, the window simply appears in Maya, so no message box is needed
#Map matching.
def read_template_maps(preset_url):
    #Gets the output template's list of maps. Each map has a "fileName" pattern (e.g. "$textureSet_ORM") and
    #"channels", each saying which image channel ("R", "G", "B", "A" or "L" for grayscale) holds which
    #Painter map ("srcMapName", e.g. "roughness"). Returns [] if the template can't be read (e.g. predefined ones).
    try:
        preset = substance_painter.export.ResourceExportPreset(substance_painter.resource.ResourceID.from_url(preset_url))
        return preset.list_output_maps()
    except Exception:
        return []

def file_matches_pattern(path, pattern):
    #Checks if an exported file came from a template map. The pattern's $words (like $textureSet or $mesh)
    #are replaced with ".*", which in a regular expression means "any text".
    stem = os.path.splitext(os.path.basename(path))[0] #file name without folder or extension
    pattern = os.path.basename(pattern.replace("\\", "/"))
    #\$[A-Za-z]+ means "$ followed by letters": $textureSet in "$textureSet_ORM" stops before the "_"
    regex = ".*".join(re.escape(part) for part in re.split(r"\$[A-Za-z]+", pattern)) #re.escape treats the rest as plain text
    #UDIM files have the tile added to the end (".1001" or "_1001", or "<UDIM>" once tiles are merged), so allow that too.
    #(?: ... )? means "optionally this", and \d{4} means four digits.
    regex += r"(?:[._](?:\d{4}|<UDIM>))?"
    return re.fullmatch(regex, stem, re.IGNORECASE) is not None

#Finds a UDIM tile number at the end of a file name, e.g. the "1001" in "Bronze_Mat_BaseColor.1001.png".
#UDIM tiles are numbered 1001 and up, so it's a "1" followed by three digits, after a "." or "_".
UDIM_TILE = re.compile(r"([._])(1\d{3})(\.[^./\\]+)$")

def merge_udim_tiles(files):
    #Painter writes one file per UV tile. Maya only needs one path per map, with the tile number replaced by
    #the <UDIM> tag (e.g. ".../Bronze_Mat_BaseColor.<UDIM>.png"); Maya then loads every tile itself.
    #Turns the list of tile files into that shorter list, keeping the original order.
    merged = []
    for path in files:
        path = UDIM_TILE.sub(r"\1<UDIM>\3", path.replace("\\", "/")) #\1 and \3 put back the "." and the extension
        if path not in merged:
            merged.append(path)
    return merged

#Which Painter source maps count as metallic, roughness or AO (lowercase)
MASK_ROLES = {
    "metallic": ("metallic",),
    "roughness": ("roughness",),
    "ao": ("ambient_occlusion", "ao_mixed"),
    "opacity": ("opacity",),
}

def find_mask_items(files, preset_url):
    #Works out which exported file and channel holds metallic, roughness and AO, using the output template.
    #Returns a list like [{"role": "ao", "path": "D:/.../Bronze_Mat_ORM.png", "channel": "R"}, ...]
    items = []
    for output_map in read_template_maps(preset_url):
        path = next((f for f in files if file_matches_pattern(f, output_map.get("fileName", ""))), None)
        if path is None: #this map wasn't exported (e.g. the texture set doesn't use that channel)
            continue
        for channel in output_map.get("channels", []):
            source = str(channel.get("srcMapName", "")).lower()
            for role, names in MASK_ROLES.items():
                if source in names and not any(item["role"] == role for item in items): #first match per role only
                    items.append({"role": role, "path": path.replace("\\", "/"), "channel": channel.get("destChannel", "L")})

    #Fallback if the template couldn't be read: look for separate grayscale files by name
    if not items:
        for role, words in (("metallic", ("metallic", "metalness")), ("roughness", ("roughness",)),
                            ("ao", ("ambientocclusion", "ambient_occlusion", "_ao", "occlusion")),
                            ("opacity", ("opacity",))):
            path = find_texture_file(files, words)
            if path:
                items.append({"role": role, "path": path, "channel": "L"})
    return items

def find_texture_file(files, words):
    #Looks through the exported file paths for the first one whose name contains any of the given words.
    for path in files:
        filename = os.path.basename(path).lower() #just the file's name, in lowercase
        for word in words:
            if word in filename:
                return path.replace("\\", "/") #Maya prefers forward slashes
    return None #None means "nothing found"

def normal_is_directx(preset_url):
    #Checks the output template to see if its normal map is DirectX style (green channel flipped).
    #Painter's templates name the source map "Normal_DirectX" or "Normal_OpenGL".
    try:
        preset = substance_painter.export.ResourceExportPreset(substance_painter.resource.ResourceID.from_url(preset_url))
        maps = preset.list_output_maps()
    except Exception: #e.g. a predefined template, which can't be read this way
        return False
    for output_map in maps:
        if "normal" in output_map.get("fileName", "").lower():
            for channel in output_map.get("channels", []):
                if "directx" in str(channel.get("srcMapName", "")).lower():
                    return True
    return False

#Export
def export_textures(export_folder="", export_preset_url="", connect_maya=False, export_all=False, udims=False, refresh=False) : #defines a function called "export_textures". The inputs come from the window ("" if not chosen). connect_maya is True when the Maya checkbox is ticked, export_all when "Export all texture sets" is chosen, udims when "Export as UDIMs" is ticked, refresh when the Refresh button is on.
    # Verify if a project is open before trying to export something
    if not substance_painter.project.is_open() :
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "No Project Open",
            "Open a project before exporting textures.")
        return

    # Collects everything that hasn't been chosen yet, so one error box can list all of it
    missing = []
    if not export_folder:
        missing.append("- an export folder (click Browse...)")
    if not export_preset_url:
        missing.append("- an output template (click Choose...)")

    # Stops the export and shows an error box if anything is missing
    if missing: #an empty list counts as False, so this only runs if something was added above
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(), #the window the error box belongs to, so it appears on top of Painter
            "Missing Export Settings", #the error box's title
            "You need to select the following before exporting:\n\n" + "\n".join(missing)) #"\n".join puts each item on its own line
        return

    # Builds the list of texture sets to export, in the format Painter's export settings need: [{"rootPath": name}, ...]
    if export_all:
        # every texture set in the Texture Set List
        export_list = [ { "rootPath" : str(texture_set) } for texture_set in substance_painter.textureset.all_texture_sets() ]
    else:
        # only the texture set currently being worked in. str(stack) turns the active stack into its name
        stack = substance_painter.textureset.get_active_stack()
        export_list = [ { "rootPath" : str(stack) } ]

    # Refresh always connects in Maya (that's its whole job), and asks first because it deletes nodes there
    if refresh:
        connect_maya = True
        answer = QtWidgets.QMessageBox.question(
            substance_painter.ui.get_main_window(),
            "Refresh Textures in Maya",
            "This exports the textures again, then in Maya DELETES the file texture nodes on the matching materials "
            "and builds new ones:\n\n" + "\n".join("- " + item["rootPath"] for item in export_list) +
            "\n\nThe normal map and Emission Strength nodes are kept.\n\nContinue?")
        if answer != QtWidgets.QMessageBox.StandardButton.Yes: #clicked No or closed the box
            return

    print( "Preset:" )
    print( export_preset_url )
    #These two lines write the chosen output template's URL in Painter's log window.

    # Stops with an error box if the chosen folder no longer exists (for example, it was deleted or renamed)
    if not os.path.isdir(export_folder):
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "Output Directory Not Found",
            "The selected output directory no longer exists:\n" + export_folder + "\n\nClick Browse... to choose another folder.")
        return

    Path = export_folder + "/" #the folder the textures will be saved in

    # UDIMs only exist in projects that use UV tiles (set when the project is created). Stop with a message if
    # none of the texture sets being exported has them.
    if udims and not any(substance_painter.textureset.TextureSet.from_name(item["rootPath"].split("/")[0]).has_uv_tiles()
                         for item in export_list):
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "No UV Tiles",
            "\"Export as UDIMs\" is ticked, but this project doesn't use the UV Tiles (UDIM) workflow, so there are "
            "no tiles to export.\n\nUntick \"Export as UDIMs\", or create the project with \"Use UV Tile workflow\" on.")
        return

    preset_to_use = export_preset_url #the chosen output template
    custom_presets = [ { "name" : "default", "maps" : [] } ] #an empty custom preset. Unused unless exporting UDIMs.
    if udims:
        # Each UV tile is exported as its own image, and the tile number has to be in the file name, e.g.
        # Bronze_Mat_BaseColor.1001.png, Bronze_Mat_BaseColor.1002.png. That's the naming Maya looks for.
        # If the template's file names don't have $udim, this makes a copy of the template with ".$udim" added.
        udim_maps = read_template_maps(export_preset_url)
        if udim_maps: #a template we could read (predefined ones can't be, and Painter names their tiles itself)
            for output_map in udim_maps:
                if "$udim" not in output_map.get("fileName", ""):
                    output_map["fileName"] = output_map.get("fileName", "") + ".$udim"
            custom_presets = [ { "name" : "udim", "maps" : udim_maps } ]
            preset_to_use = "udim" #use the copy, by its name

    # This is a dictionary that contains all the export settings that Painter needs.
    config = {
        "exportShaderParams"  : False, #export only the textures, not shader settings
        "exportPath" : Path, #the folder to export the textures to using the defined path vairable above.
        "exportList" : export_list, #which texture sets to export: the current one, or all of them (built above)
        "exportPresets" : custom_presets, #the UDIM copy of the template, when exporting UDIMs
        "defaultExportPreset" : preset_to_use, #tells Painter which output template to use: the one chosen in the window (or its UDIM copy).
        "exportParameters" : [
            {
                "parameters" : { "paddingAlgorithm": "infinite" } #fills the empty space around uv islands by stretching edge colours outward to prevent visible seams.
            }
        ]
        }

    

    #hands the settings defined in the dictionary, "config," and runs the export.
    #try/except catches errors from Painter and shows them in an error box instead of failing silently.
    try:
        result = substance_painter.export.export_project_textures( config )
    except Exception as error:
        QtWidgets.QMessageBox.critical(
            substance_painter.ui.get_main_window(),
            "Export Failed",
            "Painter could not export the textures:\n\n" + str(error))
        return

    #result.textures lists every file written, grouped by texture set. This counts them all.
    exported_count = sum(len(files) for files in result.textures.values())
    if exported_count == 0: #the export ran but wrote no files, e.g. the template has no maps
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "Nothing Exported",
            "No textures were exported with this output template:\n" + export_preset_url +
            "\n\nThe template may have been renamed, deleted, or has no maps set up. Click Choose... to pick it again.")
        return

    print("Exported " + str(exported_count) + " textures to " + Path) #writes a summary in Painter's log window

    #--- Connects the exported textures to the matching materials in Maya ---
    if not connect_maya: #the Maya checkbox isn't ticked, so stop here
        return

    invert_y = normal_is_directx(export_preset_url) #True if the template exports DirectX-style normals

    #result.textures is a dictionary: { (texture set name, stack name) : [exported file paths] }.
    #Each texture set is connected to its own Maya material, using only its own files.
    all_ok = True       #becomes False if Maya reports a problem for any texture set
    sections = []       #one block of text per texture set, for the result box
    for (texture_set_name, stack_name), files in result.textures.items():
        if not files: #nothing was exported for this texture set
            continue
        try:
            ok, text = connect_texture_set_in_maya(texture_set_name, files, export_preset_url, invert_y,
                                                   udims, refresh)
        except OSError: #Maya isn't open, or its command port isn't open
            QtWidgets.QMessageBox.warning(
                substance_painter.ui.get_main_window(),
                "Can't Reach Maya",
                "The textures were exported, but Painter couldn't connect to Maya.\n\n"
                "Make sure Maya is open, then run this in Maya's Script Editor (Python tab):\n\n"
                "import maya.cmds as cmds\n"
                "cmds.commandPort(name=\":" + str(MAYA_PORT) + "\", sourceType=\"python\")")
            return
        all_ok = all_ok and ok
        sections.append("[" + texture_set_name + "]\n" + text) #a heading with the texture set's name, then its results

    #Opens the Emission Strength slider window in Maya, listing every material that now has an emissive texture
    try:
        window_reply = show_emission_window_in_maya()
        print("Maya: " + window_reply)
        sections.append(window_reply.split(": ", 1)[-1])
        all_ok = all_ok and window_reply.startswith("OK")
    except OSError:
        sections.append("Couldn't open the Emission Strength window in Maya.")

    message = "\n\n".join(sections)
    if all_ok: #every connection worked for every texture set
        QtWidgets.QMessageBox.information(substance_painter.ui.get_main_window(), "Connected in Maya", message)
    else:
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "Maya Connection Problem",
            "The textures were exported, but Maya reported a problem:\n\n" + message)

def image_has_alpha(path):
    #True if the image file has an alpha (transparency) channel. QImageReader only reads the file's header,
    #so it's quick even for big textures. Returns False if the file can't be read.
    reader = QtGui.QImageReader(path)
    if not reader.canRead():
        return False
    image_format = reader.imageFormat() #the pixel format the file would load as, e.g. ARGB32 (with alpha) or RGB32
    if image_format == QtGui.QImage.Format.Format_Invalid: #some file types don't say in the header,
        return QtGui.QImage(path).hasAlphaChannel()        #so load the whole image to find out
    return QtGui.QImage(1, 1, image_format).hasAlphaChannel() #a 1x1 test image in that format: does it have alpha?

def connect_texture_set_in_maya(texture_set_name, files, export_preset_url, invert_y, udims=False, refresh=False):
    #Connects one texture set's exported files to its Maya material.
    #Returns (True if everything worked, the text to show in the result box).
    tile_files = [f.replace("\\", "/") for f in files] #the real files on disk (one per tile when exporting UDIMs)
    if udims:
        files = merge_udim_tiles(files) #one <UDIM> path per map instead of one file per tile
    base_color_file = find_texture_file(files, ("basecolor", "base_color", "albedo", "diffuse"))
    normal_file = find_texture_file(files, ("normal",))
    emissive_file = find_texture_file(files, ("emissive", "emission"))
    mask_items = find_mask_items(files, export_preset_url) #metallic, roughness and AO, read from the template

    #Some templates (like Painter's "PBR Metallic Roughness") don't export a separate opacity map: they store
    #opacity in the base color image's alpha channel. If no opacity map was found, and the base color image
    #has an alpha channel, that alpha is the opacity. Painter only writes the alpha when the texture set
    #has an opacity channel, so a base color without opacity has no alpha and is skipped.
    if base_color_file and not any(item["role"] == "opacity" for item in mask_items):
        #the base color file on disk (with UDIMs, its first tile, since the <UDIM> path isn't a real file)
        on_disk = next((f for f in tile_files if merge_udim_tiles([f])[0] == base_color_file), base_color_file)
        if image_has_alpha(on_disk):
            mask_items.append({"role": "opacity", "path": base_color_file, "channel": "A"})

    for item in mask_items:
        print("Template: " + texture_set_name + " " + item["role"] + " is channel " + item["channel"] + " of " + item["path"])
    if base_color_file is None and normal_file is None and emissive_file is None and not mask_items:
        return False, "None of its files could be matched to base color, normal, emissive, metallic, roughness or AO, so nothing was connected."

    material_names = maya_material_names(texture_set_name)
    replies = connect_textures_in_maya(material_names, base_color_file, normal_file, invert_y, mask_items,
                                       emissive_file, refresh)
    for reply in replies:
        print("Maya: " + texture_set_name + ": " + reply) #writes each of Maya's replies in Painter's log window

    #Builds the text from all the replies, each on its own line without the "OK: " / "ERROR: " at the start
    lines = [reply.split(": ", 1)[-1] for reply in replies]
    if not base_color_file:
        lines.append("No base color map was exported, so the base color was not connected.")
    if not normal_file:
        lines.append("No normal map was exported, so the normal was not connected.")
    if not emissive_file:
        lines.append("No emissive map was exported, so emission was not connected.")
    for role in ("metallic", "roughness", "ao", "opacity"):
        if not any(item["role"] == role for item in mask_items):
            lines.append("No " + role + " map was found in the template's exported files, so it was not connected.")
    return all(reply.startswith("OK") for reply in replies), "\n".join(lines)

# Tool Window

def start_plugin(): #a function that is called automatically when the plugin is ticked in the Python menu.
    #Creates the toolbar for the tool, stored in the variable "mainWindow"
    mainWindow = substance_painter.ui.add_toolbar("Custom Texture Exporter", "custom_texture_exporter_toolbar")

    #Builds the contents of the export window: an empty widget with a button inside it.
    panel = QtWidgets.QWidget()
    panel.setObjectName("custom_texture_exporter_panel") #unique ID so Painter remembers where the window was
    panel.setWindowTitle("Custom Texture Exporter") #the title shown on the window's tab
    layout = QtWidgets.QVBoxLayout(panel) #stacks things inside the window from top to bottom

    #--- Output folder row: a label, a text box showing the folder, and a Browse button ---
    layout.addWidget(QtWidgets.QLabel("Export folder:"))

    outputFolderUI = QtWidgets.QHBoxLayout() #places things side by side, left to right
    folderBox = QtWidgets.QLineEdit() #a one-line text box that holds the chosen folder path
    folderBox.setPlaceholderText("output directory") #grey hint shown while the box is empty
    folderBox.setReadOnly(True) #stops typing in the box; the folder can only be set with Browse...
    browseButton = QtWidgets.QPushButton("Browse...")

    def choose_folder(): #runs when Browse... is clicked
        #Opens the computer's file explorer so the user can pick a folder. Returns "" if they cancel.
        folder = QtWidgets.QFileDialog.getExistingDirectory(panel, "Choose export folder", folderBox.text())
        if folder: #only update the box if a folder was actually picked
            folderBox.setText(folder)
            settings.setValue("export_folder", folder) #remembers this folder for next time

    #Fills the box with the folder remembered from last time ("" if there isn't one yet)
    folderBox.setText(settings.value("export_folder", ""))

    browseButton.clicked.connect(choose_folder)
    outputFolderUI.addWidget(folderBox)
    outputFolderUI.addWidget(browseButton)
    layout.addLayout(outputFolderUI) #puts the row inside the window

    #--- Output template row: a label, a read-only box showing the template, and a Choose button ---
    layout.addWidget(QtWidgets.QLabel("Output template:"))

    outputTemplateUI = QtWidgets.QHBoxLayout() #places things side by side, left to right
    presetBox = QtWidgets.QLineEdit() #shows the name of the chosen output template
    presetBox.setPlaceholderText("output template") #grey hint shown while the box is empty
    presetBox.setReadOnly(True) #stops typing in the box; the template can only be set with Choose...
    presetButton = QtWidgets.QPushButton("Choose...")

    #The box only shows the template's name. Painter needs the template's URL, so it is stored here.
    #Both start with the template remembered from last time ("" if there isn't one yet).
    chosenPreset = {"url": settings.value("preset_url", "")}
    presetBox.setText(settings.value("preset_name", ""))

    def choose_preset(): #runs when Choose... is clicked
        #Builds a dictionary of every output template Painter has: { name shown in the list : template URL }
        presets = {}
        for preset in substance_painter.export.list_resource_export_presets(): #templates on the shelf, including your own
            #Skips templates with no maps. This happens when a template's file was renamed or deleted
            #but Painter still lists it, so exporting with it would produce nothing.
            try:
                if not preset.list_output_maps():
                    continue #jumps to the next template without adding this one
            except ValueError: #Painter can't read this template at all
                continue
            presets[preset.resource_id.name + "  (" + preset.resource_id.context + ")"] = preset.resource_id.url()
        for preset in substance_painter.export.list_predefined_export_presets(): #built-in templates, such as glTF
            presets[preset.name + "  (predefined)"] = preset.url

        names = sorted(presets.keys()) #the names in alphabetical order

        #--- Builds a pop-up window with a search box above a list of the templates ---
        dialog = QtWidgets.QDialog(panel) #a pop-up window that belongs to the export window
        dialog.setWindowTitle("Choose output template")
        dialog.resize(400, 450) #width, height in pixels
        dialogLayout = QtWidgets.QVBoxLayout(dialog) #stacks things from top to bottom

        searchBox = QtWidgets.QLineEdit() #the box you type in to search
        searchBox.setPlaceholderText("Search output templates...")
        searchBox.setClearButtonEnabled(True) #adds a small x to clear the search
        dialogLayout.addWidget(searchBox)

        templateList = QtWidgets.QListWidget() #the list of template names
        templateList.addItems(names)
        dialogLayout.addWidget(templateList)

        #OK and Cancel buttons. accept() closes the pop-up as "OK", reject() as "Cancel".
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        dialogLayout.addWidget(buttons)

        def filter_list(text): #runs every time the text in the search box changes
            for row in range(templateList.count()): #goes through every template in the list
                item = templateList.item(row)
                #hides the template if the search text isn't in its name (lower() makes it ignore capitals)
                item.setHidden(text.lower() not in item.text().lower())

        searchBox.textChanged.connect(filter_list)
        templateList.itemDoubleClicked.connect(dialog.accept) #double-clicking a template picks it straight away
        searchBox.setFocus() #puts the cursor in the search box so you can type immediately

        #exec() shows the pop-up and waits until it is closed. It returns Accepted if OK (or a double-click) was used.
        if dialog.exec() == QtWidgets.QDialog.Accepted:
            item = templateList.currentItem() #the template that is selected in the list
            if item is not None and not item.isHidden(): #only update if a visible template was actually selected
                name = item.text()
                presetBox.setText(name) #shows the name in the box
                chosenPreset["url"] = presets[name] #stores the URL for the export
                settings.setValue("preset_name", name) #remembers this template for next time
                settings.setValue("preset_url", presets[name])

    presetButton.clicked.connect(choose_preset)
    outputTemplateUI.addWidget(presetBox)
    outputTemplateUI.addWidget(presetButton)
    layout.addLayout(outputTemplateUI) #puts the row inside the window

    #--- Export scope: a drop-down menu to export only the current texture set, or all of them ---
    layout.addWidget(QtWidgets.QLabel("Texture sets:"))
    scopeMenu = QtWidgets.QComboBox() #a drop-down menu; you can only pick from its options, not type
    scopeMenu.addItem("Export current texture set") #option 0
    scopeMenu.addItem("Export all texture sets")    #option 1
    scopeMenu.setCurrentIndex(settings.value("export_scope", 0, type=int)) #the option remembered from last time
    scopeMenu.currentIndexChanged.connect(lambda index: settings.setValue("export_scope", index)) #remembers the choice
    layout.addWidget(scopeMenu)

    #--- Maya checkbox: when ticked, the textures are connected in Maya after exporting ---
    mayaCheckBox = QtWidgets.QCheckBox("Connect Textures to Material in Maya")
    mayaCheckBox.setChecked(settings.value("connect_maya", False, type=bool)) #ticked or not, as remembered from last time
    mayaCheckBox.toggled.connect(lambda checked: settings.setValue("connect_maya", checked)) #remembers the choice
    layout.addWidget(mayaCheckBox)

    #--- UDIM checkbox: exports one image per UV tile, and sets the Maya file nodes to UDIM mode ---
    udimCheckBox = QtWidgets.QCheckBox("Export as UDIMs")
    udimCheckBox.setChecked(settings.value("export_udims", False, type=bool))
    udimCheckBox.toggled.connect(lambda checked: settings.setValue("export_udims", checked))
    layout.addWidget(udimCheckBox)

    #--- Export button, with a Refresh button beside it ---
    buttonRow = QtWidgets.QHBoxLayout() #places the two buttons side by side
    exportButton = QtWidgets.QPushButton("Export Textures")
    #Refresh is an on/off button (setCheckable): click once to turn Refresh mode on, again to turn it off.
    refreshButton = QtWidgets.QPushButton("Refresh")
    refreshButton.setCheckable(True)
    refreshButton.setToolTip("Refresh mode: the big button re-exports the textures, deletes the old file texture nodes "
                             "on the Maya materials and connects new ones.")

    mayaChoice = {"checked": mayaCheckBox.isChecked()} #remembers the Maya checkbox while Refresh mode is on
    def set_refresh_mode(on):
        #In Refresh mode the Export button becomes the Refresh button, using the "Texture sets:" choice above
        #(current texture set or all of them).
        exportButton.setText("Refresh Textures in Maya" if on else "Export Textures")
        if on:
            #Refresh always connects in Maya, so the Maya checkbox is ticked and greyed out (it can't be changed)
            mayaChoice["checked"] = mayaCheckBox.isChecked()
            mayaCheckBox.setChecked(True)
            mayaCheckBox.setEnabled(False)
        else:
            mayaCheckBox.setEnabled(True)
            mayaCheckBox.setChecked(mayaChoice["checked"]) #puts it back the way it was
    refreshButton.toggled.connect(set_refresh_mode) #runs set_refresh_mode(True/False) each time Refresh is clicked

    #clicking the button runs the export, passing in the folder, the template, whether the Maya box is ticked,
    #whether "Export all texture sets" is chosen (currentIndex() == 1 is True for the second option),
    #whether "Export as UDIMs" is ticked, and whether Refresh mode is on
    exportButton.clicked.connect(lambda: export_textures(folderBox.text(), chosenPreset["url"], mayaCheckBox.isChecked(),
                                                         scopeMenu.currentIndex() == 1, udimCheckBox.isChecked(),
                                                         refreshButton.isChecked()))
    buttonRow.addWidget(exportButton, 1) #the 1 lets the Export button take up the spare width
    buttonRow.addWidget(refreshButton)
    layout.addLayout(buttonRow)

    #--- Emission button: opens the Emission Strength window in Maya again, e.g. after you closed it ---
    emissionButton = QtWidgets.QPushButton("Open Emission Strength Window in Maya")
    emissionButton.setToolTip("Brings back Maya's Emission Strength slider window. Nothing is exported.")
    emissionButton.clicked.connect(open_emission_window)
    layout.addWidget(emissionButton)
    layout.addStretch() #pushes everything to the top of the window

    #Turns the widget into a dockable Painter window, like the Layers or Properties windows.
    dock = substance_painter.ui.add_dock_widget(panel)
    dock.hide() #starts closed; the toolbar button opens it

    #The tool's picture: python/assets/icons/ToolIcon.png. __file__ is this script's own path
    #(python/plugins/custom_export.py), so ".." goes up to the python folder, then into assets/icons.
    iconPath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "icons", "ToolIcon.png")
    toolIcon = QtGui.QIcon(iconPath) if os.path.isfile(iconPath) else QtGui.QIcon() #an empty icon if the file is missing
    dock.setWindowIcon(toolIcon) #shows the picture on the window too, where Painter displays one

    #Creates the toolbar button, with the tool's picture and name. Passing mainWindow makes the toolbar its parent,
    #so the button isn't deleted when this function ends.
    Action = QAction(toolIcon, "Custom Texture Exporter", mainWindow)
    Action.setToolTip("Custom Texture Exporter: open the export window") #shown when the mouse rests on the button
    #Shows the picture with the name written beside it (a toolbar shows only the picture by default)
    mainWindow.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

    #Clicking the toolbar button opens the window instead of exporting.
    Action.triggered.connect(lambda: (dock.show(), dock.raise_()))

    #Puts the button on the toolbar
    mainWindow.addAction(Action)
    mainWindow.show() #makes sure the toolbar is visible, even if Painter remembered it as hidden

    #Also adds the same button to Painter's Window menu, so the tool can always be opened from there.
    substance_painter.ui.add_action(substance_painter.ui.ApplicationMenu.Window, Action)

    #adds the window's contents, the window and the toolbar to the list so close_plugin() removes them.
    #Keeping panel in this list also stops Python from deleting it (and its button) when this function ends.
    plugin_widgets.append(panel)
    plugin_widgets.append(dock)
    plugin_widgets.append(mainWindow)

def close_plugin():
    # Remove all widgets that have been added to the UI
    for widget in plugin_widgets: #
        substance_painter.ui.delete_ui_element(widget)

    plugin_widgets.clear() #empties the list

if __name__ == "__main__":
    start_plugin() #runs the start plugin function only when the file is run directly as a script.
