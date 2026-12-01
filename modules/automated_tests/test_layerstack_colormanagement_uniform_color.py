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

"""Test layertsack colormanagement with uniform colors"""

import unittest

import _substance_painter

from . import resources, utilities, colormanagement_utils
from substance_painter import layerstack, textureset
from substance_painter.colormanagement import Color, GenericColorSpace


class SubstanceTweakHelpers:

    def _set_color_tweak3(self, source, name, color):
        source.set_parameters({name: color})
        return source.get_parameters()[name]

    def _set_color_tweak4(self, source, name, color):
        source.set_parameters({name: (color, 0.5)})
        color_alpha = source.get_parameters()[name]
        self.assertAlmostEqual(color_alpha[1], 0.5)
        return color_alpha[0]


class TestUniformColorManagementLegacy(unittest.TestCase,
                                       colormanagement_utils.ColorManagementFixture,
                                       SubstanceTweakHelpers):
    """Test layertsack colormanagement with uniform colors in legacy mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project()
        cls._add_substance()
        cls._add_font()
        cls._add_color_values()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    # ---------------------------------------------------------
    # ------------- Substance Image input ---------------------
    # ---------------------------------------------------------

    def _expect_substance_image_input_passthru_case(self, source, input, default):
        uniform = source.get_source(input)
        self.assertColorEqual(uniform.get_color(), default, GenericColorSpace.Raw)

        uniform = source.set_source(input, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB, GenericColorSpace.Raw)

        uniform = source.set_source(input, Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB2, GenericColorSpace.Raw)

        uniform = source.set_source(input, Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Raw)

    def test_substance_image_input_no_override(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)

        # Substance input without cs override are considered as passthru (RAW)
        self._expect_substance_image_input_passthru_case(source, "input_neutral",
                                                         self.input_neutral_default)

    def test_substance_image_input_override_rec2020(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)

        # Substance input with unknown override are considered passtrhu
        self._expect_substance_image_input_passthru_case(source, "input_override_rec2020",
                                                         self.input_override_rec2020_default)

    def test_substance_image_input_override_working(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_working"
        uniform = source.get_source(input_name)
        default = self.input_override_working_default
        default_sRGB = (0.48453, 1.0, 0.48453)
        self.assertColorEqual(uniform.get_color(), default, GenericColorSpace.Working, default_sRGB,
                              default)

        uniform = source.set_source(input_name, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)

        uniform = source.set_source(input_name, Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear2, GenericColorSpace.Working,
                              self.sRGB2, self.linear2)

        uniform = source.set_source(input_name, Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)

    # ---------------------------------------------------------
    # ------------- Substance Color input ---------------------
    # ---------------------------------------------------------

    def _test_substance_color_input_sRGB(self, name, default_sRGB, default_linear):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        params = source.get_parameters()
        color = params[name]
        self.assertIsInstance(color, Color)
        self.assertColorEqual(color, default_sRGB, GenericColorSpace.sRGB, default_sRGB,
                              default_linear)

        color = self._set_color_tweak3(source, name, Color(*self.sRGB))
        self.assertColorEqual(color, self.sRGB, GenericColorSpace.sRGB, self.sRGB, self.linear)

        color = self._set_color_tweak3(source, name, Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(color, self.sRGB2, GenericColorSpace.sRGB, self.sRGB2, self.linear2)

        color = self._set_color_tweak3(source, name, Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(color, self.sRGB, GenericColorSpace.sRGB, self.sRGB, self.linear)

    def test_substance_color_input_vec3(self):
        self._test_substance_color_input_sRGB("color_v3", self.color_v3_default,
                                              (0.03310, 0.03310, 1.0))

    def test_substance_color_input_vec3_override_rec2020(self):
        self._test_substance_color_input_sRGB("color_vec3_override_rec2020",
                                              self.color_vec3_override_rec2020_default,
                                              (1.0, 0.03310, 1.0))

    def test_substance_color_input_vec4(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        params = source.get_parameters()
        tweak_name = "color_vec4"
        color = params[tweak_name][0]
        self.assertIsInstance(color, Color)

        default = self.color_vec4_default
        default_linear = (0.03310, 1.0, 0.03310)
        self.assertColorEqual(color, default, GenericColorSpace.sRGB, default, default_linear)

        color = self._set_color_tweak4(source, tweak_name, Color(*self.sRGB))
        self.assertColorEqual(color, self.sRGB, GenericColorSpace.sRGB, self.sRGB, self.linear)

        color = self._set_color_tweak4(source, tweak_name, Color(*self.sRGB2,
                                                                 GenericColorSpace.sRGB))
        self.assertColorEqual(color, self.sRGB2, GenericColorSpace.sRGB, self.sRGB2, self.linear2)

        color = self._set_color_tweak4(source, tweak_name,
                                       Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(color, self.sRGB, GenericColorSpace.sRGB, self.sRGB, self.linear)

    def test_substance_color_input_vec3_override_working(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        params = source.get_parameters()
        tweak_name = "color_vec3_override"
        color = params[tweak_name]
        self.assertIsInstance(color, Color)

        default = self.color_vec3_override_default
        default_sRGB = (1.0, 0.48453, 0.48453)
        self.assertColorEqual(color, default, GenericColorSpace.Working, default_sRGB, default)

        color = self._set_color_tweak3(source, tweak_name, Color(*self.sRGB))
        self.assertColorEqual(color, self.linear, GenericColorSpace.Working, self.sRGB, self.linear)

        color = self._set_color_tweak3(source, tweak_name, Color(*self.sRGB2,
                                                                 GenericColorSpace.sRGB))
        self.assertColorEqual(color, self.linear2, GenericColorSpace.Working, self.sRGB2,
                              self.linear2)

        color = self._set_color_tweak3(source, tweak_name,
                                       Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(color, self.linear, GenericColorSpace.Working, self.sRGB, self.linear)

    # ---------------------------------------------------------
    # ------------- Fill uniform source colors ----------------
    # ---------------------------------------------------------
    def test_fill_uniform_content(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        uniform = fill.set_source(textureset.ChannelType.BaseColor, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)
        uniform = fill.set_source(textureset.ChannelType.BaseColor,
                                  Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear2, GenericColorSpace.Working,
                              self.sRGB2, self.linear2)
        uniform = fill.set_source(textureset.ChannelType.BaseColor,
                                  Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)

        # Metallic (not color managed)
        uniform = fill.set_source(textureset.ChannelType.Metallic, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB, GenericColorSpace.Raw)
        uniform = fill.set_source(textureset.ChannelType.Metallic,
                                  Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB2, GenericColorSpace.Raw)
        uniform = fill.set_source(textureset.ChannelType.Metallic,
                                  Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Raw)

    def test_fill_uniform_mask(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(insert_pos)

        uniform = fill.set_source(None, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB, GenericColorSpace.Raw)
        uniform = fill.set_source(None, Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.sRGB2, GenericColorSpace.Raw)
        uniform = fill.set_source(None, Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Raw)

    # ---------------------------------------------------------
    # ------------- Fill text source colors -------------------
    # ---------------------------------------------------------

    def _set_font(self, channel, color, fill):
        src = fill.set_source(channel, self.font)
        params = src.get_parameters()
        params.color = color
        params.background_color = color
        src.set_parameters(params)
        return src.get_parameters()

    def _assertFontColor(self, params, value_raw, color_space, srgb=None, linear=None):
        for attrib in ['color', 'background_color']:
            color = getattr(params, attrib)
            self.assertColorEqual(color, value_raw, color_space, srgb, linear)

    def test_fill_text_content(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(insert_pos)

        # BaseColor (color managed)
        params = self._set_font(textureset.ChannelType.BaseColor, Color(*self.sRGB), fill)
        self._assertFontColor(params, self.linear, GenericColorSpace.Working, self.sRGB,
                              self.linear)
        params = self._set_font(textureset.ChannelType.BaseColor,
                                Color(*self.sRGB2, GenericColorSpace.sRGB), fill)
        self._assertFontColor(params, self.linear2, GenericColorSpace.Working, self.sRGB2,
                              self.linear2)
        params = self._set_font(textureset.ChannelType.BaseColor,
                                Color(*self.linear, GenericColorSpace.Working), fill)
        self._assertFontColor(params, self.linear, GenericColorSpace.Working, self.sRGB,
                              self.linear)

        # Metallic (not color managed)
        params = self._set_font(textureset.ChannelType.Metallic, Color(*self.sRGB), fill)
        self._assertFontColor(params, self.sRGB, GenericColorSpace.Raw)
        params = self._set_font(textureset.ChannelType.Metallic,
                                Color(*self.sRGB2, GenericColorSpace.sRGB), fill)
        self._assertFontColor(params, self.sRGB2, GenericColorSpace.Raw)
        params = self._set_font(textureset.ChannelType.Metallic,
                                Color(*self.linear, GenericColorSpace.Working), fill)
        self._assertFontColor(params, self.linear, GenericColorSpace.Raw)

    def test_fill_text_mask(self):
        insert_pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(insert_pos)

        params = self._set_font(None, Color(*self.sRGB), fill)
        self._assertFontColor(params, self.sRGB, GenericColorSpace.Raw)
        params = self._set_font(None, Color(*self.sRGB2, GenericColorSpace.sRGB), fill)
        self._assertFontColor(params, self.sRGB2, GenericColorSpace.Raw)
        params = self._set_font(None, Color(*self.linear, GenericColorSpace.Working), fill)
        self._assertFontColor(params, self.linear, GenericColorSpace.Raw)


class TestUniformColorManagementOCIO(unittest.TestCase,
                                     colormanagement_utils.ColorManagementFixture,
                                     SubstanceTweakHelpers):
    """Test layertsack colormanagement with uniform colors in OCIO mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project_ocio()
        cls._add_substance()
        cls._add_color_values()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    def test_substance_image_input_override_rec2020(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        input_name = "input_override_rec2020"
        uniform = source.get_source(input_name)
        default = self.input_override_rec2020_default
        default_sRGB = (1.0, 0.48453, 0.48453)
        self.assertColorEqual(uniform.get_color(), default, GenericColorSpace.Working, default_sRGB,
                              default)

        uniform = source.set_source(input_name, Color(*self.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)

        uniform = source.set_source(input_name, Color(*self.sRGB2, GenericColorSpace.sRGB))
        self.assertColorEqual(uniform.get_color(), self.linear2, GenericColorSpace.Working,
                              self.sRGB2, self.linear2)

        uniform = source.set_source(input_name, Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(uniform.get_color(), self.linear, GenericColorSpace.Working,
                              self.sRGB, self.linear)

    def test_substance_color_input_vec3_override_rec2020(self):
        fill = self._insert_fill()
        source = fill.set_source(textureset.ChannelType.BaseColor, self.substance)
        params = source.get_parameters()
        tweak_name = "color_vec3_override_rec2020"
        color = params[tweak_name]
        self.assertIsInstance(color, Color)

        default = self.color_vec3_override_rec2020_default
        default_sRGB = (1.125, 0.0, 1.04069)
        default_linear = (1.55484, -0.069947, 1.09508)
        self.assertColorEqual(color, default, "Rec2020", default_sRGB, default_linear)

        color = self._set_color_tweak3(source, tweak_name, Color(*self.sRGB))
        self.assertColorEqual(color, self.rec2020, "Rec2020", self.sRGB, self.linear)

        color = self._set_color_tweak3(source, tweak_name, Color(*self.sRGB2,
                                                                 GenericColorSpace.sRGB))
        self.assertColorEqual(color, self.rec20202, "Rec2020", self.sRGB2, self.linear2)

        color = self._set_color_tweak3(source, tweak_name,
                                       Color(*self.linear, GenericColorSpace.Working))
        self.assertColorEqual(color, self.rec2020, "Rec2020", self.sRGB, self.linear)
