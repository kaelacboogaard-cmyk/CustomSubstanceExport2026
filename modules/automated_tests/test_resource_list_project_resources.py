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

"""Test resource list project resources"""

import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import substance_painter as sp
import _substance_painter as _sp
from . import resources, shader_utils


class TestListProjectResources(unittest.TestCase):
    """Test list resources used in project"""

    def test_list_project_resources(self):
        """List resources used in project"""
        with resources.new_default_project():
            project_resources = sp.resource.list_project_resources()
            self.assertEqual(len(project_resources), 9)

            # Mesh maps
            textureset = sp.textureset.all_texture_sets()[0]
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.Normal),
                          project_resources)
            self.assertIn(
                textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.WorldSpaceNormal),
                project_resources)
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.ID),
                          project_resources)
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.AO),
                          project_resources)
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.Curvature),
                          project_resources)
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.Position),
                          project_resources)
            self.assertIn(textureset.get_mesh_map_resource(sp.textureset.MeshMapUsage.Thickness),
                          project_resources)

            # Environment map
            self.assertIn(sp.display.get_environment_resource(), project_resources)

    @unittest.skipIf(sys.platform != "win32", "Need to be fixed on Linux and MacOS (fiber issue)")
    # Once the issue is fixed or the shader API is exposed in Python, this test should be merged
    # with the previous one (test_list_project_resources)
    def test_list_project_resources_shader(self):
        """List resources used in project"""
        with resources.new_default_project():
            project_resources = sp.resource.list_project_resources()
            self.assertEqual(len(project_resources), 9)

            # Shaders
            shader = sp.resource.ResourceID.from_url(shader_utils.get_shader_url(0))
            self.assertIn(shader, project_resources)


class TestListProjectOutdatedResources(unittest.TestCase):

    def test_list_project_outdated_resources_no_outdated(self):
        """List outdated resources in project"""
        with resources.new_default_project():
            outdated_resources = sp.resource.list_project_outdated_resources()
            self.assertEqual(len(outdated_resources), 0)

    def test_list_project_outdated_resources_outdated(self):
        """List outdated resources in project: one resource reloaded appears outdated"""
        with resources.new_default_project():
            with tempfile.TemporaryDirectory() as temp_res_dir:
                resources.copy_update(resources.get_resource_path("auto_update/image_1_v1.png"),
                                      Path(temp_res_dir) / 'image_1.png')
                resource = sp.resource.import_project_resource(
                    os.path.join(temp_res_dir, 'image_1.png'),
                    sp.resource.Usage.TEXTURE).identifier()
                textureset = sp.textureset.all_texture_sets()[0]
                textureset.set_mesh_map_resource(sp.textureset.MeshMapUsage.Normal, resource)

                outdated_resources = sp.resource.list_project_outdated_resources()
                self.assertEqual(len(outdated_resources), 0)

                # Update resources in temp dir
                resources.copy_update(resources.get_resource_path("auto_update/image_1_v2.png"),
                                      Path(temp_res_dir) / 'image_1.png')
                sp.resource.reload_modified_resources_async(
                    sp.resource.ResourcesListFilter([resource]))
                resources.fiber_wait_for_event(sp.event.ReloadResourcesEnded, 2.0)

                new_resource = sp.resource.search(resource.name)[0].identifier()
                outdated_resources = sp.resource.list_project_outdated_resources()
                self.assertEqual(len(outdated_resources), 1)
                self.assertEqual(outdated_resources[resource], new_resource)

    def test_list_project_outdated_resources_different_extension(self):
        """List outdated resources in project: change extension of resource, should not appear outdated"""
        with resources.new_default_project():
            with tempfile.TemporaryDirectory() as temp_res_dir:
                shutil.copy(resources.get_resource_path("auto_update/image_1_v1.png"),
                            os.path.join(temp_res_dir, 'image_1.png'))
                resource = sp.resource.import_project_resource(
                    os.path.join(temp_res_dir, 'image_1.png'),
                    sp.resource.Usage.TEXTURE).identifier()
                textureset = sp.textureset.all_texture_sets()[0]
                textureset.set_mesh_map_resource(sp.textureset.MeshMapUsage.Normal, resource)

                outdated_resources = sp.resource.list_project_outdated_resources()
                self.assertEqual(len(outdated_resources), 0)

                # Copy and import resource with same name but different extension in temp dir
                shutil.copy(resources.get_resource_path("shapes.svg"),
                            os.path.join(temp_res_dir, 'image_1.svg'))
                resource = sp.resource.import_project_resource(
                    os.path.join(temp_res_dir, 'image_1.svg'),
                    sp.resource.Usage.TEXTURE).identifier()

                self.assertEqual(len(sp.resource.list_project_outdated_resources()), 0)

    def test_list_project_outdated_resources_different_context(self):
        """List outdated resources in project: resources with different context, should not appear outdated"""
        with resources.new_default_project():
            with tempfile.TemporaryDirectory() as temp_res_dir_1:
                shutil.copy(resources.get_resource_path("auto_update/image_1_v1.png"),
                            os.path.join(temp_res_dir_1, 'image_1.png'))
                resource = sp.resource.import_project_resource(
                    os.path.join(temp_res_dir_1, 'image_1.png'),
                    sp.resource.Usage.TEXTURE).identifier()
                textureset = sp.textureset.all_texture_sets()[0]
                textureset.set_mesh_map_resource(sp.textureset.MeshMapUsage.Normal, resource)

                outdated_resources = sp.resource.list_project_outdated_resources()
                self.assertEqual(len(outdated_resources), 0)

                with tempfile.TemporaryDirectory() as temp_res_dir_2:
                    # Copy and import resource with same name but different context in temp dir
                    shutil.copy(resources.get_resource_path("auto_update/image_1_v2.png"),
                                os.path.join(temp_res_dir_2, 'image_1.png'))
                    resource = sp.resource.import_session_resource(
                        os.path.join(temp_res_dir_2, 'image_1.png'),
                        sp.resource.Usage.TEXTURE).identifier()

                    self.assertEqual(len(sp.resource.list_project_outdated_resources()), 0)

        # Clean the session to avoid issues with other tests
        _sp.resource.clear_session()
