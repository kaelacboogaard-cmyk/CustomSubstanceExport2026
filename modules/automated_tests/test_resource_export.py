##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2026 Adobe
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

"""Test resources export"""

import filecmp
import os
import tempfile
import unittest

import substance_painter.project
import substance_painter.resource
import _substance_painter.resource
from . import resources


class TestShelfExport(unittest.TestCase):
    """Resources exported from the user shelf are byte-for-byte copies"""

    def _export_usershelf_binary(self, original_filepath):
        shelf = substance_painter.resource.Shelves.user_shelf()
        resource = shelf.import_resource(
            original_filepath, substance_painter.resource.Usage.TEXTURE)
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                exported_path = _substance_painter.resource.export_resource(
                    resource.handle, tmpdir)
                self.assertTrue(
                    filecmp.cmp(original_filepath, exported_path, shallow=False))
        finally:
            _substance_painter.resource.delete_resource(resource.handle)

    def test_export_usershelf_binary_image(self):
        """Exporting a plain image from the shelf preserves it byte-for-byte"""
        self._export_usershelf_binary(resources.test_image_path())

    def test_export_usershelf_binary_signedimage(self):
        """Exporting a signed image from the shelf preserves it byte-for-byte (no re-signing)"""
        self._export_usershelf_binary(resources.test_signedimage_path())


class TestProjectExport(unittest.TestCase):
    """Resources exported from a project carry credentials"""

    def test_export_project_resource_has_credential(self):
        """Exporting a signed image from a project produces a credentialed file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            with resources.new_default_project():
                resource = substance_painter.resource.import_project_resource(
                    resources.test_signedimage_path(),
                    substance_painter.resource.Usage.TEXTURE)
                # Need to save the spp so that image is reencoded.
                substance_painter.project.save_as(
                    os.path.join(tmpdir, 'project.spp'))
                exported_path = _substance_painter.resource.export_resource(
                    resource.handle, tmpdir)
                _substance_painter.resource.assert_credential(exported_path, 2)
