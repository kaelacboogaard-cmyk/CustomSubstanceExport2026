##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2022 Adobe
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

"""Test resources class"""

import unittest
import substance_painter.resource
from . import resources


class TestResourceOperators(unittest.TestCase):
    """Test ressource class operators overload"""

    def test_hash_and_equality(self):
        """Test hash and equality operators overload"""
        with resources.new_default_project():
            sbs_package = substance_painter.resource.import_project_resource(
                resources.test_substance_path(), substance_painter.resource.Usage.BASE_MATERIAL)
            image = substance_painter.resource.import_project_resource(
                resources.test_image_path(), substance_painter.resource.Usage.TEXTURE)

            unique_resource_container = set()
            unique_resource_container.add(image)
            unique_resource_container.add(sbs_package)
            # add several times the children
            # (different resource objects that hold the same resource)
            unique_resource_container.update(sbs_package.children())
            unique_resource_container.update(sbs_package.children())
            unique_resource_container.update(sbs_package.children())

            self.assertEqual(len(unique_resource_container), 2 + len(sbs_package.children()))
            self.assertTrue(image in unique_resource_container)
            self.assertTrue(sbs_package in unique_resource_container)
            for child in sbs_package.children():
                self.assertTrue(child in unique_resource_container)


class TestResourcesHierarchy(unittest.TestCase):
    """Test ressources hierarchy"""

    def test_resource_substance_hierarchy(self):
        """Import a substance package and check hierarchy"""
        with resources.new_default_project():
            resource = substance_painter.resource.import_project_resource(
                resources.test_substance_path(), substance_painter.resource.Usage.BASE_MATERIAL)
            self.assertFalse(resource.parent())
            children = resource.children()
            self.assertNotEqual(len(children), 0)
            for child in children:
                self.assertEqual(child.parent(), resource)
                self.assertEqual(len(child.children()), 0)

    def test_resource_image_hierarchy(self):
        """Import an image and check hierarchy"""
        with resources.new_default_project():
            resource = substance_painter.resource.import_project_resource(
                resources.test_image_path(), substance_painter.resource.Usage.TEXTURE)
            self.assertFalse(resource.parent())
            self.assertFalse(resource.children())


class TestResourceProperties(unittest.TestCase):
    """Test ressource properties"""

    def test_resource_type(self):
        """Test resource type"""
        with resources.new_default_project():
            # substances
            sbs_package = substance_painter.resource.import_project_resource(
                resources.test_substance_path(), substance_painter.resource.Usage.BASE_MATERIAL)
            self.assertEqual(sbs_package.type(), substance_painter.resource.Type.SUBSTANCE_PACKAGE)
            for child in sbs_package.children():
                self.assertEqual(child.type(), substance_painter.resource.Type.SUBSTANCE)
            #images
            image = substance_painter.resource.import_project_resource(
                resources.test_image_path(), substance_painter.resource.Usage.TEXTURE)
            self.assertEqual(image.type(), substance_painter.resource.Type.IMAGE)

    def test_resource_substance_internal_properties(self):
        """Test resource substance internal properties, such as label and presets"""
        with resources.new_default_project():
            substance_painter.resource.import_session_resource(
                resources.material_with_presets(), substance_painter.resource.Usage.BASE_MATERIAL)
            substance_with_presets = substance_painter.resource.search("MaterialMultiplePreset")[0]
            props = substance_with_presets.internal_properties()

            self.assertEqual(props['author'], 'Substance3d')
            self.assertEqual(props['authorUrl'],
                             'https://www.adobe.com/products/substance3d-painter.html')
            self.assertEqual(props['category'], 'Test')
            self.assertEqual(props['description'], 'Test material with presets')
            self.assertEqual(props['identifier'], 'MaterialMultiplePreset')
            self.assertTrue('imageInputs' in props['inputs'])
            self.assertEqual(len(props['inputs']['imageInputs']), 0)
            self.assertEqual(props['label'], 'MaterialMultiplePreset')
            self.assertEqual(len(props['outputs']), 6)
            self.assertEqual(len(props['presets']), 2)
            for preset in props['presets']:
                self.assertEqual(preset['description'], '')
                self.assertTrue(preset['label'] == 'red' or preset['label'] == 'blue')
            self.assertEqual(props['type'], 'material')
