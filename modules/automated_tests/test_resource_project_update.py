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

"""Test resource project update"""

import platform
import sys
import unittest

import substance_painter as sp
import _substance_painter as _sp
from . import resources
from . import resource_utils


def _create_fill_layer():
    """ Create a fill layer at the top of the active stack """
    stack = sp.textureset.get_active_stack()
    position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
    fill_layer = sp.layerstack.insert_fill(position_stack_top)
    return fill_layer


def _create_fill_layer_with_filter_effect(resource):
    """ Create a fill layer at the top of the stack with a filter in its mask """
    fill_layer = _create_fill_layer()
    fill_layer.add_mask(sp.layerstack.MaskBackground.Black)
    inside_mask = sp.layerstack.InsertPosition.inside_node(fill_layer, sp.layerstack.NodeStack.Mask)
    filter_effect_mask = sp.layerstack.insert_filter_effect(inside_mask)
    filter_effect_mask.set_source(resource)
    return filter_effect_mask


class TestUpdateProjectResources(resource_utils.ResourceTestUtils, unittest.TestCase):
    """Test manipulation of resources in project"""

    def setUp(self):
        super().setUp()
        _sp.resource.set_auto_update_project(False)

    def test_replace_nothing(self):
        """Replace nothing in project"""
        with resources.new_default_project():
            project_resources = sp.resource.list_project_resources()
            result = sp.resource.replace_project_resources({})
            self.assertUpdateProjectSuccess(result, {})
            self.assertEqual(sp.resource.list_project_resources(), project_resources)

    def test_replace_invalid_resource_by_invalid_resource(self):
        """Replace an invalid resource (project) by another invalid resource"""
        with resources.new_default_project():
            not_a_resource = sp.resource.ResourceID('context', 'not_a_resource')
            result = sp.resource.replace_project_resources({not_a_resource: not_a_resource})
            self.assertEqual(result.status, sp.resource.UpdateProjectStatus.ERROR)
            self.assertEqual(len(result.errors), 1)
            error = result.errors[0]
            self.assertEqual(error.old_resource_id, not_a_resource)
            self.assertEqual(error.new_resource_id, not_a_resource)
            self.assertNotIn(not_a_resource, sp.resource.list_project_resources())

    def test_replace_old_resource_no_version(self):
        """Replace a resource in project without specifying the version of the old resource"""
        with resources.new_default_project():
            old_resource = sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                sp.textureset.MeshMapUsage.Normal)
            old_resource_no_version = sp.resource.ResourceID(old_resource.context,
                                                             old_resource.name)
            new_resource = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            result = sp.resource.replace_project_resources({old_resource_no_version: new_resource})
            self.assertEqual(result.status, sp.resource.UpdateProjectStatus.ERROR)
            self.assertEqual(len(result.errors), 1)
            error = result.errors[0]
            self.assertEqual(error.old_resource_id, old_resource_no_version)
            self.assertEqual(error.new_resource_id, new_resource)
            self.assertNotIn(new_resource, sp.resource.list_project_resources())
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Normal), old_resource)

    def test_replace_new_resource_no_version(self):
        """Replace a resource in project without specifying the version of the new resource"""
        with resources.new_default_project():
            old_resource = sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                sp.textureset.MeshMapUsage.Normal)
            new_resource = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            new_resource_no_version = sp.resource.ResourceID(new_resource.context,
                                                             new_resource.name)
            ids = {old_resource: new_resource_no_version}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Normal), old_resource)

    def test_replace_resource_used_multiple_times(self):
        """Replace a resource used multiple times in project"""
        with resources.new_default_project():
            old_resource = sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                sp.textureset.MeshMapUsage.Normal)
            sp.display.set_environment_resource(old_resource)
            stack = sp.textureset.get_active_stack()
            position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
            fill_layer = sp.layerstack.insert_fill(position_stack_top)
            fill_layer.set_source(sp.textureset.ChannelType.BaseColor, old_resource)
            fill_effect = sp.layerstack.insert_fill(
                sp.layerstack.InsertPosition.inside_node(fill_layer,
                                                         sp.layerstack.NodeStack.Content))
            fill_effect.set_source(sp.textureset.ChannelType.BaseColor, old_resource)

            new_resource = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            ids = {old_resource: new_resource}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectSuccess(result, ids)
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Normal), new_resource)
            self.assertEqual(sp.display.get_environment_resource(), new_resource)
            self.assertEqual(
                fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                new_resource)
            self.assertEqual(
                fill_effect.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                new_resource)

    def test_replace_multiple_resources_bad_new_resource_multiple_errors(self):
        """Replace a resource used multiple times in project with bad resource"""
        with resources.new_default_project():
            old_resource_1 = sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                sp.textureset.MeshMapUsage.Normal)
            old_resource_2 = sp.display.get_environment_resource()
            stack = sp.textureset.get_active_stack()
            position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
            fill_layer = sp.layerstack.insert_fill(position_stack_top)
            old_resource_3 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_layer.set_source(sp.textureset.ChannelType.BaseColor, old_resource_3)
            old_resource_4 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image_2.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_effect_1 = sp.layerstack.insert_fill(
                sp.layerstack.InsertPosition.inside_node(fill_layer,
                                                         sp.layerstack.NodeStack.Content))
            fill_effect_1.set_source(sp.textureset.ChannelType.BaseColor, old_resource_4)
            old_resource_5 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image_3.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_effect_2 = sp.layerstack.insert_fill(
                sp.layerstack.InsertPosition.inside_node(fill_layer,
                                                         sp.layerstack.NodeStack.Content))
            fill_effect_2.set_source(sp.textureset.ChannelType.BaseColor, old_resource_5)

            invalid_resource = sp.resource.ResourceID('context', 'not_a_resource', 'version')
            new_resource = old_resource_3
            result = sp.resource.replace_project_resources({
                old_resource_1: invalid_resource,
                old_resource_2: invalid_resource,
                old_resource_3: invalid_resource,
                old_resource_4: new_resource,
                old_resource_5: invalid_resource
            })
            ids_in_error = {
                old_resource_1: invalid_resource,
                old_resource_2: invalid_resource,
                old_resource_3: invalid_resource,
                old_resource_5: invalid_resource
            }
            self.assertUpdateProjectError(result, ids_in_error)
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Normal), old_resource_1)
            self.assertEqual(sp.display.get_environment_resource(), old_resource_2)
            self.assertEqual(
                fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_3)
            self.assertEqual(
                fill_effect_1.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_4)
            self.assertEqual(
                fill_effect_2.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_5)

    def test_replace_multiple_resources_bad_resource_type_multiple_errors(self):
        """Replace a resource used multiple times in project with bad resource"""
        with resources.new_default_project():
            old_resource_1 = sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                sp.textureset.MeshMapUsage.Normal)
            old_resource_2 = sp.display.get_environment_resource()
            stack = sp.textureset.get_active_stack()
            position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
            fill_layer = sp.layerstack.insert_fill(position_stack_top)
            old_resource_3 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_layer.set_source(sp.textureset.ChannelType.BaseColor, old_resource_3)
            old_resource_4 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image_2.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_effect_1 = sp.layerstack.insert_fill(
                sp.layerstack.InsertPosition.inside_node(fill_layer,
                                                         sp.layerstack.NodeStack.Content))
            fill_effect_1.set_source(sp.textureset.ChannelType.BaseColor, old_resource_4)
            old_resource_5 = sp.resource.import_project_resource(
                resources.get_resource_path("test_image_3.png"),
                sp.resource.Usage.TEXTURE).identifier()
            fill_effect_2 = sp.layerstack.insert_fill(
                sp.layerstack.InsertPosition.inside_node(fill_layer,
                                                         sp.layerstack.NodeStack.Content))
            fill_effect_2.set_source(sp.textureset.ChannelType.BaseColor, old_resource_5)

            new_resource_1 = sp.resource.import_project_resource(
                resources.get_resource_path("shapes.svg"), sp.resource.Usage.TEXTURE).identifier()
            new_resource_2 = old_resource_3
            result = sp.resource.replace_project_resources({
                old_resource_1: new_resource_1,
                old_resource_2: new_resource_1,
                old_resource_3: new_resource_1,
                old_resource_4: new_resource_2,
                old_resource_5: new_resource_1
            })
            ids_in_error = {
                old_resource_1: new_resource_1,
                old_resource_2: new_resource_1,
                old_resource_3: new_resource_1,
                old_resource_5: new_resource_1
            }
            self.assertUpdateProjectError(result, ids_in_error)
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Normal), old_resource_1)
            self.assertEqual(sp.display.get_environment_resource(), old_resource_2)
            self.assertEqual(
                fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_3)
            self.assertEqual(
                fill_effect_1.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_4)
            self.assertEqual(
                fill_effect_2.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource_5)

    def test_replace_resource_unused_texturesets(self):
        """Replace a resource in project with unused texturesets"""
        with resources.create_project(resources.get_resource_path("cubes_2_ts.fbx")):
            # Insert fill with image resource on each textureset layerstack
            old_resource = sp.resource.import_project_resource(
                resources.get_resource_path("test_image.png"),
                sp.resource.Usage.TEXTURE).identifier()
            texturesets = sp.textureset.all_texture_sets()
            stack_1 = texturesets[0].get_stack()
            position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack_1)
            fill_layer_1 = sp.layerstack.insert_fill(position_stack_top)
            fill_layer_1.set_source(sp.textureset.ChannelType.BaseColor, old_resource)

            stack_2 = texturesets[1].get_stack()
            position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack_2)
            fill_layer_2 = sp.layerstack.insert_fill(position_stack_top)
            fill_layer_2.set_source(sp.textureset.ChannelType.BaseColor, old_resource)

            # Reimport mesh with only 1 textureset enabled
            settings = sp.project.MeshReloadingSettings()
            settings.preserve_strokes = False
            status = resources.reload_mesh(resources.test_1_ts_mesh_path(), settings)
            self.assertEqual(status, sp.project.ReloadMeshStatus.SUCCESS)
            if not sp.project.is_in_edition_state():
                resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

            # Replace resource
            new_resource = sp.resource.import_project_resource(
                resources.get_resource_path("test_image_2.png"),
                sp.resource.Usage.TEXTURE).identifier()
            ids = {old_resource: new_resource}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectSuccess(result, ids)
            self.assertEqual(
                fill_layer_1.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                new_resource)
            self.assertEqual(
                fill_layer_2.get_source(sp.textureset.ChannelType.BaseColor).resource_id,
                old_resource)


class TestUpdateProjectResourceMixin(resource_utils.ResourceTestUtils):

    def setUp(self):
        _sp.resource.set_auto_update_project(False)
        _sp.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def get_resource(self):
        pass

    def import_resource(self):
        pass

    def import_resource_bad_type(self):
        pass

    def test_replace_resource(self):
        """Replace a resource in project"""
        old_resource = self.get_resource()
        new_resource = self.import_resource()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)

    def test_replace_resource_not_a_project_resource(self):
        """Replace a resource in project but the resource is not in the project"""
        old_resource = self.get_resource()
        new_resource = self.import_resource()
        result = sp.resource.replace_project_resources({new_resource: new_resource})
        self.assertEqual(result.status, sp.resource.UpdateProjectStatus.ERROR)
        self.assertEqual(len(result.errors), 1)
        error = result.errors[0]
        self.assertEqual(error.old_resource_id, new_resource)
        self.assertEqual(error.new_resource_id, new_resource)
        self.assertNotIn(new_resource, sp.resource.list_project_resources())
        self.assertEqual(self.get_resource(), old_resource)

    def test_replace_resource_bad_new_resource(self):
        """Replace a resource in project with a false resource"""
        old_resource = self.get_resource()
        not_a_resource = sp.resource.ResourceID('context', 'not_a_resource')
        ids = {old_resource: not_a_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)

    def test_replace_resource_bad_resource_type(self):
        """Replace a resource in project with a resource of a different type"""
        old_resource = self.get_resource()
        new_resource = self.import_resource_bad_type()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)


class TestUpdateProjectColorlut(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        super().setUp()
        colorlut = sp.resource.import_project_resource(resources.get_resource_path("gamma1-8.exr"),
                                                       sp.resource.Usage.COLOR_LUT).identifier()
        sp.display.set_color_lut_resource(colorlut)

    def get_resource(self):
        return sp.display.get_color_lut_resource()

    def import_resource(self):
        return sp.resource.import_project_resource(resources.get_resource_path("gamma2-2.exr"),
                                                   sp.resource.Usage.COLOR_LUT).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                   sp.resource.Usage.TEXTURE).identifier()


class TestUpdateProjectEnvMap(TestUpdateProjectResourceMixin, unittest.TestCase):

    def get_resource(self):
        return sp.display.get_environment_resource()

    def import_resource(self):
        return sp.resource.import_project_resource(resources.get_resource_path("gamma1-8.exr"),
                                                   sp.resource.Usage.ENVIRONMENT).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                   sp.resource.Usage.TEXTURE).identifier()


class TestUpdateProjectSubstance(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        self.fill_layer = None
        super().setUp()
        substance = resource_utils.import_substance_material("color_with_image_input_red.sbsar")
        self.fill_layer = _create_fill_layer()
        self.fill_layer.set_material_source(substance)

    def tearDown(self):
        super().tearDown()
        self.fill_layer = None

    def get_resource(self):
        return self.fill_layer.get_material_source().resource_id

    def import_resource(self):
        return resource_utils.import_substance_material("color_with_image_input_blue.sbsar")

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                   sp.resource.Usage.TEXTURE).identifier()

    def test_replace_sbs_no_image_input(self):
        """Replace a sbs with no image input in project"""
        old_resource = self.get_resource()
        image = sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                    sp.resource.Usage.TEXTURE).identifier()
        self.fill_layer.get_material_source().set_source("input", image)
        new_resource = resource_utils.import_substance_material("color_no_image_input_blue.sbsar")

        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        self.assertNotIn(image, sp.resource.list_project_resources())

    def test_replace_sbs_with_image_input(self):
        """Replace a sbs with image input in project"""
        old_resource = self.get_resource()
        image = sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                    sp.resource.Usage.TEXTURE).identifier()
        self.fill_layer.get_material_source().set_source("input", image)
        new_resource = resource_utils.import_substance_material("color_with_image_input_blue.sbsar")

        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        self.assertIn(image, sp.resource.list_project_resources())
        self.assertEqual(self.fill_layer.get_material_source().get_source("input").resource_id,
                         image)

    def test_replace_sbs_and_image_input(self):
        """Replace a sbs and its image input in project"""
        old_resource = self.get_resource()
        old_image = sp.resource.import_project_resource(
            resources.get_resource_path("test_image.png"), sp.resource.Usage.TEXTURE).identifier()
        self.fill_layer.get_material_source().set_source("input", old_image)
        new_resource = resource_utils.import_substance_material("color_with_image_input_blue.sbsar")
        new_image = sp.resource.import_project_resource(
            resources.get_resource_path("test_image_2.png"),
            sp.resource.Usage.TEXTURE).identifier()

        ids = {old_resource: new_resource, old_image: new_image}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        self.assertEqual(self.fill_layer.get_material_source().get_source("input").resource_id,
                         new_image)


class TestUpdateProjectSubstanceMismatch(resource_utils.ResourceTestUtils, unittest.TestCase):

    def setUp(self):
        _sp.resource.set_auto_update_project(False)
        _sp.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)

    def _initialize_material(self, package_name, old_sbs_name, new_sbs_name):
        package = resource_utils.import_substance_package(package_name,
                                                          sp.resource.Usage.BASE_MATERIAL)
        old_substance = resource_utils.find_substance_in_package(package, old_sbs_name)
        fill_layer = _create_fill_layer()
        fill_layer.set_material_source(old_substance.identifier())
        new_substance = resource_utils.find_substance_in_package(package, new_sbs_name)
        return fill_layer, old_substance.identifier(), new_substance.identifier()

    def test_replace_sbs_parameter_identifier_renamed(self):
        """Replace a sbs with a parameter identifier renamed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_identifier_renamed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        parameters = source.get_parameters()
        self.assertTrue("opacity_renamed" in parameters)
        self.assertFalse("opacity" in parameters)

    def test_replace_sbs_parameter_identifier_renamed_mismatch_error(self):
        """Replace a sbs with a parameter identifier renamed in project: mismatch error"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_identifier_renamed")

        old_parameters = fill_layer.get_material_source().get_parameters()
        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        parameters = source.get_parameters()
        self.assertTrue("opacity" in parameters)
        self.assertEqual(parameters, old_parameters)

    def test_replace_sbs_parameter_missing(self):
        """Replace a sbs with a missing parameter in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_missing")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        parameters = source.get_parameters()
        self.assertFalse("opacity" in parameters)

    def test_replace_sbs_parameter_missing_mismatch_error(self):
        """Replace a sbs with a missing parameter in project: mismatch error"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_missing")

        old_parameters = fill_layer.get_material_source().get_parameters()
        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        parameters = source.get_parameters()
        self.assertTrue("opacity" in parameters)
        self.assertEqual(parameters, old_parameters)

    def test_replace_sbs_parameter_type_changed(self):
        """Replace a sbs with a parameter type changed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_type_changed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        parameters = source.get_parameters()
        self.assertTrue(type(parameters["opacity"]) is int)

    def test_replace_sbs_parameter_type_changed_mismatch_error(self):
        """Replace a sbs with a parameter type changed in project: mismatch error"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_parameter_type_changed")

        old_parameters = fill_layer.get_material_source().get_parameters()
        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        parameters = source.get_parameters()
        self.assertTrue("opacity" in parameters)
        self.assertTrue(type(parameters["opacity"]) is float)
        self.assertEqual(parameters, old_parameters)

    def test_replace_sbs_output_usage_changed(self):
        """Replace a sbs with an output usage changed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_output_usage_changed")
        outputs = fill_layer.get_material_source().image_outputs

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        self.assertEqual(source.image_outputs, outputs)

    def test_replace_sbs_output_usage_changed_mismatch_success(self):
        """Replace a sbs with an output usage changed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_output_usage_changed")
        outputs = fill_layer.get_material_source().image_outputs

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        self.assertEqual(source.image_outputs, outputs)

    def test_replace_sbs_output_identifier_renamed_error(self):
        """Replace a sbs with an output identifier renamed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_output_identifier_renamed")
        outputs = fill_layer.get_material_source().image_outputs

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)  # with allow parameters mismatch
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        self.assertEqual(source.image_outputs, outputs)

        result = sp.resource.replace_project_resources(ids)  # without allow parameters mismatch
        self.assertUpdateProjectError(result, ids)

    def test_replace_sbs_output_missing_error(self):
        """Replace a sbs with an output missing in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_output_missing")
        outputs = fill_layer.get_material_source().image_outputs

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)  # with allow parameters mismatch
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        self.assertEqual(source.image_outputs, outputs)

        result = sp.resource.replace_project_resources(ids)  # without allow parameters mismatch
        self.assertUpdateProjectError(result, ids)

    def test_replace_sbs_input_renamed(self):
        """Replace a sbs with an input renamed in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material", "simple_material_input_renamed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertEqual(result.status, sp.resource.UpdateProjectStatus.SUCCESS)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        self.assertTrue("color_renamed" in source.image_inputs)
        self.assertFalse("color" in source.image_inputs)

    def test_replace_sbs_input_renamed_mismatch_error(self):
        """Replace a sbs with an input renamed in project: mismatch error"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material", "simple_material_input_renamed")

        old_inputs = fill_layer.get_material_source().image_inputs
        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        self.assertEqual(source.image_inputs, old_inputs)
        self.assertTrue("color" in source.image_inputs)

    def test_replace_sbs_input_missing(self):
        """Replace a sbs with an input missing in project"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material", "simple_material_input_missing")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, new_substance)
        self.assertFalse("grayscale" in source.image_inputs)

    def test_replace_sbs_input_missing_mismatch_error(self):
        """Replace a sbs with an input missing in project: mismatch error"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material", "simple_material_input_missing")

        old_inputs = fill_layer.get_material_source().image_inputs
        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)
        self.assertEqual(source.image_inputs, old_inputs)
        self.assertTrue("grayscale" in source.image_inputs)

    def test_replace_sbs_multiple_changes_mismatch_errors(self):
        """Replace a sbs with multiple changes in project: mismatch errors"""
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_multiple_changes")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        error = result.errors[0]
        self.assertEqual(len(error.details), 3)
        source = fill_layer.get_material_source()
        self.assertEqual(source.resource_id, old_substance)

    def test_replace_sbs_multiple_changes_mismatch_aggregate_errors(self):
        """Replace a sbs with multiple changes in project: mismatch errors are aggregated"""
        # Use the same substance multiple times in the project
        fill_layer, old_substance, new_substance = self._initialize_material(
            "auto_update/simple_material.sbsar", "simple_material",
            "simple_material_multiple_changes")
        fill_layer_2 = _create_fill_layer()
        fill_layer_2.set_material_source(old_substance)

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        error = result.errors[0]
        # Duplicated errors should only appear once
        self.assertEqual(len(error.details), 3)

    def _initialize_filter(self, package_name, old_sbs_name, new_sbs_name):
        package = resource_utils.import_substance_package(package_name, sp.resource.Usage.FILTER)
        old_substance = resource_utils.find_substance_in_package(package, old_sbs_name)
        filter_effect = _create_fill_layer_with_filter_effect(old_substance.identifier())
        new_substance = resource_utils.find_substance_in_package(package, new_sbs_name)
        return filter_effect, old_substance.identifier(), new_substance.identifier()

    def test_replace_sbs_generic_filter_input_renamed_error(self):
        """Replace a sbs with a generic filter input renamed in project"""
        filter_effect, old_substance, new_substance = self._initialize_filter(
            "auto_update/generic_filter.sbsar", "generic_filter", "generic_filter_input_renamed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)  # with allow parameters mismatch
        self.assertUpdateProjectError(result, ids)
        source = filter_effect.get_source()
        self.assertEqual(source.resource_id, old_substance)

        result = sp.resource.replace_project_resources(ids)  # without allow parameters mismatch
        self.assertUpdateProjectError(result, ids)
        source = filter_effect.get_source()
        self.assertEqual(source.resource_id, old_substance)

    def _initialize_noise(self, package_name, old_sbs_name, new_sbs_name):
        package = resource_utils.import_substance_package(package_name,
                                                          sp.resource.Usage.PROCEDURAL)
        old_substance = resource_utils.find_substance_in_package(package, old_sbs_name)
        fill_layer = _create_fill_layer()
        fill_layer.set_source(sp.textureset.ChannelType.BaseColor, old_substance.identifier())
        new_substance = resource_utils.find_substance_in_package(package, new_sbs_name)
        return fill_layer, old_substance.identifier(), new_substance.identifier()

    def test_replace_sbs_noise_single_output_renamed(self):
        """Replace a sbs with a noise (single output) and the output identifier renamed in project"""
        fill_layer, old_substance, new_substance = self._initialize_noise(
            "auto_update/noise.sbsar", "noise", "noise_identifier_renamed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        self.assertEqual(source.resource_id, new_substance)
        self.assertTrue("output_renamed" in source.image_outputs)
        self.assertFalse("output" in source.image_outputs)

    def test_replace_sbs_noise_single_output_renamed_mismatch_success(self):
        """Replace a sbs with a noise (single output) and the output identifier renamed in project"""
        fill_layer, old_substance, new_substance = self._initialize_noise(
            "auto_update/noise.sbsar", "noise", "noise_identifier_renamed")

        ids = {old_substance: new_substance}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        source = fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        self.assertEqual(source.resource_id, new_substance)
        self.assertTrue("output_renamed" in source.image_outputs)
        self.assertFalse("output" in source.image_outputs)


@unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
@unittest.skipIf(platform.system() == "Windows" and platform.machine() == "ARM64", "No Ai support on WinArm")
class TestUpdateProjectVectorialAi(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        self.fill_layer = None
        super().setUp()
        resource = sp.resource.import_project_resource(resources.get_resource_path("shapes.ai"),
                                                       sp.resource.Usage.TEXTURE).identifier()
        stack = sp.textureset.get_active_stack()
        position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
        self.fill_layer = sp.layerstack.insert_fill(position_stack_top)
        self.fill_layer.set_source(sp.textureset.ChannelType.BaseColor, resource)

    def tearDown(self):
        super().tearDown()
        self.fill_layer = None

    def get_resource(self):
        return self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id

    def import_resource(self):
        return sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/shapes_colors_updated.ai"),
            sp.resource.Usage.TEXTURE).identifier()

    def import_resource_with_parameters_mismatch(self):
        return sp.resource.import_project_resource(
            resources.get_resource_path(
                "auto_update/shapes_first_artboard_and_one_scope_missing.ai"),
            sp.resource.Usage.TEXTURE).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                   sp.resource.Usage.TEXTURE).identifier()

    def test_replace_ai_keep_scope_artboard(self):
        """Replace an illustrator ai file in project and keep the scope and artboard"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.artboard_id = "Artboard 5"
        params.scope = "Layer 1/Layer 2"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        # The artboard and the scope exist in the new Ai so the update should be successful
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)
        self.assertEqual(new_params.scope, params.scope)

    def test_replace_ai_mismatch_scope_artboard_reset(self):
        """Replace an illustrator ai file in project and reset the scope and artboard (mismatch allowed)"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.artboard_id = "Artboard 1 - pink"
        params.scope = "Layer 1/Layer 4"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertNotEqual(new_params.artboard_id, params.artboard_id)
        # Previous artboard does not exist anymore in the new Ai: defaults to the first artboard
        self.assertEqual(new_params.artboard_id, "Artboard 3 - yellow")
        self.assertNotEqual(new_params.scope, params.scope)
        self.assertEqual(new_params.scope, "")

    def test_replace_ai_mismatch_scope_artboard_error(self):
        """Replace an illustrator ai file in project: error due to missing artboard and scope"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.artboard_id = "Artboard 1 - pink"
        params.scope = "Layer 1/Layer 4"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        # Previous artboard and scope do not exist in the new Ai so the update should fail
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)
        self.assertEqual(new_params.scope, params.scope)

    def test_replace_ai_artboards_order_switched(self):
        """Replace an illustrator ai file in project with switched artboards"""
        # Initial order: Artboard 1, Artboard 3, Artboard 5
        # New order: Artboard 3, Artboard 1, Artboard 5
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        self.assertEqual(params.artboard_id, "Artboard 1 - pink")

        new_resource = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/shapes_artboards_inverted.ai"),
            sp.resource.Usage.TEXTURE).identifier()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)

    def test_replace_ai_with_svg_mismatch_error(self):
        """Replace an illustrator ai file in project with an svg file: artboard mismatch"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()

        new_resource = sp.resource.import_project_resource(
            resources.get_resource_path("shapes.svg"), sp.resource.Usage.TEXTURE).identifier()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)
        self.assertEqual(new_params.scope, params.scope)

    def test_replace_ai_with_svg_reset_artboard(self):
        """Replace an illustrator ai file in project with an svg file: artboard is reset"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()

        new_resource = sp.resource.import_project_resource(
            resources.get_resource_path("shapes.svg"), sp.resource.Usage.TEXTURE).identifier()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, "")
        self.assertEqual(new_params.scope, params.scope)


@unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
@unittest.skipIf(platform.system() == "Windows" and platform.machine() == "ARM64", "No Ai support on WinArm")
class TestUpdateProjectAiLegacy(resource_utils.ResourceTestUtils, unittest.TestCase):
    # Before 11.0, the artboard_id was not stored in the data (default value was an empty string)
    # Replace a resource in a source which has no artboard_id specified is forbidden if
    # parameters mismatch is not allowed
    def setUp(self):
        _sp.resource.set_auto_update_project(False)
        sp.project.open(
            resources.get_resource_path("auto_update/cube_with_ai_empty_default_artboard.spp"))
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
        stack = sp.textureset.get_active_stack()
        self.fill_layer = sp.layerstack.get_root_layer_nodes(stack)[0]
        self.old_resource = self.fill_layer.get_source(
            sp.textureset.ChannelType.BaseColor).resource_id
        self.new_resource = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/shapes_artboards_inverted.ai"),
            sp.resource.Usage.TEXTURE).identifier()

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)
        self.fill_layer = None
        self.old_resource = None
        self.new_resource = None

    def test_replace_ai_with_empty_default_artboard_reset(self):
        """Replace an illustrator ai file in project with an empty default artboard: artboard is reset"""
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        old_artboard = source.get_parameters().artboard_id
        ids = {self.old_resource: self.new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(source.resource_id, self.new_resource)
        self.assertNotEqual(source.get_parameters().artboard_id, old_artboard)
        self.assertEqual(source.get_parameters().artboard_id, "Artboard 3 - yellow")

    def test_replace_ai_with_empty_default_artboard_error(self):
        """Replace an illustrator ai file in project with an empty default artboard: error due to artboard mismatch"""
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        old_artboard = source.get_parameters().artboard_id
        ids = {self.old_resource: self.new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(source.resource_id, self.old_resource)
        self.assertEqual(source.get_parameters().artboard_id, old_artboard)


class TestUpdateProjectVectorialSvg(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        self.fill_layer = None
        super().setUp()
        resource = sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                       sp.resource.Usage.TEXTURE).identifier()
        stack = sp.textureset.get_active_stack()
        position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
        self.fill_layer = sp.layerstack.insert_fill(position_stack_top)
        self.fill_layer.set_source(sp.textureset.ChannelType.BaseColor, resource)

    def tearDown(self):
        super().tearDown()
        self.fill_layer = None

    def get_resource(self):
        return self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id

    def import_resource(self):
        return sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/shapes_colors_updated.svg"),
            sp.resource.Usage.TEXTURE).identifier()

    def import_resource_with_parameters_mismatch(self):
        return sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/shapes_one_scope_missing.svg"),
            sp.resource.Usage.TEXTURE).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                   sp.resource.Usage.TEXTURE).identifier()

    def test_replace_svg_keep_scope(self):
        """Replace an svg file in project and keep the scope"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.scope = "Layer_2"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        # The scope exists in the new svg so the update should be successful
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.scope, params.scope)

    def test_replace_svg_mismatch_scope_reset(self):
        """Replace an svg file in project and reset the scope (mismatch allowed)"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.scope = "Layer_4"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertNotEqual(new_params.scope, params.scope)
        self.assertEqual(new_params.scope, "")

    def test_replace_svg_mismatch_scope_error(self):
        """Replace an svg file in project: error due to missing scope"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()
        params.scope = "Layer_4"
        source.set_parameters(params)

        new_resource = self.import_resource_with_parameters_mismatch()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.scope, params.scope)

    @unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
    @unittest.skipIf(platform.system() == "Windows" and platform.machine() == "ARM64", "No Ai support on WinArm")
    def test_replace_svg_with_ai_mismatch_error(self):
        """Replace a svg file in project with an illustrator ai file: artboard mismatch"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()

        new_resource = sp.resource.import_project_resource(resources.get_resource_path("shapes.ai"),
                                                           sp.resource.Usage.TEXTURE).identifier()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        self.assertEqual(self.get_resource(), old_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)
        self.assertEqual(new_params.scope, params.scope)

    @unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
    @unittest.skipIf(platform.system() == "Windows" and platform.machine() == "ARM64", "No Ai support on WinArm")
    def test_replace_svg_with_ai_reset(self):
        """Replace a svg file in project with an illustrator ai file: artboard reset"""
        old_resource = self.get_resource()
        source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        params = source.get_parameters()

        new_resource = sp.resource.import_project_resource(resources.get_resource_path("shapes.ai"),
                                                           sp.resource.Usage.TEXTURE).identifier()
        ids = {old_resource: new_resource}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)
        self.assertEqual(self.get_resource(), new_resource)
        new_source = self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor)
        new_params = new_source.get_parameters()
        self.assertEqual(new_params.artboard_id, "Artboard 1 - pink")
        self.assertEqual(new_params.scope, params.scope)


class TestUpdateProjectMeshMap(TestUpdateProjectResourceMixin, unittest.TestCase):

    def get_resource(self):
        return sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
            sp.textureset.MeshMapUsage.Normal)

    def import_resource(self):
        return sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                   sp.resource.Usage.TEXTURE).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                   sp.resource.Usage.TEXTURE).identifier()


class TestUpdateProjectImage(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        self.fill_layer = None
        super().setUp()
        resource = sp.resource.import_project_resource(
            resources.get_resource_path("test_image.png"), sp.resource.Usage.TEXTURE).identifier()
        stack = sp.textureset.get_active_stack()
        position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
        self.fill_layer = sp.layerstack.insert_fill(position_stack_top)
        self.fill_layer.set_source(sp.textureset.ChannelType.BaseColor, resource)

    def tearDown(self):
        super().tearDown()
        self.fill_layer = None

    def get_resource(self):
        return self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id

    def import_resource(self):
        return sp.resource.import_project_resource(resources.get_resource_path("test_image_2.png"),
                                                   sp.resource.Usage.TEXTURE).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("shapes.svg"),
                                                   sp.resource.Usage.TEXTURE).identifier()


class TestUpdateProjectFont(TestUpdateProjectResourceMixin, unittest.TestCase):

    def setUp(self):
        self.fill_layer = None
        super().setUp()
        resource = sp.resource.import_project_resource(resources.get_resource_path("Unitblock.ttf"),
                                                       sp.resource.Usage.FONT).identifier()
        stack = sp.textureset.get_active_stack()
        position_stack_top = sp.layerstack.InsertPosition.from_textureset_stack(stack)
        self.fill_layer = sp.layerstack.insert_fill(position_stack_top)
        self.fill_layer.set_source(sp.textureset.ChannelType.BaseColor, resource)

    def tearDown(self):
        super().tearDown()
        self.fill_layer = None

    def get_resource(self):
        return self.fill_layer.get_source(sp.textureset.ChannelType.BaseColor).resource_id

    def import_resource(self):
        return sp.resource.import_project_resource(resources.get_resource_path("PublicPixel.ttf"),
                                                   sp.resource.Usage.FONT).identifier()

    def import_resource_bad_type(self):
        return sp.resource.import_project_resource(resources.get_resource_path("test_image.png"),
                                                   sp.resource.Usage.TEXTURE).identifier()


class TestUpdateProjectSequenceImg(resource_utils.ResourceTestUtils, unittest.TestCase):

    def setUp(self):
        super().setUp()
        _sp.resource.set_auto_update_project(False)

    def _test_replace_sequence_image(self, old_sequence, new_sequence):
        """Replace a sequence image by another in project"""
        with resources.new_uv_tiles_project():
            old_resource = sp.resource.import_project_resource(
                resources.get_resource_path(old_sequence), sp.resource.Usage.TEXTURE).identifier()
            sp.textureset.all_texture_sets()[0].set_mesh_map_resource(
                sp.textureset.MeshMapUsage.Position, old_resource)
            new_resource = sp.resource.import_project_resource(
                resources.get_resource_path(new_sequence), sp.resource.Usage.TEXTURE).identifier()
            ids = {old_resource: new_resource}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectSuccess(result, ids)
            self.assertEqual(
                sp.textureset.all_texture_sets()[0].get_mesh_map_resource(
                    sp.textureset.MeshMapUsage.Position), new_resource)

    def test_replace_sequence_image(self):
        """Replace a sequence image with equivalent sequence (same number of images) in project"""
        self._test_replace_sequence_image("udims_sequences/4udims_position.1001.png",
                                          "udims_sequences/4udims_world_space_normals.1001.png")

    def test_replace_sequence_image_missing_some_images(self):
        """Replace a sequence image in project but 1012 image in the sequence is missing"""
        self._test_replace_sequence_image("udims_sequences/4udims_position.1001.png",
                                          "udims_sequences/4udims_position_2.1001.png")

    def test_replace_sequence_image_missing_first_images(self):
        """Replace a sequence image in project but the first images (1001, 1002) in the sequence are missing"""
        self._test_replace_sequence_image("udims_sequences/4udims_position.1001.png",
                                          "udims_sequences/4udims_position_3.1011.png")


class TestUpdateProjectParticles(resource_utils.ResourceTestUtils, unittest.TestCase):
    # Strokes are not exposed in the Python API, so we can't check the particles parameters
    def setUp(self):
        _sp.resource.set_auto_update_project(False)
        sp.project.open(resources.get_resource_path("auto_update/cube_with_particles.spp"))
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
        stack = sp.textureset.get_active_stack()
        self.paint_layer = sp.layerstack.get_root_layer_nodes(stack)[0]
        project_resources = sp.resource.list_project_resources()
        self.old_emitter = next(r for r in project_resources if r.name == "emitter")
        self.old_receiver = next(r for r in project_resources if r.name == "default_receiver")

    def tearDown(self):
        _sp.fiber.run_from_main(sp.project.close)
        self.paint_layer = None
        self.old_emitter = None
        self.old_receiver = None

    def test_replace_emitter_identifier_mismatch_success(self):
        """Replace the emitter with success"""
        new_emitter = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/emitter_identifier_mismatch.pkfx"),
            sp.resource.Usage.PARTICLE).identifier()
        ids = {self.old_emitter: new_emitter}
        result = sp.resource.replace_project_resources(ids, True)
        self.assertUpdateProjectSuccess(result, ids)

    def test_replace_emitter_identifier_mismatch_error(self):
        """Replace the emitter with mismatch error (identifier)"""
        new_emitter = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/emitter_identifier_mismatch.pkfx"),
            sp.resource.Usage.PARTICLE).identifier()
        ids = {self.old_emitter: new_emitter}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
        project_resources = sp.resource.list_project_resources()

    def test_replace_emitter_by_receiver_error(self):
        """Replace the emitter by the receiver"""
        new_receiver = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/receiver.pkfx"),
            sp.resource.Usage.PARTICLE).identifier()
        ids = {self.old_emitter: new_receiver}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)

    def test_replace_receiver_by_emitter_error(self):
        """Replace the receiver by the emitter"""
        new_emitter = sp.resource.import_project_resource(
            resources.get_resource_path("auto_update/emitter_identifier_mismatch.pkfx"),
            sp.resource.Usage.PARTICLE).identifier()
        ids = {self.old_receiver: new_emitter}
        result = sp.resource.replace_project_resources(ids)
        self.assertUpdateProjectError(result, ids)
