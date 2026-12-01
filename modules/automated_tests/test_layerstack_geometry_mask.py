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

import unittest

import _substance_painter

from . import resources
from substance_painter import event, layerstack, project, textureset


class TestGeometryMaskGetSet(unittest.TestCase):
    """Test the new get_geometry_mask / set_geometry_mask entry points and check also the old API."""

    @classmethod
    def setUpClass(cls):
        project_settings = project.Settings(
            project_workflow= project.ProjectWorkflow.UVTile)
        project.create(
            mesh_file_path=resources.test_3_uv_tile_4_meshes_path(),
            settings=project_settings)
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.textureset = cls.stack.material()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_set_geometry_mask_mesh_inclusion(self):
        """Set geometry mask to Mesh mode with inclusion list."""
        enabled_meshes = ["Cube1", "Cube3"]
        params = layerstack.GeometryMaskMeshParams(
            inclusion_list=True, meshes=enabled_meshes)
        self.layer.set_geometry_mask(params)

        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskMeshParams)
        self.assertTrue(result.inclusion_list)
        self.assertEqual(set(result.meshes), set(enabled_meshes))

    def test_set_geometry_mask_mesh_exclusion(self):
        """Set geometry mask to Mesh mode with exclusion list."""
        excluded_meshes = ["Cube1"]
        params = layerstack.GeometryMaskMeshParams(
            inclusion_list=False, meshes=excluded_meshes)
        self.layer.set_geometry_mask(params)

        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskMeshParams)
        self.assertFalse(result.inclusion_list)
        self.assertEqual(set(result.meshes), set(excluded_meshes))

    def test_set_geometry_mask_uvtile_inclusion(self):
        """Set geometry mask to UVTile mode with inclusion list."""
        uv_tile = self.textureset.uv_tile(0, 0)
        params = layerstack.GeometryMaskUVTilesParams(
            inclusion_list=True, uv_tiles=[uv_tile])
        self.layer.set_geometry_mask(params)

        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskUVTilesParams)
        self.assertTrue(result.inclusion_list)
        self.assertEqual(set(result.uv_tiles), {uv_tile})

    def test_set_geometry_mask_uvtile_exclusion(self):
        """Set geometry mask to UVTile mode with exclusion list."""
        uv_tile = self.textureset.uv_tile(0, 0)
        params = layerstack.GeometryMaskUVTilesParams(
            inclusion_list=False, uv_tiles=[uv_tile])
        self.layer.set_geometry_mask(params)

        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskUVTilesParams)
        self.assertFalse(result.inclusion_list)
        self.assertEqual(set(result.uv_tiles), {uv_tile})

    def test_set_geometry_mask_uvtile_invalid_raises(self):
        """set_geometry_mask with non-existing UV tiles raises ValueError."""
        invalid_uv_tile = self.textureset.uv_tile(u_coord=3, v_coord=3)
        params = layerstack.GeometryMaskUVTilesParams(
            inclusion_list=True, uv_tiles=[invalid_uv_tile])
        self.assertRaises(ValueError, self.layer.set_geometry_mask, params)

    def test_set_geometry_mask_mesh_invalid_raises(self):
        """set_geometry_mask with non-existing mesh names raises ValueError."""
        params = layerstack.GeometryMaskMeshParams(
            inclusion_list=True, meshes=["non-existing-mesh"])
        self.assertRaises(ValueError, self.layer.set_geometry_mask, params)

    def test_get_enabled_meshes_inclusion(self):
        """Checks if we are coherent with the old API in meshes inclusion"""
        enabled = ["Cube1", "Cube3"]
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskMeshParams(inclusion_list=True, meshes=enabled))
        self.assertEqual(
            set(self.layer.get_geometry_mask_enabled_meshes()), set(enabled))

    def test_get_enabled_meshes_exclusion(self):
        """Checks if we are coherent with the old API in meshes exclusion."""
        excluded = ["Cube1"]
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskMeshParams(inclusion_list=False, meshes=excluded))
        result = set(self.layer.get_geometry_mask_enabled_meshes())
        self.assertNotIn("Cube1", result)
        # All other meshes should be present
        all_meshes = set(self.textureset.all_mesh_names())
        self.assertEqual(result, all_meshes - {"Cube1"})

    def test_get_enabled_uvtiles_inclusion(self):
        """Checks if we are coherent with the old API in uvtiles inclusion"""
        uv_tile = self.textureset.uv_tile(0, 0)
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskUVTilesParams(inclusion_list=True, uv_tiles=[uv_tile]))
        self.assertEqual(
            set(self.layer.get_geometry_mask_enabled_uv_tiles()), {uv_tile})

    def test_get_enabled_uvtiles_exclusion(self):
        """Checks if we are coherent with the old API in uvtiles exclusion"""
        uv_tile = self.textureset.uv_tile(0, 0)
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskUVTilesParams(inclusion_list=False, uv_tiles=[uv_tile]))
        result = set(self.layer.get_geometry_mask_enabled_uv_tiles())
        self.assertNotIn(uv_tile, result)
        all_tiles = set(self.textureset.all_uv_tiles())
        self.assertEqual(result, all_tiles - {uv_tile})

    def test_switch_mesh_to_uvtile(self):
        """Switching from Mesh to UVTile clears mesh data in the result."""
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskMeshParams(inclusion_list=True, meshes=["Cube1"]))
        self.assertIsInstance(self.layer.get_geometry_mask(), layerstack.GeometryMaskMeshParams)

        uv_tile = self.textureset.uv_tile(0, 0)
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskUVTilesParams(inclusion_list=True, uv_tiles=[uv_tile]))
        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskUVTilesParams)
        self.assertEqual(set(result.uv_tiles), {uv_tile})

    def test_switch_uvtile_to_mesh(self):
        """Switching from UVTile to Mesh clears uv_tile data in the result."""
        uv_tile = self.textureset.uv_tile(0, 0)
        self.layer.set_geometry_mask(
            layerstack.GeometryMaskUVTilesParams(inclusion_list=True, uv_tiles=[uv_tile]))
        self.assertIsInstance(self.layer.get_geometry_mask(), layerstack.GeometryMaskUVTilesParams)

        self.layer.set_geometry_mask(
            layerstack.GeometryMaskMeshParams(inclusion_list=True, meshes=["Cube1"]))
        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskMeshParams)
        self.assertEqual(set(result.meshes), {"Cube1"})

    def test_deprecated_api(self):
        """Test deprecated geometry mask API."""
        uvtile = layerstack.GeometryMaskType.UVTile
        enabled_uvtiles = self.textureset.all_uv_tiles()
        enabled_meshes = self.textureset.all_mesh_names()

        self.assertEqual(self.layer.get_geometry_mask_type(), uvtile)
        self.assertEqual(set(self.layer.get_geometry_mask_enabled_uv_tiles()), set(enabled_uvtiles))
        self.assertEqual(set(self.layer.get_geometry_mask_enabled_meshes()), set(enabled_meshes))

        non_existing_uvtiles = [self.textureset.uv_tile(u_coord=3, v_coord=3)]
        self.assertRaises(ValueError, self.layer.set_geometry_mask_enabled_uv_tiles,
                          non_existing_uvtiles)

        enabled_uvtiles = [self.textureset.uv_tile(0, 0)]
        self.layer.set_geometry_mask_enabled_uv_tiles(enabled_uvtiles)
        self.assertEqual(set(self.layer.get_geometry_mask_enabled_uv_tiles()), set(enabled_uvtiles))

        mesh = layerstack.GeometryMaskType.Mesh
        self.layer.set_geometry_mask_type(mesh)
        self.assertEqual(self.layer.get_geometry_mask_type(), mesh)

        non_existing_meshes = ["non-existing-mesh"]
        self.assertRaises(ValueError, self.layer.set_geometry_mask_enabled_meshes,
                          non_existing_meshes)

        enabled_meshes = ["Cube1", "Cube3"]
        self.layer.set_geometry_mask_enabled_meshes(enabled_meshes)
        self.assertEqual(set(self.layer.get_geometry_mask_enabled_meshes()), set(enabled_meshes))

class TestGeometryMaskCrossTextureSet(unittest.TestCase):
    """Test geometry mask accepts mesh names from other texture sets in the project."""

    def test_set_geometry_mask_with_mesh_from_other_texture_set(self):
        """set_geometry_mask accepts a mesh name that belongs to another texture set."""
        project.create(mesh_file_path=resources.test_2_ts_mesh_path())
        with resources.wait_project_ready():
            ts0 = textureset.all_texture_sets()[0]
            ts1 = textureset.all_texture_sets()[1]
            layer = layerstack.get_root_layer_nodes(ts0.all_stacks()[0])[0]
            foreign_mesh = ts1.all_mesh_names()[0]

            params = layerstack.GeometryMaskMeshParams(
                inclusion_list=True, meshes=[foreign_mesh])
            layer.set_geometry_mask(params)

            result = layer.get_geometry_mask()
            self.assertIsInstance(result, layerstack.GeometryMaskMeshParams)
            self.assertIn(foreign_mesh, result.meshes)


class TestGeometryMaskNonUVTileProject(unittest.TestCase):
    """Test geometry mask on a project without the UV Tile workflow."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.textureset = cls.stack.material()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_set_geometry_mask_mesh_works(self):
        """Mesh geometry mask is allowed on non-UVTile projects."""
        all_meshes = self.textureset.all_mesh_names()
        if not all_meshes:
            self.skipTest("No meshes in default project")
        params = layerstack.GeometryMaskMeshParams(
            inclusion_list=True, meshes=all_meshes)
        self.layer.set_geometry_mask(params)

        result = self.layer.get_geometry_mask()
        self.assertIsInstance(result, layerstack.GeometryMaskMeshParams)

    def test_set_geometry_mask_uvtile_raises_on_non_uvtile_project(self):
        """UVTile geometry mask is rejected on non-UVTile projects."""
        params = layerstack.GeometryMaskUVTilesParams(
            inclusion_list=True, uv_tiles=[])
        self.assertRaises(ValueError, self.layer.set_geometry_mask, params)
