##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2023 Adobe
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

"""Test layersack fill parameters."""

import dataclasses
import unittest

from collections.abc import Iterable

import _substance_painter
import substance_painter.event

from . import resources
from substance_painter import layerstack, resource, textureset


class TestLayerStackFillParameters(unittest.TestCase):
    """Test layersack fill parameters."""

    @classmethod
    def setUpClass(cls):
        project_settings = substance_painter.project.Settings(
            project_workflow=substance_painter.project.ProjectWorkflow.UVTile)
        substance_painter.project.create(mesh_file_path=resources.test_uv_tile_mesh_path(),
                                         settings=project_settings)
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        cls.layer = layerstack.insert_fill(insert_position)

        cls.image = resource.import_session_resource(
            resources.get_resource_path("test_image.png"),
            resource.Usage.TEXTURE).identifier()
        cls.image_sequence = resource.import_session_resource(
            resources.get_resource_path("udims_sequences/4udims_position.1001.png"),
            resource.Usage.TEXTURE).identifier()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def assertParamsAlmostEqual(self, a, b, places=7, msg=None, delta=None):
        for field in dataclasses.fields(a):
            field_a = getattr(a, field.name)
            field_b = getattr(b, field.name)
            if dataclasses.is_dataclass(field_a):
                self.assertParamsAlmostEqual(field_a, field_b, places, msg, delta)
            elif isinstance(field_a, Iterable):
                for fa, fb in zip(field_a, field_b):
                    self.assertAlmostEqual(fa, fb, places, msg, delta)
            else:
                self.assertAlmostEqual(field_a, field_b, places, msg, delta)

    def test_switch_to_fill(self):
        """Test switch to fill."""
        mode = layerstack.ProjectionMode.Fill
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)
        self.assertEqual(self.layer.get_projection_parameters(), None)

    def test_switch_to_uv(self):
        """Test switch to uv."""
        mode = layerstack.ProjectionMode.UV
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.UVProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.Nearest
        params.uv_wrapping_mode = layerstack.UVWrapMode.Repeat
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.CustomPhysicalSize,
            scale=[1.0, 2.0],
            rotation=3.0,
            offset=[4.0, 5.0])
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params)

    def test_switch_to_triplanar(self):
        """Test switch to triplanar."""
        mode = layerstack.ProjectionMode.Triplanar
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.TriplanarProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.BilinearHQ
        params.shape_crop_mode = layerstack.ShapeCropMode.ExtendsOutsideShape
        params.hardness = 0.789
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.Factors,
            scale=[4.0, 3.0],
            rotation=5.0,
            offset=[2.0, 1.0],
        )
        params.projection_3d = layerstack.Projection3DParams(
            offset=[0.1, 0.2, 0.3],
            rotation=[0.4, 0.5, 0.6],
            scale=[0.7, 0.8, 0.9],
        )
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params)

    def test_switch_to_planar(self):
        """Test switch to planar."""
        mode = layerstack.ProjectionMode.Planar
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.PlanarProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.BilinearSharp
        params.uv_wrapping_mode = layerstack.UVWrapMode.RepeatNone
        params.shape_crop_mode = layerstack.ShapeCropMode.CroppedToShape
        params.depth_culling = layerstack.ProjectionCullingParams(enabled=True, hardness=0.12)
        params.backface_culling = layerstack.ProjectionCullingParams(enabled=True, hardness=0.34)
        params.backface_culling_angle = 56.0
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.CustomPhysicalSize,
            scale=[4.0, 3.0],
            rotation=5.0,
            offset=[2.0, 1.0],
        )
        params.projection_3d = layerstack.Projection3DParams(
            offset=[0.1, 0.2, 0.3],
            rotation=[0.4, 0.5, 0.6],
            scale=[0.7, 0.8, 0.9],
        )
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params, places=5)

    def test_switch_to_warp(self):
        """Test switch to warp."""
        mode = layerstack.ProjectionMode.Warp
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.WarpProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.Nearest
        params.uv_wrapping_mode = layerstack.UVWrapMode.RepeatHorizontally
        params.shape_crop_mode = layerstack.ShapeCropMode.ExtendsOutsideShape
        params.projection_depth = 0.14
        params.depth_culling = layerstack.ProjectionCullingParams(enabled=True, hardness=0.47)
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.Factors,
            scale=[0.25, 0.58],
            rotation=0.36,
            offset=[0.69, 0.91],
        )
        params.projection_3d = layerstack.Projection3DParams(
            offset=[0.17, 0.42, 0.75],
            rotation=[0.28, 0.53, 0.86],
            scale=[0.39, 0.61, 0.94],
        )
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params)

    def test_switch_to_spherical(self):
        """Test switch to spherical."""
        mode = layerstack.ProjectionMode.Spherical
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.SphericalProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.BilinearHQ
        params.uv_wrapping_mode = layerstack.UVWrapMode.RepeatVertically
        params.shape_crop_mode = layerstack.ShapeCropMode.CroppedToShape
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.CustomPhysicalSize,
            scale=[0.1, 0.2],
            rotation=0.3,
            offset=[0.4, 0.5],
        )
        params.projection_3d = layerstack.Projection3DParams(
            offset=[0.11, 0.22, 0.33],
            rotation=[0.44, 0.55, 0.66],
            scale=[0.77, 0.88, 0.99],
        )
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params)

    def test_switch_to_cylindrical(self):
        """Test switch to cylindrical."""
        mode = layerstack.ProjectionMode.Cylindrical
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.CylindricalProjectionParams)

        params.filtering_mode = layerstack.FilteringMode.BilinearSharp
        params.uv_wrapping_mode = layerstack.UVWrapMode.Repeat
        params.shape_crop_mode = layerstack.ShapeCropMode.ExtendsOutsideShape
        params.angle = 180.0
        params.backface_culling = layerstack.ProjectionCullingParams(enabled=True, hardness=0.17)
        params.uv_transformation = layerstack.UVTransformationParams(
            scale_mode=layerstack.ScaleMode.CustomPhysicalSize,
            scale=[0.79, 0.93],
            rotation=0.31,
            offset=[0.14, 0.45],
        )
        params.projection_3d = layerstack.Projection3DParams(
            offset=[0.14, 0.47, 0.78],
            rotation=[0.89, 0.96, 0.63],
            scale=[0.32, 0.82, 0.15],
        )
        self.layer.set_projection_parameters(params)
        self.assertParamsAlmostEqual(self.layer.get_projection_parameters(), params)

    def test_assign_bitmap_sequence_switch_to_fill(self):
        """Test Assigning a Bitmap sequence resource to a fill switch its projection to fill"""
        insert_position = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill_layer = layerstack.insert_fill(insert_position)
        fill_layer.add_mask(layerstack.MaskBackground.Black)
        insert_position = layerstack.InsertPosition.inside_node(fill_layer, layerstack.NodeStack.Mask)
        fill_mask = layerstack.insert_fill(insert_position)

        initial_mode = layerstack.ProjectionMode.UV
        fill_layer.set_projection_mode(initial_mode)
        fill_mask.set_projection_mode(initial_mode)
        self.assertEqual(fill_layer.get_projection_mode(), initial_mode)
        self.assertEqual(fill_mask.get_projection_mode(), initial_mode)

        # Assigning classic bitmap should not impact the projection mode
        fill_layer.set_source(textureset.ChannelType.BaseColor, self.image)
        fill_mask.set_source(None, self.image)

        self.assertEqual(fill_layer.get_projection_mode(), initial_mode)
        self.assertEqual(fill_mask.get_projection_mode(), initial_mode)

        # Assigning sequence bitmap should switch the projection to fill
        fill_layer.set_source(textureset.ChannelType.BaseColor, self.image_sequence)
        fill_mask.set_source(None, self.image_sequence)

        self.assertEqual(fill_layer.get_projection_mode(), layerstack.ProjectionMode.Fill)
        self.assertEqual(fill_mask.get_projection_mode(), layerstack.ProjectionMode.Fill)


class TestLayerStackFillUVSetToUVSetParameters(unittest.TestCase):
    """Test layersack fill UVSetToUVSet parameters."""

    @classmethod
    def setUpClass(cls):
        substance_painter.project.create(mesh_file_path=resources.test_5_uv_sets_mesh_path())
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        cls.layer = layerstack.insert_fill(insert_position)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def test_switch_to_uvsettouvset(self):
        """Test switch to UVSetToUVSet."""
        mode = layerstack.ProjectionMode.UVSetToUVSet
        self.layer.set_projection_mode(mode)
        self.assertEqual(self.layer.get_projection_mode(), mode)

        params = self.layer.get_projection_parameters()
        self.assertIsInstance(params, layerstack.UVSetToUVSetProjectionParams)

        for i in range(1, 5):
            params.source_uv_set = i
            self.layer.set_projection_parameters(params)
            uvset = self.layer.get_projection_parameters().source_uv_set
            self.assertEqual(uvset, i)

        for i in range(5, 10):
            params.source_uv_set = i
            self.assertRaises(ValueError, self.layer.set_projection_parameters, params)
