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

"""Test resource project update shader"""

from pathlib import Path
import tempfile
import sys
import unittest

import substance_painter as sp
import _substance_painter as _sp
from . import resources
from . import resource_utils, shader_utils


# Traceback (most recent call last):
# File ".../test_resource_project_update_shader.py", line 250, in test_replace_shader_uniform_type_changed_success
#   shader = resource_utils.import_and_assign_shader("clay.glsl")
# File ".../resource_utils.py", line 100, in import_and_assign_shader
#   shader_utils.set_shader_instance(0, shader_id.url())
#   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
# File ".../shader_utils.py", line 39, in set_shader_instance
#   sp.js.evaluate(js_set_shader_instance)
#   ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
# File ".../js.py", line 58, in evaluate
#   return json.loads(_substance_painter.js.evaluate(js_code))
#                     ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
# RuntimeError: RangeError: Maximum call stack size exceeded.

@unittest.skipIf(sys.platform != "win32", "Need to be fixed on Linux and MacOS (fiber issue)")
class TestUpdateProjectShader(resource_utils.ResourceTestUtils, unittest.TestCase):
    """Test manipulation of shader resources in project"""

    def setUp(self):
        super().setUp()
        _sp.resource.set_auto_update_project(False)

    def tearDown(self):
        super().tearDown()
        _sp.resource.set_auto_update_project(False)

    def test_replace_shader(self):
        """Replace a shader in project"""
        with resources.new_default_project():
            shader = sp.resource.ResourceID.from_url(shader_utils.list_shader_urls()[0])
            new_shader = sp.resource.import_project_resource(
                resources.get_resource_path("clay.glsl"), sp.resource.Usage.SHADER).identifier()
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)

            self.assertUpdateProjectSuccess(result, ids)
            all_resources = sp.resource.list_project_resources()
            self.assertIn(new_shader, all_resources)
            self.assertNotIn(shader, all_resources)
            self.assertIn(new_shader.url(), shader_utils.list_shader_urls())

    def test_replace_shader_material_resource(self):
        """Replace a material resource used in a shader (material layering)"""
        with resources.new_default_project():
            resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")

            new_material = resource_utils.import_substance_material(
                "PbrMaterialWithoutHeight.sbsar")
            ids = {material: new_material}
            result = sp.resource.replace_project_resources(ids)

            self.assertUpdateProjectSuccess(result, ids)
            all_resources = sp.resource.list_project_resources()
            self.assertIn(new_material, all_resources)
            self.assertNotIn(material, all_resources)
            self.assertEqual(new_material.url(),
                             shader_utils.get_shader_material_url(0, "Material1"))

    def test_replace_shader_and_material(self):
        """Replace a shader and a material resource used in a shader (material layering)"""
        with resources.new_default_project():
            material_layering_shader = resource_utils.import_and_assign_shader(
                "pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")

            new_material_layering_shader = sp.resource.import_project_resource(
                resources.get_resource_path("pbr-material-layering-10-mats.glsl"),
                sp.resource.Usage.SHADER).identifier()
            new_material = resource_utils.import_substance_material(
                "PbrMaterialWithoutHeight.sbsar")
            ids = {material_layering_shader: new_material_layering_shader, material: new_material}
            result = sp.resource.replace_project_resources(ids)

            self.assertUpdateProjectSuccess(result, ids)
            all_resources = sp.resource.list_project_resources()
            self.assertIn(new_material, all_resources)
            self.assertNotIn(material, all_resources)
            self.assertEqual(new_material.url(),
                             shader_utils.get_shader_material_url(0, "Material1"))
            self.assertIn(new_material_layering_shader, all_resources)
            self.assertNotIn(material_layering_shader, all_resources)
            self.assertEqual(new_material_layering_shader.url(), shader_utils.get_shader_url(0))

    def test_replace_shader_keep_material(self):
        """Replace a shader (material layering) and keep the existing assigned material"""
        with resources.new_default_project():
            material_layering_shader = resource_utils.import_and_assign_shader(
                "pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")

            new_material_layering_shader = sp.resource.import_project_resource(
                resources.get_resource_path("pbr-material-layering-10-mats.glsl"),
                sp.resource.Usage.SHADER).identifier()
            ids = {material_layering_shader: new_material_layering_shader}
            result = sp.resource.replace_project_resources(ids)

            self.assertUpdateProjectSuccess(result, ids)
            all_resources = sp.resource.list_project_resources()
            self.assertIn(material, all_resources)
            self.assertEqual(material.url(), shader_utils.get_shader_material_url(0, "Material1"))
            self.assertIn(new_material_layering_shader, all_resources)
            self.assertNotIn(material_layering_shader, all_resources)
            self.assertEqual(new_material_layering_shader.url(), shader_utils.get_shader_url(0))

    def test_replace_shader_remove_material(self):
        """Replace a shader (material layering) with a non material layering shader"""
        with resources.new_default_project():
            material_layering_shader = resource_utils.import_and_assign_shader(
                "pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")

            new_shader = sp.resource.import_project_resource(
                resources.get_resource_path("clay.glsl"), sp.resource.Usage.SHADER).identifier()
            ids = {material_layering_shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)

            self.assertUpdateProjectSuccess(result, ids)
            all_resources = sp.resource.list_project_resources()
            self.assertIn(new_shader, all_resources)
            self.assertNotIn(material_layering_shader, all_resources)
            self.assertEqual(new_shader.url(), shader_utils.get_shader_url(0))
            self.assertNotIn(material, all_resources)

    def test_replace_shader_bad_type(self):
        """Replace a shader with a resource of a different type"""
        with resources.new_default_project():
            shader = sp.resource.ResourceID.from_url(shader_utils.get_shader_url(0))
            new_material = resource_utils.import_substance_material(
                "PbrMaterialWithoutHeight.sbsar")
            ids = {shader: new_material}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(shader.url(), shader_utils.get_shader_url(0))
            all_resources = sp.resource.list_project_resources()
            self.assertIn(shader, all_resources)
            self.assertNotIn(new_material, all_resources)

    def test_replace_shader_bad_resource(self):
        """Replace a shader with a dummy resource"""
        with resources.new_default_project():
            shader = sp.resource.ResourceID.from_url(shader_utils.get_shader_url(0))
            ids = {shader: sp.resource.ResourceID("dummy", "resource")}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(shader.url(), shader_utils.get_shader_url(0))
            self.assertIn(shader, sp.resource.list_project_resources())

    def test_replace_shader_material_with_substance_package(self):
        """Replace a shader material with a substance package"""
        with resources.new_default_project():
            resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")
            package = sp.resource.import_project_resource(
                resources.get_resource_path("PbrMaterialWithoutHeight.sbsar"),
                sp.resource.Usage.BASE_MATERIAL).identifier()
            ids = {material: package}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(material.url(), shader_utils.get_shader_material_url(0, "Material1"))
            all_resources = sp.resource.list_project_resources()
            self.assertIn(material, all_resources)
            self.assertNotIn(package, all_resources)

    def test_replace_shader_material_bad_type(self):
        """Replace a material with a resource of a different type"""
        with resources.new_default_project():
            resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")
            new_shader = sp.resource.import_project_resource(
                resources.get_resource_path("clay.glsl"), sp.resource.Usage.SHADER).identifier()
            ids = {material: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(material.url(), shader_utils.get_shader_material_url(0, "Material1"))
            all_resources = sp.resource.list_project_resources()
            self.assertIn(material, all_resources)
            self.assertNotIn(new_shader, all_resources)

    def test_replace_shader_material_bad_resource(self):
        """Replace a material with a dummy resource"""
        with resources.new_default_project():
            resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            material = resource_utils.import_and_assign_material_shader(
                "PbrMaterialStandard.sbsar", "Material1")
            ids = {material: sp.resource.ResourceID("dummy", "resource")}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)
            self.assertEqual(material.url(), shader_utils.get_shader_material_url(0, "Material1"))
            self.assertIn(material, sp.resource.list_project_resources())

    def _import_shader(self, shader_name):
        return sp.resource.import_project_resource(resources.get_resource_path(shader_name),
                                                   sp.resource.Usage.SHADER).identifier()

    def test_replace_shader_uniform_renamed_success(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)
            self.assertUpdateProjectSuccess(result, ids)

    def test_replace_shader_uniform_renamed_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def test_replace_shader_uniform_removed_success(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_removed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)
            self.assertUpdateProjectSuccess(result, ids)

    def test_replace_shader_uniform_removed_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_removed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def test_replace_shader_uniform_type_changed_success(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_type_changed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)
            self.assertUpdateProjectSuccess(result, ids)

    def test_replace_shader_uniform_type_changed_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("clay.glsl")
            new_shader = self._import_shader("auto_update/clay_uniform_type_changed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def test_replace_shader_material_renamed_success(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            new_shader = self._import_shader(
                "auto_update/pbr-material-layering_material_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)
            self.assertUpdateProjectSuccess(result, ids)

    def test_replace_shader_material_renamed_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            new_shader = self._import_shader(
                "auto_update/pbr-material-layering_material_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def test_replace_shader_stack_renamed_success(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            new_shader = self._import_shader("auto_update/pbr-material-layering_stack_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids, True)
            self.assertUpdateProjectSuccess(result, ids)

    def test_replace_shader_stack_renamed_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            new_shader = self._import_shader("auto_update/pbr-material-layering_stack_renamed.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def test_replace_shader_multiple_mismatch_error(self):
        with resources.new_default_project():
            shader = resource_utils.import_and_assign_shader("pbr-material-layering.glsl")
            new_shader = self._import_shader(
                "auto_update/pbr-material-layering_multiple_mismatches.glsl")
            ids = {shader: new_shader}
            result = sp.resource.replace_project_resources(ids)
            self.assertUpdateProjectError(result, ids)

    def _enable_auto_update(self):
        sp.ui.show_main_window()  # ensure the focus is on the application
        _sp.resource.set_auto_update_project(True)

    def test_auto_update_viewversettings_skip_parameters_mismatch(self):
        """Test auto-update on project, only resources without mismatch are updated"""
        with resources.new_default_project():
            with tempfile.TemporaryDirectory() as temp_res_dir:
                dst = Path(temp_res_dir) / 'clay.glsl'
                resources.copy_update(Path(resources.get_resource_path("clay.glsl")), dst)
                shader_id = sp.resource.import_project_resource(
                    str(dst), sp.resource.Usage.SHADER).identifier()
                shader_utils.set_shader_instance(0, shader_id.url())

                resources.copy_update(
                    Path(resources.get_resource_path("auto_update/clay_uniform_renamed.glsl")), dst)

                old_skip_option = _sp.resource.get_skip_parameters_mismatch()
                _sp.resource.set_skip_parameters_mismatch(True)
                events = resources.fiber_execute_and_wait_for_event(
                    self._enable_auto_update, sp.event._UpdateProjectResourcesEnded, 2)
                self.assertTrue(_sp.resource.get_auto_update_project())
                self.assertEqual(len(events), 1)
                project_resources = sp.resource.list_project_resources()
                self.assertIn(shader_id, project_resources)
                self.assertEqual(shader_id.url(), shader_utils.get_shader_url(0))

                _sp.resource.set_skip_parameters_mismatch(old_skip_option)
