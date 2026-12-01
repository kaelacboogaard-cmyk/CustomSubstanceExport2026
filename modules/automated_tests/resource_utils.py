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

import typing
import substance_painter as sp
from . import resources, shader_utils


class ResourceTestUtils:

    def assertUpdatedResource(self, res1: sp.resource.ResourceID, res2: sp.resource.ResourceID):
        """
        Assert both resources share the same name and context
        but at a different version
        """
        self.assertEqual(res1.context, res2.context)
        self.assertEqual(res1.name, res2.name)
        self.assertNotEqual(res1.version, res2.version)

    def assertUpdateProjectError(self, result: sp.resource.UpdateProjectResult,
                                 ids: typing.Dict[sp.resource.ResourceID, sp.resource.ResourceID]):
        """
        Assert that the result of replace_project_resources() contains the expected errors
        """
        self.assertEqual(result.status, sp.resource.UpdateProjectStatus.ERROR)
        self.assertEqual(len(result.errors), len(ids))
        project_resources = set(sp.resource.list_project_resources())
        for error in result.errors:
            self.assertTrue(error.old_resource_id in ids)
            self.assertIn(error.old_resource_id, project_resources)
            self.assertEqual(ids[error.old_resource_id], error.new_resource_id)
            self.assertNotIn(error.new_resource_id, project_resources)

    def assertUpdateProjectSuccess(self, result: sp.resource.UpdateProjectResult,
                                   ids: typing.Dict[sp.resource.ResourceID,
                                                    sp.resource.ResourceID]):
        """
        Assert that the result of replace_project_resources() contains no errors
        """
        self.assertEqual(result.status, sp.resource.UpdateProjectStatus.SUCCESS)
        self.assertEqual(len(result.errors), 0)
        project_resources = set(sp.resource.list_project_resources())
        for old, new in ids.items():
            self.assertNotIn(old, project_resources)
            self.assertIn(new, project_resources)

    def assert_no_reload(self, reloaded_resources: typing.List[sp.event.ReloadedResourceResult],
                         errors: typing.List[sp.event.ReloadedResourceError]):
        """
        Assert that no resources were reloaded and no errors occurred.
        """
        self.assertEqual(len(reloaded_resources), 0)
        self.assertEqual(len(errors), 0)

    def reload_resources(self, resources_to_reload: typing.List[sp.resource.ResourceID]):
        """
        Reload the given resources and return the effectively reloaded resources
        and errors.
        """

        def _reload_resource(filter):
            result = sp.resource.reload_modified_resources_async(filter)
            self.assertTrue(result)

        filter = sp.resource.ResourcesListFilter(resources_to_reload)

        events = resources.fiber_execute_and_wait_for_events(
            lambda: _reload_resource(filter),
            [sp.event.ReloadResourcesStarted, sp.event.ReloadResourcesEnded], 2)

        self.assertTrue(sp.event.ReloadResourcesStarted in events.keys())
        self.assertEqual(len(events[sp.event.ReloadResourcesStarted]), 1)
        event_started = events[sp.event.ReloadResourcesStarted][0]
        self.assertEqual(event_started.filter, filter)

        self.assertTrue(sp.event.ReloadResourcesEnded in events.keys())
        self.assertEqual(len(events[sp.event.ReloadResourcesEnded]), 1)
        event_ended = events[sp.event.ReloadResourcesEnded][0]
        self.assertEqual(event_ended.filter, filter)

        return (event_ended.reloaded_resources, event_ended.resource_errors)


def import_and_assign_shader(shader_name):
    shader_id = sp.resource.import_project_resource(resources.get_resource_path(shader_name),
                                                    sp.resource.Usage.SHADER).identifier()
    shader_utils.set_shader_instance(0, shader_id.url())
    assert shader_id.url() == shader_utils.get_shader_url(0)  # sanity check
    return shader_id


def import_substance_package(resource_name, usage):
    package = sp.resource.import_project_resource(resources.get_resource_path(resource_name), usage)
    return package


def import_substance_material(resource_name):
    package = sp.resource.import_project_resource(resources.get_resource_path(resource_name),
                                                  sp.resource.Usage.BASE_MATERIAL)
    material_id = package.children()[0].identifier()
    return material_id


def import_and_assign_material_shader(resource_name, material_name):
    resource_id = import_substance_material(resource_name)
    shader_utils.set_shader_material(0, material_name, resource_id.url())
    assert resource_id.url() == shader_utils.get_shader_material_url(0,
                                                                     material_name)  # sanity check
    return resource_id


def find_substance_in_package(package: sp.resource.Resource, substance_name):
    for substance in package.children():
        if substance.gui_name() == substance_name:
            return substance
    return None
