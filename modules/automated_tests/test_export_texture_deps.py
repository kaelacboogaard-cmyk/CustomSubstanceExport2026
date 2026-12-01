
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

"""Test export textures."""

import json
import pathlib
import unittest
import _substance_painter as _sp
import substance_painter as sp

from pathlib import Path
from tempfile import TemporaryDirectory

from . import resources

class TestExportTextureAndDeps(unittest.TestCase):
    """Test export textures and their dependencies."""

    @classmethod
    def setUpClass(cls):
        _sp.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)

        cls.ts = sp.textureset.all_texture_sets()[0]
        cls.stack = cls.ts.all_stacks()[0]
        cls.stack.add_channel(sp.textureset.ChannelType.AO, sp.textureset.ChannelFormat.L8);
        # Resource that should not interact with any export (except for View_2D)
        cls.resource_inert = sp.resource.import_project_resource(
            resources.test_signedimage_path(), sp.resource.Usage.TEXTURE).identifier()
        cls.resource_signed_vectorial = sp.resource.import_project_resource(
            resources.test_signedvectorial_path(), sp.resource.Usage.TEXTURE).identifier()
        cls.resource_1 = sp.resource.import_project_resource(
            resources.get_resource_path("test_image.png"), sp.resource.Usage.TEXTURE).identifier()
        cls.resource_2 = sp.resource.import_project_resource(
            resources.get_resource_path("test_image_2.png"), sp.resource.Usage.TEXTURE).identifier()
        cls.resource_3 = sp.resource.import_project_resource(
            resources.get_resource_path("test_image_3.png"), sp.resource.Usage.TEXTURE).identifier()


    @classmethod
    def tearDownClass(cls):
        _sp.fiber.run_from_main(sp.project.close)


    def setUp(self):
        self.output_path = TemporaryDirectory(delete=False)
        pos = sp.layerstack.InsertPosition.from_textureset_stack(self.stack)
        # This fill layer should not appear as dependency in any of the below exports (except for View_2D)
        self.fill_base = sp.layerstack.insert_fill(pos)
        self.fill_base.set_source(sp.textureset.ChannelType.Roughness, self.resource_inert)
        # Use these fills for resources other than resource_inert
        self.fill_1 = sp.layerstack.insert_fill(pos)
        self.fill_2 = sp.layerstack.insert_fill(pos)
        self.fill_3 = sp.layerstack.insert_fill(pos)


    def tearDown(self):
        sp.layerstack.delete_node(self.fill_3)
        sp.layerstack.delete_node(self.fill_2)
        sp.layerstack.delete_node(self.fill_1)
        sp.layerstack.delete_node(self.fill_base)
        pass


    def _make_config(self, rootPath, mapType, mapName):
        maps = [{
            'channels': [{
                'destChannel': 'R',
                'srcChannel': 'R',
                'srcMapName': mapName,
                'srcMapType': mapType,
                'srcPath': ''
            }, {
                'destChannel': 'G',
                'srcChannel': 'G',
                'srcMapName': mapName,
                'srcMapType': mapType,
                'srcPath': ''
            }, {
                'destChannel': 'B',
                'srcChannel': 'B',
                'srcMapName': mapName,
                'srcMapType': mapType,
                'srcPath': ''
            }],
            'fileName': 'map',
            'parameters': {
                'fileFormat': 'png',
                'bitDepth': '8',
                'dithering': False
            }
        }]

        preset = {"name": "Preset", "maps": maps}

        export_config = {
            "defaultExportPreset": preset['name'],
            "exportList": [{ "rootPath": rootPath } ],
            "exportMeshTessellation": False,
            "exportParameters": [{
                "filter": {},
                "parameters": { "dilationDistance": 16, "paddingAlgorithm": "infinite" }
            }],
            "exportPath": self.output_path.name,
            "exportPresets": [preset],
            "exportShaderParams": False,
            "exportUSD": False
        }

        return (export_config, Path(self.output_path.name)/'map.png')


    def _test_export_single_map(self, mapType, mapName, expected_deps, rootPath='cymourai'):
        export_config, expected_file = self._make_config(rootPath, mapType, mapName)

        (status, _, textures, texture_and_deps) = _sp.export.export_project_textures_with_deps(
            json.dumps(export_config))

        self.assertEqual(status, sp.export.ExportStatus.Success)
        self.assertIsNotNone(textures)
        self.assertEqual(len(textures), 1)
        self.assertIsNotNone(texture_and_deps)
        self.assertEqual(len(texture_and_deps), 1)

        map_file, deps = next(iter(texture_and_deps.items()))
        self.assertEqual(Path(map_file), expected_file)
        self.assertEqual(deps, expected_deps)


    def test_export_normal_combined(self):
        """ Test export normal combined """
        expected_deps = {
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Normal).url(),
        }
        self._test_export_single_map('virtualMap', 'Normal_OpenGL', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.Height, self.resource_2)
        self.fill_2.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)

        expected_deps = {
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Normal).url(),
            self.resource_2.url()
        }
        self._test_export_single_map('virtualMap', 'Normal_OpenGL', expected_deps)


    def test_export_AO_mixed(self):
        """ Test export AO mixed """
        expected_deps = {
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.AO).url(),
        }
        self._test_export_single_map('virtualMap', 'AO_Mixed', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.AO, self.resource_2)
        self.fill_2.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)

        expected_deps = {
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.AO).url(),
            self.resource_2.url()
        }
        self._test_export_single_map('virtualMap', 'AO_Mixed', expected_deps)


    def test_export_2D_view(self):
        """ Test export 2D view """

        cymyurai_maps = {
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.ID).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Normal).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Position).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.WorldSpaceNormal).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Curvature).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.Thickness).url(),
            self.ts.get_mesh_map_resource(sp.textureset.MeshMapUsage.AO).url()
        }
        expected_deps = {
            *cymyurai_maps,
            self.resource_inert.url()
        }
        self._test_export_single_map('virtualMap', 'View_2D', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        self.fill_2.set_source(sp.textureset.ChannelType.AO, self.resource_2)
        self.fill_3.set_source(sp.textureset.ChannelType.Metallic, self.resource_3)

        expected_deps = {
            *cymyurai_maps,
            self.resource_inert.url(),
            self.resource_1.url(),
            self.resource_2.url(),
            self.resource_3.url()
        }
        self._test_export_single_map('virtualMap', 'View_2D', expected_deps)


    def test_export_diffuse(self):
        """ Test export Diffuse virtual map """
        expected_deps = set()
        self._test_export_single_map('virtualMap', 'Diffuse', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        self.fill_2.set_source(sp.textureset.ChannelType.AO, self.resource_2)
        self.fill_3.set_source(sp.textureset.ChannelType.Metallic, self.resource_3)

        expected_deps = {
            self.resource_1.url(),
            self.resource_3.url()
        }
        self._test_export_single_map('virtualMap', 'Diffuse', expected_deps)


    def test_export_mesh_normal(self):
        """ Test export mesh normal """
        expected_deps = {
            self.stack.material().get_mesh_map_resource(sp.textureset.MeshMapUsage.Curvature).url()
        }
        self._test_export_single_map('meshMap', 'Curvature', expected_deps)


    def test_export_document_channel(self):
        """ Test export document channel """
        expected_deps = set()
        self._test_export_single_map('documentMap', 'BaseColor', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        expected_deps = {
            self.resource_1.url(),
        }
        self._test_export_single_map('documentMap', 'BaseColor', expected_deps)


    def test_export_mask_combined(self):
        """ Test export mask combined of a layer """
        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)

        expected_deps = {
            self.resource_1.url(),
        }
        self._test_export_single_map('maskCombined', 'BaseColor', expected_deps, self.fill_1.uid())

        self.fill_1.add_mask(sp.layerstack.MaskBackground.White)
        insert_position = sp.layerstack.InsertPosition.inside_node(
            self.fill_1, sp.layerstack.NodeStack.Mask)
        mask_fill = sp.layerstack.insert_fill(insert_position)
        mask_fill.set_source(None, self.resource_3)

        expected_deps = {
            self.resource_1.url(),
            self.resource_3.url()
        }
        self._test_export_single_map('maskCombined', 'BaseColor', expected_deps, self.fill_1.uid())


    # When this test can be enabled, all the fill_1, fill_2 and fill_3 defined above can be merged into one.
    @unittest.skip("Bug: having more sources set on the same fill makes depending on one being a dependency of all the others")
    def test_export_document_channel_all_sources_on_one_fill(self):
        """ Test export document channel with all sources set on one fill"""
        expected_deps = set()
        self._test_export_single_map('documentMap', 'Height', expected_deps)

        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        self.fill_1.set_source(sp.textureset.ChannelType.Height, self.resource_2)
        expected_deps = {
            self.resource_2.url()
        }
        self._test_export_single_map('documentMap', 'Height', expected_deps)


    # This test is to show that the above test passes if no source is set on the exported channel.
    def test_export_document_channel_source_another(self):
        """ Test export document channel - other than the one with a source"""
        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        expected_deps = set()
        self._test_export_single_map('documentMap', 'Height', expected_deps)


    def test_export_signed_ingredient_has_credential(self):
        """Exported texture acquires credentials when a signed resource is an ingredient"""
        # fill_base (set up in setUp) assigns resource_inert (signed) to the Roughness channel.
        export_config, output_file = self._make_config('cymourai', 'documentMap', 'Roughness')
        status, _, _, _ = _sp.export.export_project_textures_with_deps(
            json.dumps(export_config))
        self.assertEqual(status, sp.export.ExportStatus.Success)
        _sp.resource.assert_credential(str(output_file), 2)


    def test_export_unsigned_ingredient_has_no_credential(self):
        """Exported texture has no credentials when all ingredients are unsigned"""
        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_1)
        export_config, output_file = self._make_config('cymourai', 'documentMap', 'BaseColor')
        status, _, _, _ = _sp.export.export_project_textures_with_deps(
            json.dumps(export_config))
        self.assertEqual(status, sp.export.ExportStatus.Success)
        _sp.resource.assert_credential(str(output_file), 0)


    def test_export_signed_vectorial_ingredient_has_credential(self):
        """Exported texture acquires credentials when a signed vectorial resource is an ingredient"""
        self.fill_1.set_source(sp.textureset.ChannelType.BaseColor, self.resource_signed_vectorial)
        export_config, output_file = self._make_config('cymourai', 'documentMap', 'BaseColor')
        status, _, _, _ = _sp.export.export_project_textures_with_deps(
            json.dumps(export_config))
        self.assertEqual(status, sp.export.ExportStatus.Success)
        _sp.resource.assert_credential(str(output_file), 2)
