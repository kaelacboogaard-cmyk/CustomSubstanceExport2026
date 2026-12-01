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

import _substance_painter

from enum import Enum, EnumMeta
from substance_painter import event, layerstack, project, resource, textureset
from substance_painter.colormanagement import Color, GenericColorSpace, LegacyColorSpace, DataColorSpace, NormalColorSpace

from . import resources, utilities


class ColorComparisonUtils(utilities.ComparisonUtils):

    def assertColorValueEqual(self, lhs, rhs):
        """
        Compare 2 color values with a lower precision to fit color
        engine conversion precision.
        """
        self.assertIterableFloatEqual(lhs, rhs, 5)

    def assertColorEqual(self, color, value_raw, color_space, srgb=None, working=None):
        """
        Test the interface of a Color object taking into account 3 scenarios:
          * Raw color space
          * Undefined color space
          * Defined color space aside from Raw

        Args:
          color: The color object.
          value_raw: The expected value stored in the Color object.
          color_space: The expected color space value stored in the Color object.
          srgb: The sRGB encoded value expected from the color. Only used if color_space is defined and not Raw.
          working: The working space encoded value expected from the color. Only used if color_space is defined and not Raw
        """
        self.assertColorValueEqual(color.value_raw, value_raw)
        self.assertEqual(color.color_space, color_space)
        if color_space == GenericColorSpace.Raw:
            self.assertColorValueEqual(color.value, value_raw)
            self.assertColorValueEqual(color.sRGB, value_raw)
            self.assertColorValueEqual(color.working, value_raw)
        elif color_space == None:
            with self.assertRaises(RuntimeError):
                color_no_cs.sRGB
            with self.assertRaises(RuntimeError):
                color_no_cs.working
            with self.assertRaises(RuntimeError):
                color_no_cs.convert(GenericColorSpace.Raw)
        else:
            self.assertColorValueEqual(color.value, srgb)
            self.assertColorValueEqual(color.sRGB, srgb)
            self.assertColorValueEqual(color.working, working)


class ColorManagementFixture(ColorComparisonUtils):

    @classmethod
    def _open_project(cls):
        """
        Open the default project
        Attributes:
           stack: The active stack of the project
           layer: A layer with a mask
        """
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.White)

    @classmethod
    def _open_project_ocio(cls):
        """
        Same as _open_project() but with a switch to OCIO color engine
        Attributes:
           color_spaces: Color space list of the test OCIO config
        """
        cls._open_project()

        # Switch to OCIO cm
        _substance_painter.project.switch_color_workflow_to_ocio(resources.substance_ocio_config(),
                                                                 "sRGB", "sRGB", "Linear", "sRGB",
                                                                 "sRGB", "sRGB", "Linear", "sRGB")
        cls.color_spaces = [
            'Linear', 'sRGB', 'Rec709', 'Rec2020', 'ACES - ACEScg', 'Display P3', 'ACES sRGB'
        ]

    @classmethod
    def _insert_fill(cls):
        return layerstack.insert_fill(layerstack.InsertPosition.from_textureset_stack(cls.stack))

    @classmethod
    def _close_project(cls):
        _substance_painter.fiber.run_from_main(project.close)

    @classmethod
    def _add_substance(cls):
        """
        Load a substance file tailored for color management tests
        Image inputs: input_neutral, input_override_working, input_override_rec2020
        Color inputs: color_v3, color_vec4, color_vec3_override, color_vec3_override_rec2020

        Attributes:
           substance: The resource ID of the loaded substance
           xxxx_default: Default color value of each image/color of the substance
        """
        cls.substance = resource.import_session_resource(
            resources.substance_colormanagement_test(),
            resource.Usage.TEXTURE).children()[0].identifier()

        cls.input_neutral_default = (0.2, 0.2, 1.0)
        cls.input_override_working_default = (0.2, 1.0, 0.2)
        cls.input_override_rec2020_default = (1.0, 0.2, 0.2)
        cls.color_v3_default = (0.2, 0.2, 1.0)
        cls.color_vec4_default = (0.2, 1.0, 0.2)
        cls.color_vec3_override_default = (1.0, 0.2, 0.2)
        cls.color_vec3_override_rec2020_default = (1.0, 0.2, 1.0)

    @classmethod
    def _add_bitmaps(cls):
        """
        Load bitmaps

        Attributes:
           bitmap: 8bit bitmap
           bitmap_32f: 32bit floating bitmap
        """
        cls.bitmap = resource.import_session_resource(resources.test_image_path(),
                                                      resource.Usage.TEXTURE).identifier()

        cls.bitmap_32f = resource.import_session_resource(resources.test_image_32f_path(),
                                                          resource.Usage.TEXTURE).identifier()

    @classmethod
    def _add_color_values(cls):
        """
        Add precomputed color values in different color spaces

        Below rec2020 values have been computed by our OCIO engine

        Attributes:
           sRGB/linear/rec2020: same value encoded in sRGB/linear/rec2020 color spaces
           sRGB2/linear2/rec20202: same value encoded in sRGB/linear/rec2020 color spaces
        """
        cls.sRGB = (0.199985, 0.6, 0.8)
        cls.linear = (0.03310, 0.31855, 0.60383)
        cls.rec2020 = (0.371556, 0.542277, 0.753935)

        cls.sRGB2 = (0.6, 0.8, 0.199985)
        cls.linear2 = (0.31855, 0.60383, 0.03310)
        cls.rec20202 = (0.628767, 0.759486, 0.269131)

    @classmethod
    def _add_font(cls):
        """
        Load a font

        Attributes:
           font: the loaded font
        """
        cls.font = resource.import_session_resource(resources.test_font_path(),
                                                    resource.Usage.FONT).identifier()

    def _test_source_get_set_color_space(self, source, default_cs, valid_cs_list):
        """
        Test the set/get/reset color space interface of the given source.

        This method will try to set all the known colorspaces of the API and
        depending on the supported list will either:
          * Assert the code raises for unsuported colorspaces
          * Assert the set/get works properly for supported colorspaces

        Args:
          source: The source to check.
          default_cs: The expected default color space of the source
          valid_cs_list: List of valid color spaces for the source. Can either be an enum type such as DataColorSpace, an enum value such as DataColorspace.data or a string
        """

        # Check source cs is the default one
        self.assertEqual(source.get_color_space(), default_cs)

        # Iterate over all the known color spaces and either:
        #   - If in the supported list: Set them and assert it works properly
        #   - If NOT in the supported list: Check the code raise if set on the source
        cs_enums = [GenericColorSpace, LegacyColorSpace, DataColorSpace, NormalColorSpace]
        for cs_enum in cs_enums:
            for cs_value in cs_enum:
                with self.subTest(cs_value):
                    if cs_enum in valid_cs_list or cs_value in valid_cs_list:
                        source.set_color_space(cs_value)
                        self.assertEqual(source.get_color_space(), cs_value)
                    else:
                        with self.assertRaises(ValueError):
                            source.set_color_space(cs_value)

        # Now iterate over the strings colorspace and check
        valid_cs_strings = [cs for cs in valid_cs_list if isinstance(cs, str)]
        invalid_cs_strings = [
            cs for cs in ["Rec2020", "UnknownColorspace"] if cs not in valid_cs_strings
        ]

        for cs_value in valid_cs_strings:
            with self.subTest(cs_value):
                source.set_color_space(cs_value)
                self.assertEqual(source.get_color_space(), cs_value)

        for cs_value in invalid_cs_strings:
            with self.subTest(cs_value):
                with self.assertRaises(ValueError):
                    source.set_color_space(cs_value)

        # Reset the color space of the source to its default one and check
        source.reset_color_space()
        self.assertEqual(source.get_color_space(), default_cs)

    def _test_source_available_color_spaces(self, source, valid_cs_list):
        """
        Test the list_available_color_spaces interface of the given source.

        Args:
          source: The source to check.
          valid_cs_list: List of valid color spaces for the source. Can either be an enum type such as DataColorSpace, an enum value such as DataColorspace.data or a string
        """

        def expand_list(valid_cs_list):
            expanded_valid_cs_list = [
                value for value in valid_cs_list if not isinstance(value, EnumMeta)
            ]
            expanded_valid_cs_list += [
                value for enum_type in valid_cs_list if isinstance(enum_type, EnumMeta)
                for value in enum_type
            ]
            return expanded_valid_cs_list

        def key(value):
            if (isinstance(value, Enum)):
                return (type(value).__name__, value.name)
            return (type(value).__name__, value)

        cs_list = source.list_available_color_spaces()
        expanded_cs_list = expand_list(cs_list)
        expanded_cs_list.sort(key=key)
        expanded_valid_cs_list = expand_list(valid_cs_list)
        expanded_valid_cs_list.sort(key=key)

        self.assertEqual(expanded_cs_list, expanded_valid_cs_list)
