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

def export_textures(export_folder="") : #defines a function called "export_textures". export_folder is the folder chosen in the window ("" if none was chosen).
    # Verify if a project is open before trying to export something
    if not substance_painter.project.is_open() :
        return

    # Stops the export and shows an error box if no output folder has been chosen yet
    if not export_folder:
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(), #the window the error box belongs to, so it appears on top of Painter
            "No Output Directory", #the error box's title
            "You need to select an output directory to continue.\n\nClick Browse... to choose a folder.") #the message (\n starts a new line)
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

    # Stops with an error box if the chosen folder no longer exists (for example, it was deleted or renamed)
    if not os.path.isdir(export_folder):
        QtWidgets.QMessageBox.warning(
            substance_painter.ui.get_main_window(),
            "Output Directory Not Found",
            "The selected output directory no longer exists:\n" + export_folder + "\n\nClick Browse... to choose another folder.")
        return

    Path = export_folder + "/" #the folder the textures will be saved in

    # This is a dictionary that contains all the export settings that Painter needs.
    config = {
        "exportShaderParams"  : False, #export only the textures, not shader settings
        "exportPath" : Path, #the folder to export the textures to using the defined path vairable above.
        "exportList" : [ { "rootPath" : str(stack) } ], #which texture set to export, str(stack) turns the active stack into its name
        "exportPresets" : [ { "name" : "default", "maps" : [] } ],  #an empty custom preset. Currently unused.
        "defaultExportPreset" : export_preset.url(), #tells Painter to use the export preset defined earlier, in this case PBR Metallic Roughness.
        "exportParameters" : [
            {
                "parameters" : { "paddingAlgorithm": "infinite" } #fills the empty space around uv islands by stretching edge colours outward to prevent visible seams.
            }
        ]
        }

    

    substance_painter.export.export_project_textures( config ) #hands the settings defined in the directory, "config," and runs the export.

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

    browseButton.clicked.connect(choose_folder)
    outputFolderUI.addWidget(folderBox)
    outputFolderUI.addWidget(browseButton)
    layout.addLayout(outputFolderUI) #puts the row inside the window

    #--- Export button ---
    exportButton = QtWidgets.QPushButton("Export Textures")
    #clicking the button runs the export, passing in whatever folder is in the text box
    exportButton.clicked.connect(lambda: export_textures(folderBox.text()))
    layout.addWidget(exportButton)
    layout.addStretch() #pushes everything to the top of the window

    #Turns the widget into a dockable Painter window, like the Layers or Properties windows.
    dock = substance_painter.ui.add_dock_widget(panel)
    dock.hide() #starts closed; the toolbar button opens it

    #Creates the toolbar button. Passing mainWindow makes the toolbar its parent, so the button isn't deleted when this function ends.
    Action = QAction("Custom Python Export", mainWindow)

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
