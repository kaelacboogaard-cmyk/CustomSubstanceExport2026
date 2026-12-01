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

"""
OpenPBR + USD export round-trip engine test.

Opens an .spp, switches to OpenPBR, saves the viewport, exports textures with
exportUSD in a temp directory, creates a new project from the
exported USD (new project with default settings),
saves the viewport again, then compares the two viewports.
If mean error exceeds the threshold, a diff image is written.

Project creation settings:
- if asset name contains {udim, uvtile}, project is created with UvTile workflow
"""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import automated_tests
import substance_painter as sp
import _substance_painter as _sp
import _substance_painter.display as _disp

from substance_painter import export, resource

from .common import Metric

_VIEWPORT_RES = 512
# Same as scripts/regression_tests/plugins/startup/regression_tests.py _THRESHOLD
# and painter_engine_tests TestWidget.DIFF_THRESHOLD
_VIEWPORT_COMPARE_THRESHOLD = 0.005

# Predefined export preset (shelf name as returned by list_predefined_export_presets)
_EXPORT_PRESET_NAME = "Document channels + Normal + AO (No Alpha)"

_DEBUG_KEEP_USD = False


def test_name():
    """Returns test name."""
    return "OpenPBR + USD export round-trip (viewport before vs after new project from USD)"


def skip_asset(path: pathlib.Path):
    return path.suffix.lower() != ".spp"


def _openpbr_target_url() -> str:
    return resource.ResourceID("starter_assets", "open-pbr").url()

def _pick_predefined_export_preset_url() -> str:
    presets = export.list_predefined_export_presets()
    for p in presets:
        if p.name == _EXPORT_PRESET_NAME:
            return p.url
    raise RuntimeError(
        f"predefined export preset not found: {_EXPORT_PRESET_NAME!r}; "
        f"have {len(presets)} preset(s)")


def _build_export_config(export_dir: pathlib.Path) -> dict:
    export_list = [{"rootPath": ts.name()} for ts in sp.textureset.all_texture_sets()]
    return {
        "defaultExportPreset": _pick_predefined_export_preset_url(),
        "exportList": export_list,
        "exportMeshTessellation": False,
        "exportParameters": [{
            "filter": {},
            "parameters": {
                "dilationDistance": 16,
                "paddingAlgorithm": "infinite",
            },
        }],
        "exportPath": str(export_dir.resolve()),
        "exportPresets": [],
        "exportShaderParams": False,
        "exportUSD": True,
    }


def _resolve_main_usd_path(export_dir: pathlib.Path, project_name: str | None,
                          asset_stem: str) -> pathlib.Path:
    name = project_name or asset_stem
    candidates = [
        export_dir / f"{name}.usd",
        export_dir / f"{name}.sbspt.usd",
    ]
    for c in candidates:
        if c.is_file():
            return c.resolve()
    # Fallback: root-stage .usd under export_dir (skip e.g. *.geo.usd geometry files)
    for p in sorted(export_dir.glob("*.usd")):
        if ".geo." in p.name:
            continue
        return p.resolve()
    raise FileNotFoundError(
        f"could not find main USD under {export_dir} for project name {name!r}")


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    before_path = output_path / f"{asset.stem}_viewport_A.bmp"
    after_path = output_path / f"{asset.stem}_viewport_B.bmp"
    diff_path = output_path / f"{asset.stem}_viewport_diff.png"

    tmp = pathlib.Path("/tmp") / "sp_usd_openpbr" / asset.stem
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        export_dir = tmp
        export_dir.mkdir(parents=True, exist_ok=True)

        resolved_usd: pathlib.Path | None = None

        with automated_tests.resources.open_project(str(asset)):
            if not sp.project.is_in_edition_state():
                raise RuntimeError("not in edition state")

            # reset display settings so we are consistent with next import (our USD export does not transfer display settings)
            _disp.reset_display_settings()

            _disp.save_viewport(str(before_path), _VIEWPORT_RES, _VIEWPORT_RES, False)

            cfg = _build_export_config(export_dir)
            export_result = export.export_project_textures(cfg)
            if export_result.status != export.ExportStatus.Success:
                raise RuntimeError(
                    f"export failed: {export_result.status} {export_result.message}")

            proj_name = sp.project.name()
            resolved_usd = _resolve_main_usd_path(export_dir, proj_name, asset.stem)

        if resolved_usd is None:
            raise RuntimeError("internal error: USD path not resolved")

        # New project from USD: use explicit new-project defaults (not the prior .spp session).
        # OpenGL normal maps match Painter's default for new projects; UsdSettings() = dialog defaults.
        asset_name_lower = asset.name.lower()
        workflow = (
            sp.project.ProjectWorkflow.UVTile
            if ("udim" in asset_name_lower or "uvtile" in asset_name_lower)
            else None
        )
        starter_assets_path = pathlib.Path(sp.resource.Shelf("starter_assets").path())
        openpbr_base_template = str(starter_assets_path / "templates" / "OpenPBR - Base.spt")
        sp.project.create(
            mesh_file_path=str(resolved_usd),
            template_file_path=openpbr_base_template,
            settings=sp.project.Settings(
                normal_map_format=sp.project.NormalMapFormat.OpenGL,
                mesh_settings=sp.project.UsdSettings(),
                project_workflow=workflow,
            ),
        )
        automated_tests.resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 30.0)

        _disp.reset_display_settings()
        _disp.save_viewport(str(after_path), _VIEWPORT_RES, _VIEWPORT_RES, False)

        mae = _sp.surfaces.compare_images(
            str(before_path),
            str(after_path),
            str(diff_path),
            _VIEWPORT_COMPARE_THRESHOLD,
        )

        if mae <= _VIEWPORT_COMPARE_THRESHOLD:
            after_path.unlink(missing_ok=True)
            diff_path.unlink(missing_ok=True)

        _sp.fiber.run_from_main(sp.project.close)

        metrics = [
            Metric(name="viewport_mae", value=mae, value_unit=""),
        ]
        return metrics
    finally:
        if _DEBUG_KEEP_USD:
            print(f"[DEBUG] USD files kept in: \n{tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
