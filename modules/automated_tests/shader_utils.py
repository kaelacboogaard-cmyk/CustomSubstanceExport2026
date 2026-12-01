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

import substance_painter as sp

# Note: currently shaders are not exposed in the Python API, so we need to use the JS API instead


def list_shader_urls():
    """List all shader urls used in the project"""
    js_shader_instances = 'alg.shaders.instances()'
    shaders = sp.js.evaluate(js_shader_instances)
    return [shader['url'] for shader in shaders]


def get_shader_url(id):
    """Get a shader instance in the project"""
    js_shader_instances = 'alg.shaders.instances()'
    shaders = sp.js.evaluate(js_shader_instances)
    return shaders[id]['url']


def set_shader_instance(id, url):
    """Set a shader instance in the project"""
    js_set_shader_instance = f'alg.shaders.updateShaderInstance({id}, "{url}")'
    sp.js.evaluate(js_set_shader_instance)


def list_shader_materials(shader_id):
    """List all materials used in a shader"""
    js_shader_materials = f'alg.shaders.materials({shader_id})'
    materials = sp.js.evaluate(js_shader_materials)
    return {key: materials[key]["value"] for key in materials}


def get_shader_material_url(shader_id, material_name):
    """Get a shader material (material layering))"""
    return list_shader_materials(shader_id)[material_name]


def set_shader_material(shader_id, material_name, url):
    """Set a shader material (material layering))"""
    js_set_shader_material = f'alg.shaders.setParameters({shader_id}, {{ "{material_name}": "{url}" }})'
    sp.js.evaluate(js_set_shader_material)
