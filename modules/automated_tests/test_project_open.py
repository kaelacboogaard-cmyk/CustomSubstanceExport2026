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

"""Test project open."""

import platform
import unittest

import substance_painter
import _substance_painter.project

from . import resources


class TestProjectOpen(unittest.TestCase):
    """Test project open."""

    def test_project_open(self):
        """Test project open."""
        with resources.open_project("layerstack-cube.spp"):
            self.assertTrue(True)
        self.assertEqual(_substance_painter.project.state(), _substance_painter.project.State.Closed)

    def test_project_open_newer_binary_data_version(self):
        """
        Test open a too recent file

        This test opens a file was created with a MAX(UInt32) binary
        format version to simulate newer version that can't be load
        by Painter. The idea is to make sure older painter version
        don't crash when trying to open a file created with a Painter
        version more recent.
        """
        substance_painter.project.open(resources.project_future_binary_data())
        # Loading should not crash painter and the failed loading should close the project.
        resources.fiber_wait_for_event(substance_painter.event.ProjectClosed, 5.0)
