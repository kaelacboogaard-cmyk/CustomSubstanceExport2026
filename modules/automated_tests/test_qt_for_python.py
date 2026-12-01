##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2020 Adobe
# All Rights Reserved.
#
# NOTICE:  All information contained herein is, and remains
# the property of Adobe and its suppliers, if any. The intellectual
# and technical concepts contained herein are proprietary to Adobe
# and its suppliers and are protected by all applicable intellectual
# property laws, including trade secret and copyright laws.
# Dissemination of this information or reproduction of this material
# is strictly forbidden unless prior written permission is obtained
# from Adobe.
##########################################################################

"""Test Qt for python integration"""

import importlib
import platform
import unittest


class TestQtForPythonModules(unittest.TestCase):
    """Test qt for python modules"""

    def test_import_shiboken6_modules(self):
        """Test that shiboken6 module can be loaded"""
        try:
            import shiboken6  # pylint: disable=import-outside-toplevel, unused-import
        except:  # pylint: disable=bare-except
            self.fail("Failed to load shiboken6 module.")

    def test_import_pyside6_modules(self):
        """Test that required PySide6 modules can be loaded"""
        # pylint: disable=fixme
        # TODO: get list of PySide modules from cmake config (in ThirdPartyModules.cmake).
        # fixme qt 6.8.5 : some modules are not found from time to time on windows builders
        # they have been deactivated in 5235688fe0ff74b2ae683e87c8fe335ce7f3609e
        pyside_modules = [
            #'Charts',
            'Concurrent',
            'Core',
            'Gui',
            'Multimedia',
            'MultimediaWidgets',
            'Network',
            'OpenGL',
            #'OpenGLWidgets',
            'PrintSupport',
            'Qml',
            'Quick',
            'QuickWidgets',
            'Sql',
            'Svg',
            #'UiTools',
            'WebChannel',
            'WebEngineCore',
            'WebEngineWidgets',
            'WebSockets',
            'Widgets',
            'Xml',
        ]

        for module_name in pyside_modules:
            try:
                importlib.import_module("PySide6.Qt{}".format(module_name))
            except ImportError as error:
                self.fail("Failed to load PySide6 module: \n{}".format(error))
