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

"""Test colormanagement color object"""

import unittest

import _substance_painter

from . import resources, utilities, colormanagement_utils
from substance_painter.colormanagement import Color, GenericColorSpace


class TestColorManagementColorObjectLegacy(unittest.TestCase,
                                           colormanagement_utils.ColorManagementFixture):
    """Test colormanagement Color object in legacy mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project()
        cls._add_color_values()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    def test_color_object_no_color_space(self):
        color_no_cs = Color(*self.sRGB)
        self.assertColorValueEqual(color_no_cs.value_raw, self.sRGB)
        self.assertEqual(color_no_cs.color_space, None)
        self.assertColorValueEqual(color_no_cs.value, self.sRGB)
        with self.assertRaises(RuntimeError):
            color_no_cs.sRGB
        with self.assertRaises(RuntimeError):
            color_no_cs.working
        with self.assertRaises(RuntimeError):
            color_no_cs.convert(GenericColorSpace.Raw)

    def test_color_object_srgb(self):
        color_srgb = Color(*self.sRGB, GenericColorSpace.sRGB)
        self.assertColorValueEqual(color_srgb.value_raw, self.sRGB)
        self.assertEqual(color_srgb.color_space, GenericColorSpace.sRGB)
        self.assertColorValueEqual(color_srgb.value, self.sRGB)
        self.assertColorValueEqual(color_srgb.sRGB, self.sRGB)
        self.assertColorValueEqual(color_srgb.working, self.linear)
        self.assertColorValueEqual(color_srgb.convert(GenericColorSpace.Raw), self.sRGB)

    def test_color_object_working(self):
        color_working = Color(*self.linear, GenericColorSpace.Working)
        self.assertColorValueEqual(color_working.value_raw, self.linear)
        self.assertEqual(color_working.color_space, GenericColorSpace.Working)
        self.assertColorValueEqual(color_working.value, self.sRGB)
        self.assertColorValueEqual(color_working.sRGB, self.sRGB)
        self.assertColorValueEqual(color_working.working, self.linear)
        self.assertColorValueEqual(color_working.convert(GenericColorSpace.Raw), self.linear)

    def test_color_object_raw(self):
        color_value = (0.3, 0.445, 0.873)
        color_raw = Color(*color_value, GenericColorSpace.Raw)
        self.assertColorValueEqual(color_raw.value_raw, color_value)
        self.assertEqual(color_raw.color_space, GenericColorSpace.Raw)
        self.assertColorValueEqual(color_raw.value, color_value)
        self.assertColorValueEqual(color_raw.sRGB, color_value)
        self.assertColorValueEqual(color_raw.working, color_value)
        self.assertColorValueEqual(color_raw.convert(GenericColorSpace.sRGB), color_value)
        self.assertColorValueEqual(color_raw.convert(GenericColorSpace.Working), color_value)
        self.assertColorValueEqual(color_raw.convert(GenericColorSpace.Raw), color_value)


class TestColorManagementColorObjectOCIO(unittest.TestCase,
                                         colormanagement_utils.ColorManagementFixture):
    """Test colormanagement Color object in OCIO mode"""

    @classmethod
    def setUpClass(cls):

        cls._open_project_ocio()
        cls._add_color_values()

    @classmethod
    def tearDownClass(cls):
        cls._close_project()

    def test_color_object_no_color_space(self):
        color_no_cs = Color(*self.sRGB)
        self.assertColorValueEqual(color_no_cs.value_raw, self.sRGB)
        self.assertEqual(color_no_cs.color_space, None)
        self.assertColorValueEqual(color_no_cs.value, self.sRGB)
        with self.assertRaises(RuntimeError):
            color_no_cs.sRGB
        with self.assertRaises(RuntimeError):
            color_no_cs.working
        with self.assertRaises(RuntimeError):
            color_no_cs.convert(GenericColorSpace.Raw)

    def test_color_object_srgb(self):
        color_srgb = Color(*self.sRGB, GenericColorSpace.sRGB)
        self.assertColorValueEqual(color_srgb.value_raw, self.sRGB)
        self.assertEqual(color_srgb.color_space, GenericColorSpace.sRGB)
        self.assertColorValueEqual(color_srgb.value, self.sRGB)
        self.assertColorValueEqual(color_srgb.sRGB, self.sRGB)
        self.assertColorValueEqual(color_srgb.working, self.linear)
        self.assertColorValueEqual(color_srgb.convert(GenericColorSpace.Raw), self.sRGB)
        self.assertColorValueEqual(color_srgb.convert("Rec2020"), self.rec2020)

    def test_color_object_working(self):
        color_working = Color(*self.linear, GenericColorSpace.Working)
        self.assertColorValueEqual(color_working.value_raw, self.linear)
        self.assertEqual(color_working.color_space, GenericColorSpace.Working)
        self.assertColorValueEqual(color_working.value, self.sRGB)
        self.assertColorValueEqual(color_working.sRGB, self.sRGB)
        self.assertColorValueEqual(color_working.working, self.linear)
        self.assertColorValueEqual(color_working.convert(GenericColorSpace.Raw), self.linear)
        self.assertColorValueEqual(color_working.convert("Rec2020"), self.rec2020)

    def test_color_object_raw(self):
        color_value = (0.3, 0.445, 0.873)
        color_raw = Color(*color_value, GenericColorSpace.Raw)
        self.assertColorValueEqual(color_raw.value_raw, color_value)
        self.assertEqual(color_raw.color_space, GenericColorSpace.Raw)
        self.assertColorValueEqual(color_raw.value, color_value)
        self.assertColorValueEqual(color_raw.sRGB, color_value)
        self.assertColorValueEqual(color_raw.working, color_value)
        self.assertColorValueEqual(color_raw.convert(GenericColorSpace.Raw), color_value)
        self.assertColorValueEqual(color_raw.convert("Rec2020"), color_value)

    def test_color_object_rec2020(self):
        color_rec2020 = Color(*self.rec2020, "Rec2020")
        self.assertColorValueEqual(color_rec2020.value_raw, self.rec2020)
        self.assertEqual(color_rec2020.color_space, "Rec2020")
        self.assertColorValueEqual(color_rec2020.value, self.sRGB)
        self.assertColorValueEqual(color_rec2020.sRGB, self.sRGB)
        self.assertColorValueEqual(color_rec2020.working, self.linear)
        self.assertColorValueEqual(color_rec2020.convert(GenericColorSpace.Raw), self.rec2020)
        self.assertColorValueEqual(color_rec2020.convert("Rec2020"), self.rec2020)
