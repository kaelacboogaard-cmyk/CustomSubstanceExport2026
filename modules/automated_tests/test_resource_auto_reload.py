##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2025 Adobe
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

"""Test resource automatic reload module."""

import dataclasses
import os
import tempfile
import unittest

import substance_painter as sp
import _substance_painter as _sp
from pathlib import Path

from . import resources as test_resources


@dataclasses.dataclass(frozen=True)
class _TestResource:
    name: str
    v1: Path
    v2: Path
    usage: sp.resource.Usage

    def copy_v1(self, dst_path):
        test_resources.copy_update(self.v1, dst_path / self.name)

    def copy_v2(self, dst_path):
        test_resources.copy_update(self.v2, dst_path / self.name)

    def search(self, shelf):
        resources = sp.resource.search(f's:{shelf}= n:{os.path.splitext(self.name)[0]}')
        return [resource.identifier() for resource in resources]


class TestResourceAutoReload(unittest.TestCase):
    """Test use of auto reload resources"""

    def setUp(self):
        # App state setup
        _sp.resource.set_auto_reload_resources(False)
        _sp.resource.set_auto_update_project(False)

        # Shelf setup
        self.tmp = tempfile.TemporaryDirectory()
        shelf_path = Path(self.tmp.name) / 'shelf'
        os.mkdir(shelf_path)
        self.shelf = sp.resource.Shelves.add('shelf', str(shelf_path))

        # Open project
        _sp.project.create_default_project()
        test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

    def tearDown(self):
        # Close project
        _sp.fiber.run_from_main(sp.project.close)

        # Clean shelf
        sp.resource.Shelves.remove(self.shelf.name())
        self.tmp.cleanup()

        # App state clean up
        _sp.resource.set_auto_reload_resources(False)
        _sp.resource.clear_session()

    def test_resource_auto_reload_works(self):
        """Test auto reload properly reload tracked resources"""

        res_path = Path(test_resources.auto_update_resources_path())
        resources = [
            _TestResource('image.png', res_path / 'image_v1.png', res_path / 'image_v2.png',
                          sp.resource.Usage.TEXTURE),
            _TestResource('image2.png', res_path / 'image_1_v1.png', res_path / 'image_1_v2.png',
                          sp.resource.Usage.TEXTURE),
            _TestResource('image3.png', res_path / 'image_2_v1.png', res_path / 'image_2_v2.png',
                          sp.resource.Usage.TEXTURE),
        ]

        tmp_path = Path(self.tmp.name)
        # Copy resources to temp dir
        for resource in resources:
            resource.copy_v1(tmp_path)

        # Import resources
        res_1 = sp.resource.import_project_resource(str(tmp_path / resources[0].name),
                                                    resources[0].usage).identifier()
        res_2 = sp.resource.import_session_resource(str(tmp_path / resources[1].name),
                                                    resources[1].usage).identifier()
        res_3 = self.shelf.import_resource(str(tmp_path / resources[2].name),
                                           resources[2].usage).identifier()

        # Override resources original files with new versions
        for resource in resources:
            resource.copy_v2(tmp_path)

        # Activate auto reload and wait for completion
        test_resources.fiber_execute_and_wait_for_events(
            lambda: _sp.resource.set_auto_reload_resources(True), [sp.event.ReloadResourcesEnded],
            2)

        # Check resources have been reloaded properly
        res_1_v2 = resources[0].search('project')
        self.assertEqual(len(res_1_v2), 1)
        self.assertEqual(res_1_v2[0].name, res_1.name)
        self.assertNotEqual(res_1_v2[0].version, res_1.version)

        res_2_v2 = resources[1].search('session')
        self.assertEqual(len(res_2_v2), 1)
        self.assertEqual(res_2_v2[0].name, res_2.name)
        self.assertNotEqual(res_2_v2[0].version, res_2.version)

        res_3_v2 = resources[2].search(self.shelf.name())
        self.assertEqual(len(res_3_v2), 1)
        self.assertEqual(res_3_v2[0].name, res_3.name)
        self.assertNotEqual(res_3_v2[0].version, res_3.version)
