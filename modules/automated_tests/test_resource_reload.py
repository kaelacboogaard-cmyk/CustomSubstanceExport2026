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

"""Test reload_modified_resources_async (resource module)."""

import os
import tempfile
import time
import typing
import unittest

import substance_painter as sp
import _substance_painter as _sp
from pathlib import Path

from . import resources as test_resources
from . import resource_utils

BAKING_TIMEOUT = 10  # in debug baking can timeout resulting in an assert in paintbusyeventaggregator


def _shelf_path(shelf: sp.resource.Shelf, usage: sp.resource.Usage):
    if usage == sp.resource.Usage.TEXTURE:
        return Path(shelf.path()) / "textures"
    elif usage == sp.resource.Usage.BASE_MATERIAL:
        return Path(shelf.path()) / "materials"
    else:
        raise ValueError(f"Unsupported usage {usage}")


def _resolve_resource_id(res: sp.resource.Resource) -> sp.resource.ResourceID:
    return res.parent().identifier() if res.parent() else res.identifier()


class TempShelf:

    def __init__(self, test_case: unittest.TestCase):
        self.shelf = None
        self.tempdir = None
        self.test_case = test_case

    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(self.temp_dir.name)
        shelf_name = temp_path.name
        shelf_dir = temp_path.as_posix()
        _sp.resource.add_shelf(shelf_name, shelf_dir, False)
        self.shelf = sp.resource.Shelf(shelf_name)
        self.test_case.assertTrue(self.shelf.can_import_resources())
        self.test_case.assertTrue(_shelf_path(self.shelf, sp.resource.Usage.TEXTURE).exists())
        return self.shelf

    def __exit__(self, exc_type, exc_value, traceback):
        sp.resource.Shelves.remove(self.shelf.name())
        self.temp_dir.cleanup()


def reload_shelf(shelf: sp.resource.Shelf):
    """Remove and add the shelf to simulate the behavior of  the shelf while closing and reopening the application"""
    name = shelf.name()
    path = shelf.path()
    sp.resource.Shelves.remove(name)
    sp.resource.Shelves.add(name, path)
    refresh_shelf(shelf)


def refresh_shelf(shelf: sp.resource.Shelf):
    """Refresh the content of the shelf (crawling)"""

    def run_refresh():
        shelf.refresh()

    start_time = time.time()

    while True:
        events = test_resources.fiber_execute_and_wait_for_event(run_refresh,
                                                                 sp.event.ShelfCrawlingEnded, 2)
        for event in events:
            if event.shelf_name == shelf.name():
                return
        if (time.time() - start_time > 2):
            raise RuntimeError("Time's up!")


class TestTempShelf(unittest.TestCase):

    def test_temp_shelf_works(self):
        """Test temp shelves are usable."""
        shelf_path: Path = None
        shelf_name: str = None
        with TempShelf(self) as shelf:
            shelf_path = Path(shelf.path())
            shelf_name = shelf.name()
            resource_path = Path(test_resources.auto_update_resources_path()) / 'image_v1.png'
            resource = shelf.import_resource(str(resource_path), sp.resource.Usage.TEXTURE)
            resources = shelf.resources()
            self.assertEqual(len(resources), 1)
            self.assertEqual(resources[0].identifier(), resource.identifier())
            self.assertEqual(resource.identifier().name, resource_path.stem)
            self.assertEqual(resource.location(), sp.resource.ResourceLocation.SHELF)
            self.assertEqual(resource.usages(), [sp.resource.Usage.TEXTURE])
            self.assertEqual(resource.type(), sp.resource.Type.IMAGE)
        self.assertFalse(shelf_path.exists())
        self.assertFalse(sp.resource.Shelves.exists(shelf_name))


class TestResourcesReload(unittest.TestCase, resource_utils.ResourceTestUtils):
    """Test Resources Reload functionnalities."""

    def setUp(self):
        self.test_resources_path = Path(test_resources.auto_update_resources_path())
        _sp.resource.set_auto_reload_resources(False)
        _sp.resource.set_auto_update_project(False)
        _sp.resource.clear_session()

    def tearDown(self):
        _sp.resource.clear_session()

    def launch_reload(self,
                      filter: sp.resource.ReloadResourcesFilter,
                      expected_reloads: int = 1,
                      expected_errors: int = 0) -> sp.event.ReloadResourcesEnded:

        def run_reload():
            result = sp.resource.reload_modified_resources_async(filter)
            self.assertTrue(result)

        events = test_resources.fiber_execute_and_wait_for_events(
            run_reload, [sp.event.ReloadResourcesStarted, sp.event.ReloadResourcesEnded], 2)
        self.assertEqual(len(events), 2)
        self.assertTrue(sp.event.ReloadResourcesStarted in events.keys())
        self.assertEqual(len(events[sp.event.ReloadResourcesStarted]), 1)
        event_started = events[sp.event.ReloadResourcesStarted][0]
        self.assertEqual(event_started.filter, filter)

        self.assertTrue(sp.event.ReloadResourcesEnded in events.keys())
        self.assertEqual(len(events[sp.event.ReloadResourcesEnded]), 1)
        event_ended = events[sp.event.ReloadResourcesEnded][0]
        self.assertEqual(event_ended.filter, filter)

        return event_ended

    def reload_one_res(self, filter: sp.resource.ReloadResourcesFilter,
                       old_res_id: sp.resource.ResourceID) -> sp.resource.ResourceID:
        """Launches reload process and assert that the resource was properly reloaded"""
        event = self.launch_reload(filter)
        self.assertEqual(len(event.reloaded_resources), 1)
        self.assertEqual(len(event.resource_errors), 0)
        reloaded_res_evt = event.reloaded_resources[0]
        self.assertEqual(reloaded_res_evt.old_resource_id, old_res_id)
        self.assertUpdatedResource(reloaded_res_evt.new_resource_id, old_res_id)
        return reloaded_res_evt.new_resource_id

    def gather_one_res(self, resources: typing.List[sp.resource.ResourceID],
                       reloaded_res_id: sp.resource.ResourceID) -> sp.resource.ResourceID:
        """Check the content of the new resources list, ensure it contains only the reloaded resource"""
        self.assertEqual(len(resources), 1)
        res = resources[0]
        self.assertEqual(res, reloaded_res_id)
        return res

    def helper_reload_one_res(self, asset_filepath: typing.List[Path],
                              asset_v1_path: typing.List[Path], asset_v2_path: typing.List[Path],
                              import_method: typing.Callable[[], sp.resource.ResourceID],
                              get_filter_method: typing.Callable[[sp.resource.ResourceID],
                                                                 sp.resource.ReloadResourcesFilter],
                              gather_method: typing.Callable[[],
                                                             typing.List[sp.resource.ResourceID]]):
        """Execute all tests step to reload a specific asset"""
        test_resources.copy_update_list(asset_v1_path, asset_filepath)
        res_v1 = import_method()
        test_resources.copy_update_list(asset_v2_path, asset_filepath)
        res_v2 = self.reload_one_res(get_filter_method(res_v1), res_v1)
        self.gather_one_res(gather_method(), res_v2)
        test_resources.copy_update_list(asset_v1_path, asset_filepath)
        res_v1_v2 = self.reload_one_res(get_filter_method(res_v2), res_v2)
        self.assertEqual(res_v1_v2, res_v1)
        self.gather_one_res(gather_method(), res_v1_v2)

    def helper_reload_res_in_shelf_import(self, res_file_name: typing.List[str],
                                          res_v1_path: typing.List[Path],
                                          res_v2_path: typing.List[Path], usage: sp.resource.Usage):
        """Test manual reload of an asset that was imported in a shelf."""
        with TempShelf(self) as shelf:
            with tempfile.TemporaryDirectory() as temp_res_dir:
                self.helper_reload_one_res(
                    asset_filepath=[Path(temp_res_dir) / r for r in res_file_name],
                    asset_v1_path=res_v1_path,
                    asset_v2_path=res_v2_path,
                    import_method=lambda: shelf.import_resource(
                        str(Path(temp_res_dir) / res_file_name[0]), usage).identifier(),
                    get_filter_method=lambda _res: sp.resource.ShelvesListFilter([shelf]),
                    gather_method=lambda: [_resolve_resource_id(res) for res in shelf.resources()])

    def helper_reload_res_in_shelf_folder(self, res_file_name: typing.List[str],
                                          res_v1_path: typing.List[Path],
                                          res_v2_path: typing.List[Path], usage: sp.resource.Usage):
        """Test manual reload of an asset that was manually put in a shelf."""
        with TempShelf(self) as shelf:

            def import_method() -> sp.resource.ResourceID:
                refresh_shelf(shelf)
                resources_before = shelf.resources()
                self.assertEqual(len(resources_before), 1)
                return _resolve_resource_id(resources_before[0])

            self.helper_reload_one_res(
                asset_filepath=[_shelf_path(shelf, usage) / r for r in res_file_name],
                asset_v1_path=res_v1_path,
                asset_v2_path=res_v2_path,
                import_method=import_method,
                get_filter_method=lambda _res: sp.resource.ShelvesListFilter([shelf]),
                gather_method=lambda: [_resolve_resource_id(res) for res in shelf.resources()])

    def helper_reload_res_in_session(self, res_file_name: typing.List[str],
                                     res_v1_path: typing.List[Path], res_v2_path: typing.List[Path],
                                     usage: sp.resource.Usage):
        """Test manual reload of an asset that was imported in the session."""
        with tempfile.TemporaryDirectory() as temp_res_dir:
            self.helper_reload_one_res(
                asset_filepath=[Path(temp_res_dir) / r for r in res_file_name],
                asset_v1_path=res_v1_path,
                asset_v2_path=res_v2_path,
                import_method=lambda: sp.resource.import_session_resource(
                    str(Path(temp_res_dir) / res_file_name[0]), usage).identifier(),
                get_filter_method=lambda res: sp.resource.ResourcesListFilter([res]),
                gather_method=lambda:
                [_resolve_resource_id(res) for res in sp.resource.search("s:session=")])

    def helper_reload_res_in_project(self, res_file_name: typing.List[str],
                                     res_v1_path: typing.List[Path], res_v2_path: typing.List[Path],
                                     usage: sp.resource.Usage):
        """Test manual reload of an image that was imported in a project."""

        with test_resources.new_default_project():
            initial_resources = [
                _resolve_resource_id(res) for res in sp.resource.search("s:project=")
            ]

            def get_new_project_resources():
                return list(
                    set([_resolve_resource_id(res)
                         for res in sp.resource.search("s:project=")]) - set(initial_resources))

            with tempfile.TemporaryDirectory() as temp_res_dir:
                self.helper_reload_one_res(
                    asset_filepath=[Path(temp_res_dir) / r for r in res_file_name],
                    asset_v1_path=res_v1_path,
                    asset_v2_path=res_v2_path,
                    import_method=lambda: sp.resource.import_project_resource(
                        str(Path(temp_res_dir) / res_file_name[0]), usage).identifier(),
                    get_filter_method=lambda res: sp.resource.ResourcesListFilter([res]),
                    gather_method=get_new_project_resources)


class TestResourcesReloadMixin:

    def test_shelf_import_no_reload(self):
        with TempShelf(self) as shelf:
            resource_path = Path(self.assets_v1[0])
            resource = shelf.import_resource(str(resource_path), self.usage)

            reloaded, errors = self.reload_resources([resource.identifier()])
            self.assertEqual(len(reloaded), 0)
            self.assertEqual(len(errors), 0)

            resource_name = resource.gui_name()
            if resource.children():
                resource_name = resource.children()[0].gui_name()
            reload_shelf(shelf)
            # The resource needs to be searched again because the version has changed
            # this is a bug: the resource should be re-imported after the copy in the shelf folder
            # to have a consistent version (when the resource is imported the version is computed
            # from the original file)
            resources = shelf.resources()
            for res in resources:
                print(res.identifier())
            resource = shelf.resources(f"{resource_name}")[0]

            reloaded, errors = self.reload_resources([resource.identifier()])
            self.assertEqual(len(reloaded), 0)
            self.assertEqual(len(errors), 0)


class TestResourceImage(TestResourcesReload, TestResourcesReloadMixin):

    def setUp(self):
        super().setUp()
        self.asset_filename = ['image.png']
        self.assets_v1 = [self.test_resources_path / 'image_v1.png']
        self.assets_v2 = [self.test_resources_path / 'image_v2.png']
        self.usage = sp.resource.Usage.TEXTURE

    def tearDown(self):
        return super().tearDown()

    def test_shelf_import(self):
        self.helper_reload_res_in_shelf_import(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_folder(self):
        self.helper_reload_res_in_shelf_folder(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_session(self):
        self.helper_reload_res_in_session(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)

    def test_shelf_project(self):
        self.helper_reload_res_in_project(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)


class TestResourceImageSequence(TestResourcesReload):

    def setUp(self):
        super().setUp()
        self.asset_filename = ['image_sequence_1001.png', 'image_sequence_1002.png']
        self.assets_v1 = [
            self.test_resources_path / 'image_sequence_v1_1001.png',
            self.test_resources_path / 'image_sequence_v1_1002.png'
        ]
        self.assets_v2 = [
            self.test_resources_path / 'image_sequence_v2_1001.png',
            self.test_resources_path / 'image_sequence_v2_1002.png'
        ]
        self.usage = sp.resource.Usage.TEXTURE

    def tearDown(self):
        return super().tearDown()

    def test_shelf_import(self):
        self.helper_reload_res_in_shelf_import(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_folder(self):
        self.helper_reload_res_in_shelf_folder(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_session(self):
        self.helper_reload_res_in_session(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)

    def test_shelf_project(self):
        self.helper_reload_res_in_project(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)

    def test_import_1002(self):
        """Test that the reload works when the sequence is imported using the second image."""
        with tempfile.TemporaryDirectory() as temp_res_dir:
            dst = [Path(temp_res_dir) / r for r in self.asset_filename]
            test_resources.copy_update_list(self.assets_v1, dst)
            res = sp.resource.import_session_resource(
                str(Path(temp_res_dir) / self.asset_filename[1]), self.usage).identifier()

            test_resources.copy_update_list(self.assets_v2, dst)
            self.reload_one_res(sp.resource.ResourcesListFilter([res]), res)

    def test_reload_1001_missing(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            dst = [Path(temp_res_dir) / r for r in self.asset_filename]
            test_resources.copy_update_list(self.assets_v1, dst)
            res = sp.resource.import_session_resource(
                str(Path(temp_res_dir) / self.asset_filename[0]), self.usage).identifier()

            test_resources.copy_update(self.assets_v2[1], dst[1])
            os.remove(str(dst[0]))

            self.reload_one_res(sp.resource.ResourcesListFilter([res]), res)

    def test_reload_1002_missing(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            dst = [Path(temp_res_dir) / r for r in self.asset_filename]
            test_resources.copy_update_list(self.assets_v1, dst)
            res = sp.resource.import_session_resource(
                str(Path(temp_res_dir) / self.asset_filename[0]), self.usage).identifier()

            test_resources.copy_update(self.assets_v2[0], dst[0])
            os.remove(str(dst[1]))

            self.reload_one_res(sp.resource.ResourcesListFilter([res]), res)

    def test_reload_session_image_added(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            dst = [Path(temp_res_dir) / r for r in self.asset_filename]
            test_resources.copy_update_list(self.assets_v1, dst)
            res = sp.resource.import_session_resource(
                str(Path(temp_res_dir) / self.asset_filename[0]), self.usage).identifier()

            test_resources.copy_update(Path(test_resources.get_resource_path("test_image.png")),
                                       Path(temp_res_dir) / 'image_sequence_1010.png')
            self.reload_one_res(sp.resource.ResourcesListFilter([res]), res)

    def test_reload_shelf_image_added(self):
        with TempShelf(self) as shelf:
            with tempfile.TemporaryDirectory() as temp_res_dir:
                dst = [Path(temp_res_dir) / r for r in self.asset_filename]
                test_resources.copy_update_list(self.assets_v1, dst)
                resource = shelf.import_resource(str(Path(temp_res_dir) / self.asset_filename[0]),
                                                 self.usage).identifier()

                reloaded, errors = self.reload_resources([resource])
                self.assert_no_reload(reloaded, errors)

                reload_shelf(shelf)
                test_resources.copy_update(Path(test_resources.get_resource_path("test_image.png")),
                                           Path(temp_res_dir) / 'image_sequence_1010.png')
                # The resource needs to be searched again because the version has changed
                # this is a bug: the resource should be re-imported after the copy in the shelf folder
                # to have a consistent version (when the resource is imported the version is computed
                # from the original file)
                resource = shelf.resources(f"n:image_sequence")[0].identifier()

                reloaded, errors = self.reload_resources([resource])
                self.assertEqual(len(reloaded), 1)
                self.assertEqual(reloaded[0].old_resource_id, resource)
                self.assertUpdatedResource(reloaded[0].new_resource_id, resource)
                self.assertEqual(len(errors), 0)

    def test_reload_project_image_added(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            project_settings = sp.project.Settings(
                project_workflow=sp.project.ProjectWorkflow.UVTile)
            sp.project.create(mesh_file_path=test_resources.test_uv_tile_mesh_path(),
                              settings=project_settings)
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
            dst = [Path(temp_res_dir) / r for r in self.asset_filename]
            test_resources.copy_update_list(self.assets_v1, dst)
            resource = sp.resource.import_project_resource(
                str(Path(temp_res_dir) / self.asset_filename[0]), self.usage).identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

            # Save and close the project
            save_path = os.path.join(temp_res_dir, 'uv_project.spp')
            sp.project.save_as(save_path)
            _sp.fiber.run_from_main(sp.project.close)

            test_resources.copy_update(Path(test_resources.get_resource_path("test_image.png")),
                                       Path(temp_res_dir) / 'image_sequence_1010.png')

            # Open the saved project
            sp.project.open(save_path)
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

            resource = sp.resource.search("n:image_sequence s:project")[0].identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assertEqual(len(reloaded), 1)
            self.assertEqual(reloaded[0].old_resource_id, resource)
            self.assertUpdatedResource(reloaded[0].new_resource_id, resource)
            self.assertEqual(len(errors), 0)

            _sp.fiber.run_from_main(sp.project.close)

    def test_reload_sequence_with_partial_baking(self):
        with test_resources.new_uv_tiles_project():
            with tempfile.TemporaryDirectory() as temp_res_dir:
                images = [
                    '4udims_position.1001.png', '4udims_position.1002.png',
                    '4udims_position.1011.png', '4udims_position.1012.png'
                ]
                src = [
                    Path(test_resources.get_resource_path('udims_sequences')) / i for i in images
                ]
                dst = [Path(temp_res_dir) / i for i in images]
                test_resources.copy_update_list(src, dst)
                resource_id = sp.resource.import_project_resource(str(dst[0]),
                                                                  self.usage).identifier()
                texture_set = sp.textureset.get_active_stack().material()
                texture_set.set_mesh_map_resource(sp.textureset.MeshMapUsage.WorldSpaceNormal,
                                                  resource_id)

                # Bake only only the tile 1001
                def bake_world_space_normal(texture_set: sp.textureset.TextureSet):
                    params = sp.baking.BakingParameters.from_texture_set(texture_set)
                    params.set_enabled_bakers([sp.textureset.MeshMapUsage.WorldSpaceNormal])
                    uv_1001 = texture_set.all_uv_tiles()[0]
                    params.set_enabled_uv_tiles([uv_1001])
                    sp.baking.bake_async(texture_set)

                test_resources.fiber_execute_and_wait_for_events(
                    lambda: bake_world_space_normal(texture_set), [sp.event.BakingProcessEnded],
                    BAKING_TIMEOUT)

                new_resource_id = texture_set.get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.WorldSpaceNormal)
                self.assertNotEqual(resource_id, new_resource_id)

                reloaded, errors = self.reload_resources([new_resource_id])
                self.assert_no_reload(reloaded, errors)

                # Update the file of the tile 1002
                test_resources.copy_update(
                    Path(
                        test_resources.get_resource_path(
                            'udims_sequences/4udims_position_2.1002.png')), dst[1])

                reloaded, errors = self.reload_resources([new_resource_id])
                self.assert_no_reload(reloaded, errors)


class TestResourceSubstance(TestResourcesReload, TestResourcesReloadMixin):

    def setUp(self):
        super().setUp()
        self.asset_filename = ['substance.sbsar']
        self.assets_v1 = [self.test_resources_path / 'substance_v1.sbsar']
        self.assets_v2 = [self.test_resources_path / 'substance_v2.sbsar']
        self.usage = sp.resource.Usage.BASE_MATERIAL

    def tearDown(self):
        return super().tearDown()

    def test_shelf_import(self):
        self.helper_reload_res_in_shelf_import(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_folder(self):
        self.helper_reload_res_in_shelf_folder(self.asset_filename, self.assets_v1, self.assets_v2,
                                               self.usage)

    def test_shelf_session(self):
        self.helper_reload_res_in_session(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)

    def test_shelf_project(self):
        self.helper_reload_res_in_project(self.asset_filename, self.assets_v1, self.assets_v2,
                                          self.usage)

    def test_reload_substance_used_in_project(self):
        """Test that a substance package is correctly reloaded when one of its graphs is used in a project."""
        with tempfile.TemporaryDirectory() as temp_res_dir:
            with test_resources.create_project(test_resources.get_resource_path('cubes_1_ts.fbx')):
                sbs_path = Path(temp_res_dir) / 'substance.sbsar'
                # Import a substance package (v1) in the project
                test_resources.copy_update(
                    Path(test_resources.auto_update_resources_path()) / 'substance_v1.sbsar',
                    sbs_path)
                substance_v1 = sp.resource.import_project_resource(str(sbs_path),
                                                                   sp.resource.Usage.BASE_MATERIAL)

                # Use the substance (children) in a fill layer
                stack = sp.textureset.get_active_stack()
                position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
                fill_layer = sp.layerstack.insert_fill(position_stack_top)
                fill_layer.set_material_source(substance_v1.children()[0].identifier())

                # Update the substance package (v2)
                test_resources.copy_update(
                    Path(test_resources.auto_update_resources_path()) / 'substance_v2.sbsar',
                    sbs_path)

                events = test_resources.fiber_execute_and_wait_for_events(
                    lambda: sp.resource.reload_modified_resources_async(
                        sp.resource.ResourcesUsedByProjectFilter()),
                    [sp.event.ReloadResourcesStarted, sp.event.ReloadResourcesEnded], 2)

                self.assertEqual(len(events[sp.event.ReloadResourcesEnded]), 1)
                event = events[sp.event.ReloadResourcesEnded][0]
                self.assertEqual(len(event.reloaded_resources), 1)
                reloaded_res = event.reloaded_resources[0]
                self.assertEqual(reloaded_res.old_resource_id, substance_v1.identifier())
                self.assertUpdatedResource(reloaded_res.new_resource_id, substance_v1.identifier())
                self.assertEqual(len(event.resource_errors), 0)

    def test_reload_substance_with_list_filter(self):
        """Test that a substance package is correctly reloaded when one of its graphs is in the ResourceListFilter."""
        with tempfile.TemporaryDirectory() as temp_res_dir:
            sbs_path = Path(temp_res_dir) / 'substance.sbsar'
            # Import a substance package (v1) in the project
            test_resources.copy_update(
                Path(test_resources.auto_update_resources_path()) / 'substance_v1.sbsar', sbs_path)
            substance_v1 = sp.resource.import_session_resource(str(sbs_path),
                                                               sp.resource.Usage.BASE_MATERIAL)

            # Update the substance package (v2)
            test_resources.copy_update(
                Path(test_resources.auto_update_resources_path()) / 'substance_v2.sbsar', sbs_path)

            events = test_resources.fiber_execute_and_wait_for_events(
                lambda: sp.resource.reload_modified_resources_async(
                    sp.resource.ResourcesListFilter([substance_v1.children()[0].identifier()])),
                [sp.event.ReloadResourcesStarted, sp.event.ReloadResourcesEnded], 2)

            self.assertEqual(len(events[sp.event.ReloadResourcesEnded]), 1)
            event = events[sp.event.ReloadResourcesEnded][0]
            self.assertEqual(len(event.reloaded_resources), 1)
            reloaded_res = event.reloaded_resources[0]
            self.assertEqual(reloaded_res.old_resource_id, substance_v1.identifier())
            self.assertUpdatedResource(reloaded_res.new_resource_id, substance_v1.identifier())
            self.assertEqual(len(event.resource_errors), 0)


class TestResourceReloadGeneric(unittest.TestCase, resource_utils.ResourceTestUtils):

    def setUp(self):
        _sp.resource.set_auto_reload_resources(False)
        _sp.resource.set_auto_update_project(False)

    def test_empty_reload(self):
        reloaded, errors = self.reload_resources([])
        self.assert_no_reload(reloaded, errors)

    def test_shelf_import_no_reload(self):
        with TempShelf(self) as shelf:
            resource_path = Path(test_resources.auto_update_resources_path()) / 'image_v1.png'
            resource = shelf.import_resource(str(resource_path),
                                             sp.resource.Usage.TEXTURE).identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

            reload_shelf(shelf)
            # The resource needs to be searched again because the version has changed
            # this is a bug: the resource should be re-imported after the copy in the shelf folder
            # to have a consistent version (when the resource is imported the version is computed
            # from the original file)
            resource = shelf.resources(f"n:image_v1")[0].identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

    def test_shelf_import_reload(self):
        with TempShelf(self) as shelf:
            with tempfile.TemporaryDirectory() as temp_res_dir:
                resource_path = Path(temp_res_dir) / 'image.png'
                test_resources.copy_update(
                    Path(test_resources.auto_update_resources_path()) / 'image_v1.png',
                    resource_path)
                resource = shelf.import_resource(str(resource_path),
                                                 sp.resource.Usage.TEXTURE).identifier()

                reloaded, errors = self.reload_resources([resource])
                self.assert_no_reload(reloaded, errors)

                shelf_name = shelf.name()
                shelf_dir = shelf.path()
                sp.resource.Shelves.remove(shelf.name())
                test_resources.copy_update(
                    Path(test_resources.auto_update_resources_path()) / 'image_v2.png',
                    resource_path)
                sp.resource.Shelves.add(shelf_name, shelf_dir)
                refresh_shelf(shelf)
                # The resource needs to be searched again because the version has changed
                # this is a bug: the resource should be re-imported after the copy in the shelf folder
                # to have a consistent version (when the resource is imported the version is computed
                # from the original file)
                resource = shelf.resources(f"n:image")[0].identifier()

                reloaded, errors = self.reload_resources([resource])
                self.assertEqual(len(reloaded), 1)
                self.assertEqual(reloaded[0].old_resource_id, resource)
                self.assertUpdatedResource(reloaded[0].new_resource_id, resource)
                self.assertEqual(len(errors), 0)

    def test_project_import_no_reload(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            _sp.project.create_default_project()
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
            resource_path = Path(test_resources.auto_update_resources_path()) / 'image_v1.png'
            resource = sp.resource.import_project_resource(str(resource_path),
                                                           sp.resource.Usage.TEXTURE).identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

            # Save and close the project
            save_path = os.path.join(temp_res_dir, 'project.spp')
            sp.project.save_as(save_path)
            _sp.fiber.run_from_main(sp.project.close)

            # Open the saved project
            sp.project.open(save_path)
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

            resource = sp.resource.search("n:image_v1 s:project")[0].identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

            _sp.fiber.run_from_main(sp.project.close)

    def test_project_import_reload(self):
        with tempfile.TemporaryDirectory() as temp_res_dir:
            _sp.project.create_default_project()
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
            resource_path = Path(temp_res_dir) / 'image.png'
            test_resources.copy_update(
                Path(test_resources.auto_update_resources_path()) / 'image_v1.png', resource_path)
            resource = sp.resource.import_project_resource(str(resource_path),
                                                           sp.resource.Usage.TEXTURE).identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assert_no_reload(reloaded, errors)

            # Save and close the project
            save_path = os.path.join(temp_res_dir, 'project.spp')
            sp.project.save_as(save_path)
            _sp.fiber.run_from_main(sp.project.close)

            test_resources.copy_update(
                Path(test_resources.auto_update_resources_path()) / 'image_v2.png', resource_path)

            # Open the saved project
            sp.project.open(save_path)
            test_resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

            resource = sp.resource.search("n:image s:project")[0].identifier()

            reloaded, errors = self.reload_resources([resource])
            self.assertEqual(len(reloaded), 1)
            self.assertEqual(reloaded[0].old_resource_id, resource)
            self.assertUpdatedResource(reloaded[0].new_resource_id, resource)
            self.assertEqual(len(errors), 0)

            _sp.fiber.run_from_main(sp.project.close)

    def test_session_import_no_reload(self):
        resource_path = Path(test_resources.auto_update_resources_path()) / 'image_v1.png'
        resource = sp.resource.import_session_resource(str(resource_path),
                                                       sp.resource.Usage.TEXTURE).identifier()

        reloaded, errors = self.reload_resources([resource])
        self.assert_no_reload(reloaded, errors)

    def test_not_reloadable_assets_dont_raise_errors(self):
        """
        Test that trying to reload mesh maps or resources that don't comes
        the hard drive doesn't raise issues and do nothing.
        """

        with test_resources.new_default_project():
            texture_set = sp.textureset.get_active_stack().material()
            resource_id = texture_set.get_mesh_map_resource(sp.textureset.MeshMapUsage.Position)
            reloaded, errors = self.reload_resources([resource_id])
            self.assert_no_reload(reloaded, errors)

            def bake_position(texture_set):
                params = sp.baking.BakingParameters.from_texture_set(texture_set)
                params.set_enabled_bakers([sp.textureset.MeshMapUsage.Position])
                sp.baking.bake_async(texture_set)

            events = test_resources.fiber_execute_and_wait_for_events(
                lambda: bake_position(texture_set), [sp.event.BakingProcessEnded], BAKING_TIMEOUT)

            new_resource_id = texture_set.get_mesh_map_resource(sp.textureset.MeshMapUsage.Position)
            self.assertNotEqual(resource_id, new_resource_id)

            reloaded, errors = self.reload_resources([new_resource_id])
            self.assert_no_reload(reloaded, errors)


class TestResourceReloadFilters(unittest.TestCase):

    def test_resource_list_no_version(self):
        """Test that proper error is raised when passed a not fully qualified resource id in a ResourceListFilter."""
        with self.assertRaises(ValueError) as exception_context:
            # Build up a random ResourceID with missing version
            filter = sp.resource.ResourcesListFilter(
                [sp.resource.ResourceID(_sp.resource.session_context_name(), "resource_name")])
            sp.resource.reload_modified_resources_async(filter)

        self.assertIsInstance(exception_context.exception.args[0], list)
        self.assertEqual(len(exception_context.exception.args[0]), 1)
