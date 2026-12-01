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

import json
import pathlib

import substance_painter as sp
import _substance_painter.project as _project

from PySide6 import QtCore

COMMON_PARAMS_KEY = "common"
CURVATURE_METHOD_KEY = "curvature_method"
PARAM_FILE_ENDING = "scenario.json"

def _sanitize_resource_list(resource_list: str, resource_folder: pathlib.Path):
    resources = resource_list.split('|')
    def sanitize(name: str):
        if not name:
            return None

        path = pathlib.Path(name)
        if name.startswith("file://"):
            path = pathlib.Path(name[7:])
        if path.is_absolute() and path.exists():
            return QtCore.QUrl.fromLocalFile(path.resolve()).toString()
        elif resource_folder.joinpath(path).exists():
            return QtCore.QUrl.fromLocalFile(resource_folder.joinpath(path).resolve()).toString()
        else:
            raise RuntimeError(f"couldn't load given mesh {path}")

    resources = [sanitized for x in resources if (sanitized := sanitize(x)) is not None]
    return '|'.join(resources)

def apply_baking_parameters(user_params: dict, resource_folder: pathlib.Path):
    """
    Apply the given python dictionary to the current baking setup.
    """
    sp.baking.unlink_all_common_parameters()
    for _, usage_value in sp.textureset.MeshMapUsage.__entries.items():
        sp.baking.unlink_all(usage_value[0])

    for ts in sp.textureset.all_texture_sets():
        sp.baking.BakingParameters.from_texture_set(ts).set_textureset_enabled(False)

    for txsets, bag in user_params.items():
        for ts in txsets.split(','):
            try:
                ts_param = sp.baking.BakingParameters.from_texture_set_name(ts.strip())
            except Exception:
                ts_param = None
            if ts_param is None:
                continue

            ts_param.set_textureset_enabled(True)
            ts_param.set_enabled_bakers([])

            ts_param.set_curvature_method(
                sp.baking.CurvatureMethod(bag.get(CURVATURE_METHOD_KEY, 0)))
            result = {}
            for baker, values in bag.items():
                if baker == CURVATURE_METHOD_KEY:
                    continue

                if baker == COMMON_PARAMS_KEY:
                    ts_common = ts_param.common()
                    for name, value in values.items():
                        if name == "HipolyMesh" or name == "CageMesh":
                            value = _sanitize_resource_list(value, resource_folder)
                        result[ts_common[name]] = value
                else:
                    usage = sp.textureset.MeshMapUsage.__entries[baker][0]
                    ts_param.set_baker_enabled(usage, True)
                    ts_baker = ts_param.baker(usage)
                    for name, value in values.items():
                        result[ts_baker[name]] = value
            ts_param.set(result)


def save_baking_parameters(filename: pathlib.Path):
    """
    Save the current baker configuration at the given location as a json file.
    """
    loading_options = _project.project_loading_options()
    all_params = {}
    all_params['normal_map_format'] = loading_options.get('normal_map_format',
                                                          sp.project.NormalMapFormat.OpenGL).value
    all_params['project_workflow'] = loading_options.get('project_workflow',
                                                         sp.project.ProjectWorkflow.Default).value
    all_params['tangent_space_mode'] = loading_options.get('normal_map_format',
                                                           sp.project.TangentSpace.PerVertex).value
    for ts in sp.textureset.all_texture_sets():
        params = sp.baking.BakingParameters.from_texture_set(ts)
        if not params.is_textureset_enabled():
            continue

        tsdict = {}
        tsdict[COMMON_PARAMS_KEY] = {k: v.value() for k, v in params.common().items()}
        tsdict[CURVATURE_METHOD_KEY] = params.get_curvature_method().value
        for baker in params.get_enabled_bakers():
            tsdict[baker.name] = {k: v.value() for k, v in params.baker(baker).items()}

        all_params[ts.name] = tsdict

    jsoncontent = json.dumps(all_params, indent=2)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(jsoncontent)
