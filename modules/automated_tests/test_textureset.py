##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2020 Adobe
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

"""Test textureset module."""

import sys
import unittest

import substance_painter.exception
import substance_painter.textureset

from . import resources


class TestUVTile(unittest.TestCase):
    """Test UV Tiles functionnalities."""

    def test_project_closed_exception(self):
        """Test that an exception is raised when no project is opened."""
        with resources.new_default_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            first_ts.all_uv_tiles()
        with self.assertRaises(substance_painter.exception.ProjectError):
            first_ts.all_uv_tiles()

    def test_default_project_no_uv_tiles(self):
        """Test that the default project does not contains uvtiles."""
        with resources.new_default_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            self.assertEqual(first_ts.all_uv_tiles(), [])

    def test_uv_tiles_project_list(self):
        """Test that the uv tiles project returns the uv tiles list in proper order."""
        with resources.new_uv_tiles_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            expected = [
                substance_painter.textureset.UVTile(*tile, first_ts.material_id)
                for tile in [(0, 0), (1, 0), (0, 1), (1, 1)]
            ]
            self.assertEqual(first_ts.all_uv_tiles(), expected)

    def test_uv_tiles_meshes(self):
        """Test that the uv tiles is correctly linked with its meshes."""
        with resources.new_uv_tiles_multiple_meshes_project():
            texture_set = substance_painter.textureset.TextureSet.from_name("Material")
            self.assertEqual(texture_set.all_mesh_names(), ["Cube1", "Cube2", "Cube3", "Cube4"])
            tile00 = substance_painter.textureset.UVTile(0, 0, texture_set.material_id)
            self.assertEqual(tile00.all_mesh_names(), ["Cube2"])
            tile10 = substance_painter.textureset.UVTile(1, 0, texture_set.material_id)
            self.assertEqual(tile10.all_mesh_names(), ["Cube3", "Cube4"])
            tile01 = substance_painter.textureset.UVTile(0, 1, texture_set.material_id)
            self.assertEqual(tile01.all_mesh_names(), ["Cube1"])

    def test_textureset_name(self):
        """Test textureset name edition."""
        with resources.new_default_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            self.assertEqual(first_ts.name, "cymourai")

            name = "toto"
            first_ts.name = name
            self.assertEqual(first_ts.name, name)

    def test_textureset_description(self):
        """Test textureset description edition."""
        with resources.new_default_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            self.assertEqual(first_ts.description, "")

            descr = "toto"
            first_ts.description = descr
            self.assertEqual(first_ts.description, descr)

    def test_uvtile_name(self):
        """Test uvtile name edition."""
        with resources.new_uv_tiles_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            first_tile = first_ts.uv_tile(0, 0)
            self.assertEqual(first_tile.name, "")

            name = "toto"
            first_tile.name = name
            self.assertEqual(first_tile.name, name)

    def test_uvtile_description(self):
        """Test uvtile description edition."""
        with resources.new_uv_tiles_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            first_tile = first_ts.uv_tile(0, 0)
            self.assertEqual(first_tile.description, "")

            descr = "toto"
            first_tile.description = descr
            self.assertEqual(first_tile.description, descr)

    def test_ts_name_validity(self):
        """Test that invalid textureset names are rejected."""
        substance_painter.project.create(mesh_file_path=resources.test_2_ts_mesh_path())
        with resources.wait_project_ready():
            ts0 = substance_painter.textureset.all_texture_sets()[0]
            ts1 = substance_painter.textureset.all_texture_sets()[1]
            self.assertRaises(ValueError, ts0.__setattr__, "name", "toto:")
            ts0.name = "toto"
            self.assertRaises(ValueError, ts1.__setattr__, "name", "toto")
            ts0.name = ""

    def test_uvtile_name_validity(self):
        """Test that invalid uvtile names are rejected."""
        with resources.new_uv_tiles_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            first_tile = first_ts.uv_tile(0, 0)
            second_tile = first_ts.uv_tile(1, 0)
            self.assertRaises(ValueError, first_tile.__setattr__, "name", "toto:")
            first_tile.name = "toto"
            self.assertRaises(ValueError, second_tile.__setattr__, "name", "toto")
            first_tile.name = ""

    def test_ts_original_name(self):
        """Test that textureset original name can be retrieved."""
        with resources.new_default_project():
            first_ts = substance_painter.textureset.all_texture_sets()[0]
            self.assertEqual(first_ts.name, "cymourai")
            self.assertEqual(first_ts.original_name, "cymourai")
            first_ts.name = "toto"
            self.assertEqual(first_ts.name, "toto")
            self.assertEqual(first_ts.original_name, "cymourai")
