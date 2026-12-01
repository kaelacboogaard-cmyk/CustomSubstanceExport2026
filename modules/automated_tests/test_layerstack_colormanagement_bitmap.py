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

"""Test layertsack colormanagement with bitmaps"""

import unittest

import _substance_painter

from . import resources, utilities, colormanagement_utils
from substance_painter import layerstack, textureset
from substance_painter.colormanagement import Color, GenericColorSpace, LegacyColorSpace, DataColorSpace, NormalColorSpace


class TestBitmapsColorManagementLegacy(unittest.TestCase,
                                       colormanagement_utils.ColorManagementFixture):
    """Test layertsack colormanagement with bitmaps in legacy mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project()
        cls._add_substance()
        cls._add_bitmaps()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    # ---------------------------------------------------------
    # ------------- Substance Image input ---------------------
    # ---------------------------------------------------------

    def test_substance_image_input_no_override(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_neutral"
        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

    def test_substance_image_input_override_rec2020(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_rec2020"

        # Substance input with unknown override are considered passtrhu
        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

        # Substance input with unknown override are considered passtrhu
        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

    def test_substance_image_input_override_working(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_working"

        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, LegacyColorSpace.sRGB,
                                              [LegacyColorSpace, GenericColorSpace])

        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, LegacyColorSpace.Linear,
                                              [LegacyColorSpace, GenericColorSpace])

    # ---------------------------------------------------------
    # ------------- Fill bitmaps source -----------------------
    # ---------------------------------------------------------
    def test_fill_bitmap_content(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap)
        self._test_source_get_set_color_space(source, LegacyColorSpace.sRGB,
                                              [LegacyColorSpace, GenericColorSpace])
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap_32f)
        self._test_source_get_set_color_space(source, LegacyColorSpace.Linear,
                                              [LegacyColorSpace, GenericColorSpace])

        # Metallic (data)
        source = fill.set_source(textureset.ChannelType.Metallic, self.bitmap)
        self._test_source_get_set_color_space(source, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

        # Normal (normal)
        source = fill.set_source(textureset.ChannelType.Normal, self.bitmap)
        self._test_source_get_set_color_space(source, NormalColorSpace.NormalXYZLeft,
                                              [NormalColorSpace, GenericColorSpace.Raw])

    def test_fill_bitmap_mask(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(insert_pos)
        source = fill.set_source(None, self.bitmap)
        self._test_source_get_set_color_space(source, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

    def test_fill_bitmap_available_color_spaces(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap)

        self._test_source_available_color_spaces(source, [LegacyColorSpace, GenericColorSpace])

        # Metallic (data)
        source = fill.set_source(textureset.ChannelType.Metallic, self.bitmap)
        self._test_source_available_color_spaces(source, [DataColorSpace, GenericColorSpace.Raw])

        # Normal (normal)
        source = fill.set_source(textureset.ChannelType.Normal, self.bitmap)
        self._test_source_available_color_spaces(source, [NormalColorSpace, GenericColorSpace.Raw])


class TestUniformColorManagementOCIO(unittest.TestCase,
                                     colormanagement_utils.ColorManagementFixture):
    """Test layertsack colormanagement with bitmaps in OCIO mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project_ocio()
        cls._add_substance()
        cls._add_bitmaps()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    # ---------------------------------------------------------
    # ------------- Substance Image input ---------------------
    # ---------------------------------------------------------

    def test_substance_image_input_no_override(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_neutral"
        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

    def test_substance_image_input_override_rec2020(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_rec2020"
        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, "sRGB",
                                              [GenericColorSpace, "Linear", "Rec2020"])

        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, "Linear",
                                              [GenericColorSpace, "sRGB", "Rec2020"])

    def test_substance_image_input_override_working(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_working"
        bitmap = source.set_source(input_name, self.bitmap)
        self._test_source_get_set_color_space(bitmap, "sRGB",
                                              [GenericColorSpace, "Linear", "Rec2020"])

        bitmap = source.set_source(input_name, self.bitmap_32f)
        self._test_source_get_set_color_space(bitmap, "Linear",
                                              [GenericColorSpace, "sRGB", "Rec2020"])

    # ---------------------------------------------------------
    # ------------- Fill bitmaps source -----------------------
    # ---------------------------------------------------------

    def test_fill_bitmap_content(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap)
        self._test_source_get_set_color_space(source, 'sRGB',
                                              [*self.color_spaces, GenericColorSpace])
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap_32f)
        self._test_source_get_set_color_space(source, 'Linear',
                                              [*self.color_spaces, GenericColorSpace])

        # Metallic (data)
        source = fill.set_source(textureset.ChannelType.Metallic, self.bitmap)
        self._test_source_get_set_color_space(source, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

        # Normal (normal)
        source = fill.set_source(textureset.ChannelType.Normal, self.bitmap)
        self._test_source_get_set_color_space(source, NormalColorSpace.NormalXYZLeft,
                                              [NormalColorSpace, GenericColorSpace.Raw])

    def test_fill_bitmap_mask(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(insert_pos)
        source = fill.set_source(None, self.bitmap)
        self._test_source_get_set_color_space(source, DataColorSpace.Data,
                                              [DataColorSpace, GenericColorSpace.Raw])

    def test_fill_bitmap_available_color_spaces(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        source = fill.set_source(textureset.ChannelType.BaseColor, self.bitmap)
        self._test_source_available_color_spaces(source, [*self.color_spaces, GenericColorSpace])

        # Metallic (data)
        source = fill.set_source(textureset.ChannelType.Metallic, self.bitmap)
        self._test_source_available_color_spaces(source, [DataColorSpace, GenericColorSpace.Raw])

        # Normal (normal)
        source = fill.set_source(textureset.ChannelType.Normal, self.bitmap)
        self._test_source_available_color_spaces(source, [NormalColorSpace, GenericColorSpace.Raw])
