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

"""
Test baking
"""

import unittest
import pathlib
from typing import Dict

from . import resources
from PySide6 import QtGui, QtCore
import shiboken6
import substance_painter as sp
import _substance_painter as _sp


class TestBakingParameters(unittest.TestCase):

    def setUp(self):
        _sp.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
        self.undostack = shiboken6.wrapInstance(_sp.baking.undostack(), QtGui.QUndoStack)
        self.undostack.clear()

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def _assertEqual(self, actual: Dict[str, sp.baking.Property],
                     expected: Dict[str, sp.baking.Property]):
        self.assertEqual(len(actual), len(expected))
        for key, property in actual.items():
            self.assertEqual(property.value(), expected[key].value())

    def test_set_baking_parameters(self):
        texture_set = sp.textureset.all_texture_sets()[0]
        old_baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        old_common_params = old_baking_params.common()
        old_ao_params = old_baking_params.baker(sp.baking.MeshMapUsage.AO)

        new_output_size = (10, 10)
        new_highpoly_mesh = "file:///dummy_path.fbx"
        new_distribution = old_ao_params['Distribution'].enum_value('Cosine')

        sp.baking.BakingParameters.set({
            old_common_params['OutputSize']: new_output_size,
            old_common_params['HipolyMesh']: new_highpoly_mesh,
            old_ao_params['Distribution']: new_distribution
        })

        new_baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        new_common_params = new_baking_params.common()
        new_ao_params = new_baking_params.baker(sp.baking.MeshMapUsage.AO)
        self.assertEqual(new_common_params['OutputSize'].value(), new_output_size)
        self.assertEqual(new_common_params['HipolyMesh'].value(), new_highpoly_mesh)
        self.assertEqual(new_ao_params['Distribution'].value(), new_distribution)
        self.assertEqual(self.undostack.count(), 1)
        self.assertEqual(self.undostack.index(), 1)

        self.undostack.undo()
        restored_baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        restored_common_params = restored_baking_params.common()
        restored_ao_params = new_baking_params.baker(sp.baking.MeshMapUsage.AO)
        self.assertEqual(restored_common_params['OutputSize'].value(),
                         old_common_params['OutputSize'].value())
        self.assertEqual(restored_common_params['HipolyMesh'].value(),
                         old_common_params['HipolyMesh'].value())
        self.assertEqual(restored_ao_params['Distribution'].value(),
                         old_ao_params['Distribution'].value())
        self.assertEqual(self.undostack.count(), 1)
        self.assertEqual(self.undostack.index(), 0)

    def test_set_empty_baking_parameters(self):
        texture_set = sp.textureset.all_texture_sets()[0]
        old_baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        old_common_params = old_baking_params.common()
        old_ao_params = old_baking_params.baker(sp.baking.MeshMapUsage.AO)

        sp.baking.BakingParameters.set({})

        baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        common_params = baking_params.common()
        ao_params = baking_params.baker(sp.baking.MeshMapUsage.AO)
        self._assertEqual(common_params, old_common_params)
        self._assertEqual(ao_params, old_ao_params)
        self.assertEqual(self.undostack.count(), 0)
        self.assertEqual(self.undostack.index(), 0)

class TestBakingWithHighPoly(unittest.TestCase):
    highpoly_file_name = "cube_1_ts_high_no_attributes"
    highpoly_file = None

    def setUp(self):
        sp.project.create(mesh_file_path=resources.test_1_ts_mesh_path())
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        hp_file = resources.get_resource_path(f"{self.highpoly_file_name}.obj")
        self.highpoly_file = pathlib.Path(hp_file).resolve()
        if not self.highpoly_file.exists():
            raise RuntimeError("Could not find the high poly resources")

        texture_set = sp.textureset.all_texture_sets()[0]
        baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        baking_params.set_enabled_bakers([sp.baking.MeshMapUsage.Normal])
        baking_params.set_textureset_enabled(True)
        common_params = baking_params.common()
        sp.baking.BakingParameters.set({
            common_params['LowAsHigh'] : False,
            common_params['HipolyMesh'] : QtCore.QUrl.fromLocalFile(self.highpoly_file).toString(),
        })
        if texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal) is not None:
            raise RuntimeError("Unexpected normal mesh map at test start")

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def test_high_poly_with_no_uv_works(self):
        """
        Check that if baker requirements are not met, Painter does not crash
        """
        texture_set = sp.textureset.all_texture_sets()[0]

        self.assertIsNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))
        resources.fiber_execute_and_wait_for_events(
            sp.baking.bake_selected_textures_async, [sp.event.BakingProcessEnded], 10.0)
        self.assertIsNotNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))

    def test_high_poly_assbin_exists_after_run(self):
        """
        Check that after a bake all loaded resources have an assbin so its faster when we try
        to bake again
        """
        assbin = pathlib.Path(resources.get_resource_path(f"{self.highpoly_file_name}.assbin"))
        if assbin.exists():
            assbin.unlink()

        self.assertFalse(assbin.exists())
        resources.fiber_execute_and_wait_for_events(
            sp.baking.bake_selected_textures_async, [sp.event.BakingProcessEnded], 10.0)
        self.assertTrue(assbin.exists())

    def test_new_highpoly_after_bake(self):
        """
        Check that the baking cache system (or anything else) does not hold a strong ref
        when the CPU cache sees that a file has changed and tries to delete its entry.
        """
        self.assertTrue(self.highpoly_file.exists())
        resources.fiber_execute_and_wait_for_events(
            sp.baking.bake_selected_textures_async, [sp.event.BakingProcessEnded], 10.0)
        texture_set = sp.textureset.all_texture_sets()[0]
        self.assertIsNotNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))
        # modify the highpoly file
        self.highpoly_file.touch()
        # trigger a render to see if another system can still access the new highpoly
        camera = sp.display.Camera.get_default_camera()
        camera.position[0] = camera.position[0] + 100
        # check that we can still bake
        texture_set.set_mesh_map_resource(sp.baking.MeshMapUsage.Normal, None)
        self.assertIsNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))
        resources.fiber_execute_and_wait_for_events(
            sp.baking.bake_selected_textures_async, [sp.event.BakingProcessEnded], 10.0)


class TestBakingReloadMesh(unittest.TestCase):

    def setUp(self):
        sp.project.create(mesh_file_path=resources.test_1_ts_mesh_path())
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        texture_set = sp.textureset.all_texture_sets()[0]
        baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        baking_params.set_enabled_bakers([sp.baking.MeshMapUsage.Normal])
        baking_params.set_textureset_enabled(True)
        common_params = baking_params.common()
        sp.baking.BakingParameters.set({
            common_params['LowAsHigh'] : True,
        })

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def test_bake_after_clean_resources(self):
        _sp.project.clean_unused_resources()
        texture_set = sp.textureset.all_texture_sets()[0]
        self.assertIsNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))
        resources.fiber_execute_and_wait_for_events(
            sp.baking.bake_selected_textures_async, [sp.event.BakingProcessEnded], 10.0)
        self.assertIsNotNone(texture_set.get_mesh_map_resource(sp.baking.MeshMapUsage.Normal))

    def test_parameters_after_reload_mesh(self):
        texture_set = sp.textureset.all_texture_sets()[0]
        baking_params = sp.baking.BakingParameters.from_texture_set(texture_set)
        self.assertEqual(texture_set.name, "MatCube1")

        # make sure we test all these in baking mode to reproduce user scenario
        # (we had some crash when reloading mesh in baking mode)
        sp.ui.switch_to_mode(sp.ui.UIMode.Baking)

        baking_params.set_enabled_bakers([sp.baking.MeshMapUsage.Normal])
        baking_params.set_enabled_uv_tiles([])
        baking_params.set_textureset_enabled(False)
        self.assertEqual(baking_params.get_enabled_bakers(), [sp.baking.MeshMapUsage.Normal])
        self.assertFalse(baking_params.is_textureset_enabled())
        self.assertEqual(baking_params.get_enabled_uv_tiles(), [])

        # reload mesh
        settings = sp.project.MeshReloadingSettings()
        settings.preserve_strokes = False
        status = resources.reload_mesh(resources.test_2_ts_mesh_path(), settings)
        self.assertEqual(status, sp.project.ReloadMeshStatus.SUCCESS)

        # check that the texture set with the same name has the same selection
        for textureset in sp.textureset.all_texture_sets():
            if texture_set.name == "MatCube1":
                self.assertEqual(baking_params.get_enabled_bakers(), [sp.baking.MeshMapUsage.Normal])
                self.assertFalse(baking_params.is_textureset_enabled())
                self.assertEqual(baking_params.get_enabled_uv_tiles(), [])
            else:
                self.assertGreater(len(baking_params.get_enabled_bakers()), 1)
                self.assertTrue(baking_params.is_textureset_enabled())
                self.assertEqual(
                    len(baking_params.get_enabled_uv_tiles()),
                    len(textureset.all_uv_tiles()))


class TestBakingMapCountNonUdim(unittest.TestCase):
    """Test count_selected_materials_maps on a non-UDIM project (2 texture sets)."""

    def setUp(self):
        sp.project.create(mesh_file_path=resources.test_2_ts_mesh_path())
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        all_texture_sets = sp.textureset.all_texture_sets()
        self.assertEqual(len(all_texture_sets), 2, "Expected 2 texture sets")

        self.ts1, self.ts2 = all_texture_sets
        self.params1 = sp.baking.BakingParameters.from_texture_set(self.ts1)
        self.params2 = sp.baking.BakingParameters.from_texture_set(self.ts2)

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def test_single_ts_multiple_bakers(self):
        """1 TS enabled with 3 bakers * 1 tile = 3 maps."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO,
            sp.baking.MeshMapUsage.Curvature
        ])
        self.params2.set_textureset_enabled(False)

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 3, "1 TS * 3 bakers * 1 tile = 3 maps")

    def test_both_ts_different_baker_counts(self):
        """Both TS enabled: (2 bakers) + (1 baker) = 3 maps."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO
        ])
        self.params2.set_textureset_enabled(True)
        self.params2.set_enabled_bakers([sp.baking.MeshMapUsage.Curvature])

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 3, "(ts1: 2 bakers) + (ts2: 1 baker) = 3 maps")

    def test_no_bakers_selected(self):
        """TS enabled but no bakers selected = 0 maps."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([])
        self.params2.set_textureset_enabled(False)

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 0, "No enabled bakers = 0 maps")

    def test_all_ts_disabled(self):
        """Bakers enabled but all TS disabled = 0 maps."""
        self.params1.set_enabled_bakers([sp.baking.MeshMapUsage.Normal])
        self.params1.set_textureset_enabled(False)
        self.params2.set_enabled_bakers([sp.baking.MeshMapUsage.AO])
        self.params2.set_textureset_enabled(False)

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 0, "All texture sets disabled = 0 maps")

    def test_baking_option_no_effect_on_non_udim(self):
        """BakingOption.ForceBakeAllUvTiles has no effect on non-UDIM projects."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO
        ])
        self.params2.set_textureset_enabled(False)

        count_none = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count_none, 2, "With None option: 1 TS * 2 bakers * 1 tile = 2")

        count_force = _sp.baking._test_count_selected_materials_maps_force_all_uv_tiles()
        self.assertEqual(count_force, 2, "With ForceBakeAllUvTiles: still 2 maps (non-UDIM has 1 tile)")

        self.assertEqual(count_none, count_force, "BakingOption should not affect non-UDIM projects")


class TestBakingMapCountUdim(unittest.TestCase):
    """Test count_selected_materials_maps on a UDIM project (4 texture sets, 3 tiles each)."""

    def setUp(self):
        sp.project.create(
            mesh_file_path=resources.test_3_uv_tiles_4_ts_mesh_path(),
            settings=sp.project.Settings(project_workflow=sp.project.ProjectWorkflow.UVTile)
        )
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        all_texture_sets = sp.textureset.all_texture_sets()
        self.assertEqual(len(all_texture_sets), 4, "Expected 4 texture sets")

        self.ts1, self.ts2, self.ts3, self.ts4 = all_texture_sets
        self.params1 = sp.baking.BakingParameters.from_texture_set(self.ts1)
        self.params2 = sp.baking.BakingParameters.from_texture_set(self.ts2)
        self.params3 = sp.baking.BakingParameters.from_texture_set(self.ts3)
        self.params4 = sp.baking.BakingParameters.from_texture_set(self.ts4)

        self.tiles1 = self.ts1.all_uv_tiles()
        self.tiles2 = self.ts2.all_uv_tiles()
        self.tiles3 = self.ts3.all_uv_tiles()
        self.tiles4 = self.ts4.all_uv_tiles()

        for ts, tiles in zip(all_texture_sets, [self.tiles1, self.tiles2, self.tiles3, self.tiles4]):
            self.assertEqual(len(tiles), 3, f"Expected 3 UDIM tiles for {ts.name}")

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def test_different_baker_counts_per_ts(self):
        """Baker selection is isolated per TS: (3*3) + (2*3) + (1*3) + 0 = 18 maps."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO,
            sp.baking.MeshMapUsage.Curvature
        ])

        self.params2.set_textureset_enabled(True)
        self.params2.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.Thickness
        ])

        self.params3.set_textureset_enabled(True)
        self.params3.set_enabled_bakers([sp.baking.MeshMapUsage.AO])

        self.params4.set_textureset_enabled(False)
        self.params4.set_enabled_bakers([sp.baking.MeshMapUsage.Normal])

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 18, "Different bakers per TS should give 18 total maps")


    def test_different_uv_tiles_per_ts(self):
        """UV tile selection is isolated per TS: (3*3) + (2*2) + (1*1) + 0 = 14 maps."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO,
            sp.baking.MeshMapUsage.Curvature
        ])

        self.params2.set_textureset_enabled(True)
        self.params2.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.Thickness
        ])

        self.params3.set_textureset_enabled(True)
        self.params3.set_enabled_bakers([sp.baking.MeshMapUsage.AO])

        self.params4.set_textureset_enabled(False)

        self.params1.set_enabled_uv_tiles(self.tiles1)
        self.params2.set_enabled_uv_tiles(self.tiles2[:2])
        self.params3.set_enabled_uv_tiles([self.tiles3[0]])

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 14, "Different tiles per TS should give 14 total maps")


    def test_zero_bakers_or_tiles_edge_cases(self):
        """Zero bakers or zero tiles produce zero maps: 0 + 0 + (1*1) + 0 = 1 map."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([])

        self.params2.set_textureset_enabled(True)
        self.params2.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.Thickness
        ])
        self.params2.set_enabled_uv_tiles([])

        self.params3.set_textureset_enabled(True)
        self.params3.set_enabled_bakers([sp.baking.MeshMapUsage.AO])
        self.params3.set_enabled_uv_tiles([self.tiles3[0]])

        self.params4.set_textureset_enabled(False)

        count = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count, 1, "Zero bakers/tiles edge cases should give 1 map")


    def test_force_bake_all_uv_tiles_option(self):
        """ForceBakeAllUvTiles ignores tile exclusions: 2 maps with None vs 6 with Force."""
        self.params1.set_textureset_enabled(True)
        self.params1.set_enabled_bakers([
            sp.baking.MeshMapUsage.Normal,
            sp.baking.MeshMapUsage.AO
        ])
        self.params1.set_enabled_uv_tiles([self.tiles1[0]])

        self.params2.set_textureset_enabled(False)
        self.params3.set_textureset_enabled(False)
        self.params4.set_textureset_enabled(False)

        count_none = _sp.baking._test_count_selected_materials_maps()
        self.assertEqual(count_none, 2, "BakingOption.None: respects exclusions = 2 maps")

        count_force = _sp.baking._test_count_selected_materials_maps_force_all_uv_tiles()
        self.assertEqual(count_force, 6, "BakingOption.ForceBakeAllUvTiles: forces all tiles = 6 maps")

        self.assertEqual(count_force - count_none, 4,
                         "Difference should be 2 excluded tiles × 2 bakers = 4 maps")
