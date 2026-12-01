##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2024 Adobe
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

"""Test layerstack events."""

import unittest

import _substance_painter
import substance_painter as sp

from . import resources


class TestLayerStacksModelDataChanged(unittest.TestCase):
    """Test LayerStacksModelDataChanged behavior."""

    def on_edition_entered(self, e):
        self.in_edition = True
        self.assertEqual(self.counter, 0)

    def on_edition_left(self, e):
        self.in_edition = False
        self.assertEqual(self.counter, 1)

    def on_data_changed(self, e):
        self.assertTrue(self.in_edition)
        self.counter += 1

    def setUp(self):
        self.counter = 0
        self.in_edition = False

        self._on_edition_entered = lambda e: self.on_edition_entered(e)
        self._on_edition_left = lambda e: self.on_edition_left(e)
        self._on_data_changed = lambda e: self.on_data_changed(e)

        sp.event.DISPATCHER.connect(sp.event.ProjectEditionEntered, self._on_edition_entered)
        sp.event.DISPATCHER.connect(sp.event.ProjectEditionLeft, self._on_edition_left)
        sp.event.DISPATCHER.connect(sp.event.LayerStacksModelDataChanged, self._on_data_changed)

    def tearDown(self):
        sp.event.DISPATCHER.disconnect(sp.event.ProjectEditionEntered, self._on_edition_entered)
        sp.event.DISPATCHER.disconnect(sp.event.ProjectEditionLeft, self._on_edition_left)
        sp.event.DISPATCHER.disconnect(sp.event.LayerStacksModelDataChanged, self._on_data_changed)

    def test_layerstacksmodeldatachanged_triggering_order(self):
        """Test LayerStacksModelDataChanged triggering order."""
        with resources.new_default_project():
            stack = sp.textureset.get_active_stack()
            pos = sp.layerstack.InsertPosition.from_textureset_stack(stack)
            sp.layerstack.insert_fill(pos)
