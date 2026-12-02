#os is python's built in a os module that used to access folders and files.
import os

# Substance 3D Painter API modules
import substance_painter.ui #imports Painter's interface.
import substance_painter.export #imports Painter's texture esport.
import substance_painter.project #imports information about the open painter project
import substance_painter.textureset #imports access to Painter's texture set of the open project
import substance_painter.resource #finds shelf assets, such as export presets.

# PySide module to build custom UI
from PySide6 import QtWidgets
from PySide6.QtGui import QAction 

plugin_widgets = []
#stores an empty list of everything the plugin adds to Painter's interface and removes it when the plugin is turned off.

def export_textures() : #this defines a function called, "export_textures"
    # Verify if a project is open before trying to export something
    if not substance_painter.project.is_open() :
        return

    # Get the currently active layer stack currently being worked in and stores in in the variable called "stack"
    stack = substance_painter.textureset.get_active_stack()

    # Gets the material of the texture set stored in stack.
    material = stack.material() 

    # Build Export Preset resource URL
    # - Context: name of the library where the resource is located
    # - Name: name of the resource (filename without extension or Substance graph path)
    export_preset = substance_painter.resource.ResourceID(
        context="starter_assets",
        name="PBR Metallic Roughness" )

    print( "Preset:" )
    print( export_preset.url() )
    #These two lines write text in Painter's log window.

    # Stores the resolution of the texture set in the export settings
    resolution = material.get_resolution()

    Path = substance_painter.project.file_path() #gets the file path for the Painter file.
    Path = os.path.dirname(Path) + "/" #the folder the textures will be saved in

    # This is a dictionary that contains all the export settings that Painter needs.
    config = {
        "exportShaderParams"  : False, #export only the textures, not shader settings
        "exportPath" : Path, #the folder to export the textures to using the defined path vairable above.
        "exportList" : [ { "rootPath" : str(stack) } ], #which texture set to 
        "exportPresets" : [ { "name" : "default", "maps" : [] } ],
        "defaultExportPreset" : export_preset.url(),
        "exportParameters" : [
            {
                "parameters" : { "paddingAlgorithm": "infinite" }
            }
        ]
        }

    

    substance_painter.export.export_project_textures( config )

def start_plugin():
    # Create a text widget for a menu
    Action = QAction("Custom Python Export",
            triggered=export_textures)

    # Add this widget to the existing File menu of the application
    substance_painter.ui.add_action(
    substance_painter.ui.ApplicationMenu.File,
    Action )

    # Store the widget for proper cleanup later when stopping the plugin
    plugin_widgets.append(Action)

def close_plugin():
    # Remove all widgets that have been added to the UI
    for widget in plugin_widgets:
        substance_painter.ui.delete_ui_element(widget)

    plugin_widgets.clear()

if __name__ == "__main__":
    start_plugin()
