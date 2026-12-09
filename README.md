# Custom Texture Exporter 2026
-----
#### This is the CustomSubstanceExport tool to export texture sets from Substance Painter directly into Maya.

### Tech Stack
|Name|Version|
|-|-|
|python|3.13.9|
|pySide6|6.87|
|Substance 3D Painter|12.2.0|
|Maya|2027.2|

## How to Install

### Substance Painter
1. #### Download and unzip the plugin folder
2. #### Go to substance and locate the python menu on the top bar and select Plugins Folder.
<img src = "./assets/images/Folder.png">

1. #### Copy the "plugins" and "assets" folders into the Plugins Folder location

<img src = "./assets/images/Files.jpg">

4. #### In substance painter, choose Python > Reload Plugins Folder. If "custom_export" does not show up, restart painter.
5. #### once it appears in the Python menu, tick "custom_export."
6. #### The plugin should now appear in the tool bar.

<img src = "./assets/images/PluginInstall.png">

### Maya
1. #### Open your scene in Maya. The material names must match the texture set names in Painter.
2. #### In Maya's Script Editor, run this in a Python tab:

       import maya.cmds as cmds
       cmds.commandPort(name=":7001", sourceType="python")

## How to Use
1. #### Open your project in substance painter and your scene in maya.
2. #### Click on the "Custom Texture Exporter" icon on the toolbar to open the tool window.

<img src = "./assets/images/ToolWindow.png">

3. #### Click the "Browse..." button to select the location you want your textures to export to.
4. #### Click the "Choose..." button to select the output template for your textures.
5. #### In the Texture sets drop down, choose either "Export all texture sets" or "Export current texture set"
   1. Export current texture set exports the selected texture set in substance painter.
   2. Export all texture sets exports every texture set in painters texture set list.
6. #### Check "Connect Textures to Material in Maya" to connect textures automatically in maya.
7. #### Check "Export as UDIMs" for UDIM support in maya.
8. #### Click the "Export Textures Button" to export the textures. This creates and emission strength window in maya that can be toggles on and off using the "Open Emission Strength Window in Maya" button in the tool window. Drag the sliders to control the intensity of the Emissive value.

<img src = "./assets/images/Emission.png">

9.  #### To refresh textures, click the "Refresh" button and then click the "Refresh Textures in Maya" button to reconnect the refreshed textures.
10. #### Make sure to run the Python code in maya before using the tool or else is will not work.

<img src = "./assets/images/Refresh.png">

## Project Structure