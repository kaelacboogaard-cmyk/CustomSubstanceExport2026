# Custom Substance Export 2026
-----
#### This is the CustomSubstanceExport tool to export texture sets from Substance Painter directly into Maya.

### Tech Stack
|Name|Version|
|-|-|
|python|3.13.9|
|pySide6|6.87|
|Substance 3D Painter|12.2.0|
|Maya|2027.2|

## Project Structure

## How to Install

### Substance Painter
1. #### Download and unzip the plugin folder
2. #### Go to substance and locate the python menu on the top bar and select Plugins Folder.
<img src = "./assets/images/Folder.png">

1. #### Copy the "plugins" and "assets" folders into the Plugins Folder location

<img src = "./assets/images/Files.jpg">

4. #### In substance painter, choose Python > Reload Plugins Folder. If "custom_export" does not show up, restart painter.
5. #### once it appears in the Python menu, "tick custom_export."
6. #### The plugin should now appear in the tool bar.

<img src = "./assets/images/PluginInstall.png">

### Maya
1. #### Open your scene in Maya, The material names must match the texture set names in Painter.
2. #### In Maya's Script Editor, run this in a Python tab:

       import maya.cmds as cmds
       cmds.commandPort(name=":7001", sourceType="python")

### How to Use.