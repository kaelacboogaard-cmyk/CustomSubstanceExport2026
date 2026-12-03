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
from PySide6.QtCore import QSettings #saves small values on the computer so they are remembered after Painter closes

#Where the plugin remembers its choices. On Windows, Qt keeps these in the registry under
#HKEY_CURRENT_USER\Software\CustomTextureExporter\custom_export
settings = QSettings("CustomTextureExporter", "custom_export")

plugin_widgets = []
#stores an empty list of everything the plugin adds to Painter's interface and removes it when the plugin is turned off.

def export_textures(export_folder="", export_preset_url="") : #defines a function called "export_textures". export_folder and export_preset_url come from the window ("" if not chosen).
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

    # Get the currently active layer stack currently being worked in and stores in in the variable called "stack"
    stack = substance_painter.textureset.get_active_stack()

    # Gets the material of the texture set stored in stack.
    material = stack.material()

    print( "Preset:" )
    print( export_preset_url )
    #These two lines write the chosen output template's URL in Painter's log window.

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
        "defaultExportPreset" : export_preset_url, #tells Painter which output template to use: the one chosen in the window.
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

    #--- Export button ---
    exportButton = QtWidgets.QPushButton("Export Textures")
    #clicking the button runs the export, passing in whatever folder is in the text box
    exportButton.clicked.connect(lambda: export_textures(folderBox.text(), chosenPreset["url"]))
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
