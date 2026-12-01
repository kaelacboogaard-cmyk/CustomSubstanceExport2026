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

"""Test resource project update"""

import os
from pathlib import Path
import sys
import tempfile
import unittest

import substance_painter as sp
import _substance_painter as _sp
from . import resources, resource_utils


@unittest.skip("Skipped because these tests timeout")
class TestAutoUpdateProjectResources(unittest.TestCase, resource_utils.ResourceTestUtils):
    """Test use of auto-update in project"""

    def setUp(self):
        _sp.resource.set_auto_reload_resources(False)
        _sp.resource.set_auto_update_project(False)
        _sp.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        self.temp_res_dir = tempfile.TemporaryDirectory()
        # Copy resources to temp dir and import them
        self.resource_1 = self._create_and_import_resource(
            resources.get_resource_path("auto_update/image_1_v1.png"), self.temp_res_dir.name,
            'image_1.png')
        self.resource_2 = self._create_and_import_resource(
            resources.get_resource_path("auto_update/image_2_v1.png"), self.temp_res_dir.name,
            'image_2.png')

        # Assign one resource in project
        self.fill_layer = self._create_fill_layer_from_resource(self.resource_1)

        # Update resources in temp dir
        resources.copy_update(Path(resources.get_resource_path("auto_update/image_1_v2.png")),
                              Path(self.temp_res_dir.name) / 'image_1.png')
        resources.copy_update(Path(resources.get_resource_path("auto_update/image_2_v2.png")),
                              Path(self.temp_res_dir.name) / 'image_2.png')

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)
        self.temp_res_dir.cleanup()
        _sp.resource.set_auto_update_project(False)

    def _create_and_import_resource(self, resource_path, dir_path, resource_name):
        new_path = os.path.join(dir_path, resource_name)
        resources.copy_update(Path(resource_path), Path(new_path))
        return sp.resource.import_project_resource(new_path, sp.resource.Usage.TEXTURE).identifier()

    def _create_fill_layer_from_resource(self, resource_id):
        stack = sp.textureset.get_active_stack()
        position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
        fill_layer = sp.layerstack.insert_fill(position_stack_top)
        fill_layer.set_source(sp.textureset.ChannelType.BaseColor, resource_id)
        return fill_layer

    def test_no_auto_update_no_resource_updated(self):
        """Test no auto-update on project, resource used in project is not updated"""
        self.assertEqual(
            self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
            self.resource_1)
        self.assertEqual(len(sp.resource.list_project_outdated_resources()), 0)

    def test_no_auto_update_project_resource_not_reloaded(self):
        """Test no auto-update on project, resource used in project is not reloaded"""
        new_resources_1 = sp.resource.search(f"n:{self.resource_1.name} s:project")
        self.assertEqual(len(new_resources_1), 1)
        self.assertEqual(new_resources_1[0].identifier(), self.resource_1)

    def test_no_auto_update_resource_not_reloaded(self):
        """Test no auto-update on project, resource not used in project is not reloaded"""
        new_resources_2 = sp.resource.search(f"n:{self.resource_2.name} s:project")
        self.assertEqual(len(new_resources_2), 1)
        self.assertEqual(new_resources_2[0].identifier(), self.resource_2)

    def _enable_auto_update(self):
        sp.ui.show_main_window()  # ensure the focus is on the application
        _sp.resource.set_auto_update_project(True)

    def _expect_auto_update_succeeded(self):
        events = resources.fiber_execute_and_wait_for_event(self._enable_auto_update,
                                                            sp.event._UpdateProjectResourcesEnded,
                                                            2)
        self.assertTrue(_sp.resource.get_auto_update_project())
        self.assertEqual(len(events), 1)

    def test_auto_update_resource_updated(self):
        """Test auto-update on project, new resource is updated in project"""
        self._expect_auto_update_succeeded()
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource.name, self.resource_1.name)
        self.assertEqual(fill_resource.context, self.resource_1.context)
        self.assertNotEqual(fill_resource.version, self.resource_1.version)
        new_resources = sp.resource.search(f"n:{self.resource_1.name} s:project")
        self.assertEqual(len(new_resources), 1)
        self.assertEqual(new_resources[0].identifier(), fill_resource)
        self.assertEqual(len(sp.resource.list_project_outdated_resources()), 0)

    def test_auto_update_project_resource_reloaded(self):
        """Test auto-update on project, resource used in project is reloaded"""
        self._expect_auto_update_succeeded()
        new_resources_1 = sp.resource.search(f"n:{self.resource_1.name} s:project")
        self.assertEqual(len(new_resources_1), 1)
        # Only version should have changed
        self.assertEqual(new_resources_1[0].identifier().name, self.resource_1.name)
        self.assertEqual(new_resources_1[0].identifier().context, self.resource_1.context)
        self.assertNotEqual(new_resources_1[0].identifier().version, self.resource_1.version)

    def test_auto_update_manually_reloaded_resource(self):
        """Test auto-update on project, new resource is updated in project after a manual reload"""

        # Reload resource_1
        reloaded, errors = self.reload_resources([self.resource_1])
        self.assertEqual(len(reloaded), 1)
        self.assertUpdatedResource(self.resource_1, reloaded[0].new_resource_id)
        new_resource_1 = reloaded[0].new_resource_id

        # Enable auto update and check if old resource_1 has been updated
        # with the most recent version
        events = resources.fiber_execute_and_wait_for_event(self._enable_auto_update,
                                                            sp.event._UpdateProjectResourcesEnded,
                                                            2)
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertUpdatedResource(self.resource_1, fill_resource)
        self.assertEqual(fill_resource, new_resource_1)
        self.assertEqual(len(sp.resource.list_project_outdated_resources()), 0)

    def test_auto_update_resource_not_reloaded(self):
        """Test auto-update on project, resource not used in project is not reloaded"""
        self._expect_auto_update_succeeded()
        new_resources_2 = sp.resource.search(f"n:{self.resource_2.name} s:project")
        self.assertEqual(len(new_resources_2), 1)
        self.assertEqual(new_resources_2[0].identifier(), self.resource_2)

    def test_update_resource_from_orphanage(self):
        """Test an orphaned resource is properly updated"""
        # Here we have an opened project with a fill layer on self.resource_1

        # First reload resource_1 with its new content (already copied in the setup method)
        reloaded, errors = self.reload_resources([self.resource_1])
        self.assertEqual(len(reloaded), 1)
        self.assertUpdatedResource(self.resource_1, reloaded[0].new_resource_id)

        # Save and close the project
        save_path = os.path.join(self.temp_res_dir.name, 'project.spp')
        sp.project.save_as(save_path)
        _sp.fiber.run_from_main(sp.project.close)

        # Open the saved project
        sp.project.open(save_path)
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        # Get both the resources used in the project and the one more up to date in the project shelf
        resource_used = [
            resource for resource in sp.resource.list_project_resources()
            if resource.name == 'image_1'
        ][0]
        resource_in_project_shelf = sp.resource.search(f's:project= n:image_1')[0].identifier()
        self.assertUpdatedResource(resource_used, resource_in_project_shelf)

        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource, resource_used)

        # Now override the content of resource_1 on the hard drive
        resources.copy_update(resources.get_resource_path("test_image.png"),
                              Path(self.temp_res_dir.name) / 'image_1.png')

        # Trigger auto update and check the orphaned resource is properly reloaded
        # and updated in the project
        events = resources.fiber_execute_and_wait_for_events(self._enable_auto_update, [
            sp.event.ReloadResourcesStarted, sp.event.ReloadResourcesEnded,
            sp.event._UpdateProjectResourcesEnded
        ], 2)
        self.assertEqual(len(events[sp.event.ReloadResourcesEnded][0].reloaded_resources), 1)
        resource_reloaded = events[
            sp.event.ReloadResourcesEnded][0].reloaded_resources[0].new_resource_id
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id

        self.assertUpdatedResource(resource_reloaded, resource_used)
        self.assertUpdatedResource(resource_reloaded, resource_in_project_shelf)
        self.assertEqual(fill_resource, resource_reloaded)

    def _setup_resource_with_mismatched_parameters(self, resource_name, new_resource_name):
        self.resource_3 = self._create_and_import_resource(
            resources.get_resource_path(resource_name), self.temp_res_dir.name, resource_name)
        self.fill_layer_2 = self._create_fill_layer_from_resource(self.resource_3)

        # Update resource in temp dir
        resources.copy_update(Path(resources.get_resource_path(new_resource_name)),
                              Path(self.temp_res_dir.name) / resource_name)

    @unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
    def test_auto_update_resource_skip_mismatch_parameters_ai_default_artboard(self):
        """Test auto-update on project, only resources without mismatch are updated"""
        self._setup_resource_with_mismatched_parameters(
            "shapes.ai", "auto_update/shapes_first_artboard_and_one_scope_missing.ai")
        old_skip_option = _sp.resource.get_skip_parameters_mismatch()
        _sp.resource.set_skip_parameters_mismatch(True)
        self._expect_auto_update_succeeded()

        # Resource 1 should have been updated in project
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource.name, self.resource_1.name)
        self.assertEqual(fill_resource.context, self.resource_1.context)
        self.assertNotEqual(fill_resource.version, self.resource_1.version)

        # Resource 3 should not have been updated in project
        fill_resource_2 = self.fill_layer_2.get_source(
            sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource_2, self.resource_3)
        # Resource 3 should have been reloaded
        new_resources = sp.resource.search(f"n:{self.resource_3.name} s:project")
        self.assertEqual(len(new_resources), 1)
        new_resource_3 = new_resources[0].identifier()
        self.assertEqual(new_resource_3.name, self.resource_3.name)
        self.assertEqual(new_resource_3.context, self.resource_3.context)
        self.assertNotEqual(new_resource_3.version, self.resource_3.version)

        # Resource 3 still appears as outdated
        outdated_resources = sp.resource.list_project_outdated_resources()
        self.assertEqual(len(outdated_resources), 1)
        self.assertEqual(outdated_resources[self.resource_3], new_resource_3)

        _sp.resource.set_skip_parameters_mismatch(old_skip_option)

    def test_auto_update_resource_skip_mismatch_parameters(self):
        """Test auto-update on project, only resources without mismatch are updated"""
        self._setup_resource_with_mismatched_parameters("shapes.svg",
                                                        "auto_update/shapes_one_scope_missing.svg")
        source = self.fill_layer_2.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.scope = "Layer_4"
        source.set_parameters(params)
        old_skip_option = _sp.resource.get_skip_parameters_mismatch()
        _sp.resource.set_skip_parameters_mismatch(True)
        self._expect_auto_update_succeeded()

        # Resource 1 should have been updated in project
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource.name, self.resource_1.name)
        self.assertEqual(fill_resource.context, self.resource_1.context)
        self.assertNotEqual(fill_resource.version, self.resource_1.version)

        # Resource 3 should not have been updated in project
        fill_resource_2 = self.fill_layer_2.get_source(
            sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource_2, self.resource_3)
        # Resource 3 should have been reloaded
        new_resources = sp.resource.search(f"n:{self.resource_3.name} s:project")
        self.assertEqual(len(new_resources), 1)
        new_resource_3 = new_resources[0].identifier()
        self.assertEqual(new_resource_3.name, self.resource_3.name)
        self.assertEqual(new_resource_3.context, self.resource_3.context)
        self.assertNotEqual(new_resource_3.version, self.resource_3.version)

        # Resource 3 still appears as outdated
        outdated_resources = sp.resource.list_project_outdated_resources()
        self.assertEqual(len(outdated_resources), 1)
        self.assertEqual(outdated_resources[self.resource_3], new_resource_3)

        _sp.resource.set_skip_parameters_mismatch(old_skip_option)

    def test_auto_update_resource_allow_mismatch_parameters(self):
        """Test auto-update on project, all resources used in project are updated"""
        self._setup_resource_with_mismatched_parameters("shapes.svg",
                                                        "auto_update/shapes_one_scope_missing.svg")
        source = self.fill_layer_2.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.scope = "Layer_4"
        source.set_parameters(params)
        old_skip_option = _sp.resource.get_skip_parameters_mismatch()
        _sp.resource.set_skip_parameters_mismatch(False)
        self._expect_auto_update_succeeded()

        # Resource 1 should have been updated in project
        fill_resource = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource.name, self.resource_1.name)
        self.assertEqual(fill_resource.context, self.resource_1.context)
        self.assertNotEqual(fill_resource.version, self.resource_1.version)

        # Resource 3 should have been updated in project
        fill_resource_2 = self.fill_layer_2.get_source(
            sp.textureset.ChannelType.BaseColor).resource_id
        self.assertEqual(fill_resource_2.name, self.resource_3.name)
        self.assertEqual(fill_resource_2.context, self.resource_3.context)
        self.assertNotEqual(fill_resource_2.version, self.resource_3.version)
        # Resource 3 should have been reloaded
        new_resources = sp.resource.search(f"n:{self.resource_3.name} s:project")
        self.assertEqual(len(new_resources), 1)
        new_resource_3 = new_resources[0].identifier()
        self.assertEqual(new_resource_3.name, self.resource_3.name)
        self.assertEqual(new_resource_3.context, self.resource_3.context)
        self.assertNotEqual(new_resource_3.version, self.resource_3.version)

        # No resource appear as outdated
        outdated_resources = sp.resource.list_project_outdated_resources()
        self.assertEqual(len(outdated_resources), 0)

        _sp.resource.set_skip_parameters_mismatch(old_skip_option)
