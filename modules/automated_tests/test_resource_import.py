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

"""Test resources import"""

import unittest
import substance_painter.resource
import _substance_painter # for delete_resource
import os
import filecmp
from . import resources


class TestSessionImport(unittest.TestCase):
    """Test resources import in current session"""

    def test_import_session_resource_fail_1(self):
        """Try to import a session resource from a file that doesn't exists"""
        with self.assertRaises(ValueError):
            substance_painter.resource.import_session_resource(
                "not/a/valid/path", substance_painter.resource.Usage.BASE_MATERIAL)

    def test_import_session_resource_fail_2(self):
        """Try to import a session resource with an incompatible usage"""
        with self.assertRaises(ValueError):
            substance_painter.resource.import_session_resource(
                resources.test_image_path(), substance_painter.resource.Usage.SHADER)

    def test_import_session_resource_success(self):
        """Import a session resource"""
        resource = substance_painter.resource.import_session_resource(
            resources.test_image_path(), substance_painter.resource.Usage.TEXTURE)
        self.assertEqual(resource.location(), substance_painter.resource.ResourceLocation.SESSION)


class TestProjectImport(unittest.TestCase):
    """Test resources import in current project"""

    def test_import_session_resource_success(self):
        """Import a project resource"""
        with resources.new_default_project():
            resource = substance_painter.resource.import_project_resource(
                resources.test_image_path(), substance_painter.resource.Usage.TEXTURE)
            self.assertEqual(resource.location(),
                             substance_painter.resource.ResourceLocation.PROJECT)


class TestDirectShelfCopy(unittest.TestCase):
    """Test resources import in the user shelf are copied byte for byte"""

    def _import_usershelf_binary(self, original_filepath):
        shelf = substance_painter.resource.Shelves.user_shelf()
        base_name = os.path.basename(original_filepath)
        resource = shelf.import_resource(original_filepath,
                                         substance_painter.resource.Usage.TEXTURE)
        try:
            shelf_filepath = os.path.join(shelf.path(), "textures", base_name)
            self.assertTrue(os.path.exists(shelf_filepath))
            # Binary comparison
            self.assertTrue(filecmp.cmp(original_filepath, shelf_filepath, shallow=False))
        finally:
            _substance_painter.resource.delete_resource(resource.handle)

    def test_import_usershelf_binary_image(self):
        self._import_usershelf_binary(resources.test_image_path())

    def test_import_usershelf_binary_signedimage(self):
        self._import_usershelf_binary(resources.test_signedimage_path())


class TestShelvesImport(unittest.TestCase):
    """Test substance_painter.resource.Shelves/substance_painter.resource.Shelf"""

    def test_application_shelf_cannot_import_resources(self):
        """Test that the application shelf cannot import resources"""
        shelf = substance_painter.resource.Shelves.application_shelf()
        self.assertFalse(shelf.can_import_resources())

    def test_application_shelf_import_resources_fails(self):
        """Test that importing to the application shelf raises"""
        shelf = substance_painter.resource.Shelves.application_shelf()
        with self.assertRaises(RuntimeError):
            shelf.import_resource(resources.test_image_path(),
                                  substance_painter.resource.Usage.TEXTURE)

    def test_user_shelf_can_import_resources(self):
        """Test that the user shelf can import resources"""
        shelf = substance_painter.resource.Shelves.user_shelf()
        self.assertTrue(shelf.can_import_resources())
