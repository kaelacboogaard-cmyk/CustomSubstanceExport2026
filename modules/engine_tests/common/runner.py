"""
Engine tests runner
"""
from __future__ import annotations

import logging
import os
import pathlib
import time

import _substance_painter

from dataclasses import replace
from fnmatch import fnmatch
from .types import (
    RUNTIME_INFOS_FILENAME,
    METRICS_DEFAULT_FILENAME,
    RESULTS_DEFAULT_FILENAME,
    JUNIT_REPORT_DEFAULT_FILENAME,
    Metric,
    Result,
    get_manifest,
    get_assets_from_manifest,
    save_runtime_infos,
    walk_asset_dir,
)
from . import test_id

logger = logging.getLogger(__name__)


def _list_directory_files(path):
    excluded = (
        RUNTIME_INFOS_FILENAME,
        METRICS_DEFAULT_FILENAME,
        RESULTS_DEFAULT_FILENAME,
        JUNIT_REPORT_DEFAULT_FILENAME,
        ".spp.painter_lock",
    )
    res = []
    for root, dirs, files in os.walk(path):
        for file in files:
            if not file.startswith('.') and not file.endswith(excluded):
                relative_path = os.path.relpath(os.path.join(root, file), path)
                res.append(relative_path)
    return sorted(res)


def _clean_path(path):
    # use '/' on all platforms
    return str(path).replace(os.path.sep, '/')


class TestsRunner:

    def __init__(self, assets_path, references_path, outputs_path, diffs_path):
        self._assets_path = pathlib.Path(assets_path).resolve() if assets_path else None
        self._references_path = pathlib.Path(references_path).resolve() if references_path else None
        self._outputs_path = pathlib.Path(outputs_path).resolve() if outputs_path else None
        self._diffs_path = pathlib.Path(diffs_path).resolve() if diffs_path else None
        self._manifest = get_manifest(self._assets_path) if assets_path else None

    def _ensure_output_path_exists(self, test, asset):
        relpath = asset.parent.relative_to(self._assets_path)
        path = pathlib.Path(self._outputs_path / test_id(test) / relpath)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _skip_asset(self, test, asset):
        if hasattr(test, "skip_asset"):
            return test.skip_asset(asset)
        return False

    def _crawl_assets(self, test, assets):
        excluded = ("README.txt", ".csv", ".spp.painter_lock")

        if assets:
            filenames = walk_asset_dir(assets)
        else:
            filenames = get_assets_from_manifest(self._manifest, self._assets_path, test_id(test))

        for f in filenames:
            if f.name.endswith(excluded):
                continue
            if self._skip_asset(test, f):
                logger.info(f"skipping '{f}'")
                continue
            yield f

    def _get_results(self, scenario, relpath):
        outs = frozenset(_list_directory_files(self._outputs_path / scenario / relpath))

        def inner(f):
            return Result(name=_clean_path(relpath / f),
                          scenario=scenario,
                          ref_path=None,
                          out_path=_clean_path(scenario / relpath / f),
                          diff_path=None,
                          result=0.0)

        res = [inner(pathlib.Path(f)) for f in outs]

        return res

    def _compare_results(self, scenario, relpath, threshold):
        refs = frozenset(_list_directory_files(self._references_path / scenario / relpath))
        outs = frozenset(_list_directory_files(self._outputs_path / scenario / relpath))

        def compare_result(f):
            ref = os.path.join(self._references_path, scenario, relpath, f)
            out = os.path.join(self._outputs_path, scenario, relpath, f)
            diff = os.path.join(self._diffs_path, scenario, relpath, f)
            res = _substance_painter.surfaces.compare_images(ref, out, diff, threshold)
            return Result(name=_clean_path(relpath / f),
                          scenario=scenario,
                          ref_path=_clean_path(scenario / relpath / f),
                          out_path=_clean_path(scenario / relpath / f),
                          diff_path=_clean_path(scenario / relpath /
                                                f) if res > threshold else None,
                          result=res)

        res = [compare_result(pathlib.Path(f)) for f in refs & outs]

        def no_out_result(f):
            return Result(name=_clean_path(relpath / f),
                          scenario=scenario,
                          ref_path=_clean_path(scenario / relpath / f),
                          out_path=None,
                          diff_path=None,
                          result=10.0)

        ref_only = [no_out_result(pathlib.Path(f)) for f in refs - outs]

        def no_ref_result(f):
            return Result(name=_clean_path(relpath / f),
                          scenario=scenario,
                          ref_path=None,
                          out_path=_clean_path(scenario / relpath / f),
                          diff_path=None,
                          result=10.0)

        out_only = [no_ref_result(pathlib.Path(f)) for f in outs - refs]

        return res + ref_only + out_only

    def _test_setup(self, test):
        if hasattr(test, "test_setup"):
            return test.test_setup()
        return None

    def _test_teardown(self, test, prev_state):
        if hasattr(test, "test_teardown"):
            test.test_teardown(prev_state)

    def run_tests(self, tests, assets=None, threshold=None):
        """
        """
        save_runtime_infos(self._outputs_path)
        for test in tests:
            logger.info(f"Test {test.test_name()}:")
            state = self._test_setup(test)
            for asset in self._crawl_assets(test, assets):
                logger.info(f"Asset '{asset}'")
                path = self._ensure_output_path_exists(test, asset)
                t = time.process_time()
                metrics = test.run_tests(asset, path) or []
                elapsed_time = time.process_time() - t
                metrics.append(Metric(name='total_time', value=elapsed_time, value_unit='s'))

                scenario = test_id(test)
                relpath = asset.parent.relative_to(self._assets_path)
                if threshold is None:
                    results = self._get_results(scenario, relpath)
                else:
                    results = self._compare_results(scenario, relpath, threshold)
                metrics = [replace(m, scenario=scenario, asset=str(relpath)) for m in metrics]

                yield (results, metrics)

                logger.info(f"Asset '{asset}' done ({elapsed_time:.3f}s)")
            self._test_teardown(test, state)

    @staticmethod
    def _scenario_from_path(f):
        return str(f.parents[-2]) if len(f.parents) > 1 else ""

    @staticmethod
    def _asset_from_path(f):
        return str(f.parents[0].name) if len(f.parents) > 0 else ""

    def compare_results(self, threshold, exclusive_scenario, exclusive_assets):
        """
        :param float threshold: the OK vs KO diff threshold
        :param set[str] exclusive_scenario: all tests not driven by a scenario present in this list will be ignored
        :param set[str] exclusive_assets: all scenarios not run on an asset present in this list will be ignored
        """
        if not all((self._references_path, self._outputs_path, self._diffs_path)):
            return None

        def filter_file(fstr):
            f = pathlib.Path(fstr)
            if exclusive_scenario and TestsRunner._scenario_from_path(f) not in exclusive_scenario:
                return False
            if exclusive_assets and TestsRunner._asset_from_path(f) not in exclusive_assets:
                return False
            return True

        def compare_result(fstr):
            f = pathlib.Path(fstr)
            scenario = TestsRunner._scenario_from_path(f)
            ref = os.path.join(self._references_path, f)
            out = os.path.join(self._outputs_path, f)
            diff = os.path.join(self._diffs_path, f)
            res = _substance_painter.surfaces.compare_images(ref, out, diff, threshold)
            return Result(name=_clean_path(f.relative_to(scenario)),
                          scenario=scenario,
                          ref_path=_clean_path(f),
                          out_path=_clean_path(f),
                          diff_path=_clean_path(f) if res > threshold else None,
                          result=res)

        def no_output_result(fstr):
            f = pathlib.Path(fstr)
            scenario = TestsRunner._scenario_from_path(f)
            return Result(name=_clean_path(f.relative_to(scenario)),
                          scenario=scenario,
                          ref_path=_clean_path(f),
                          out_path=None,
                          diff_path=None,
                          result=1+threshold)

        def no_ref_result(fstr):
            f = pathlib.Path(fstr)
            scenario = TestsRunner._scenario_from_path(f)
            return Result(name=_clean_path(f.relative_to(scenario)),
                          scenario=scenario,
                          ref_path=None,
                          out_path=_clean_path(f),
                          diff_path=None,
                          result=1+threshold)

        refs = frozenset(_list_directory_files(self._references_path))
        outs = frozenset(_list_directory_files(self._outputs_path))

        res = [compare_result(f) for f in (refs & outs) if filter_file(f)]
        ref_only = [no_output_result(f) for f in (refs - outs) if filter_file(f)]
        out_only = [no_ref_result(f) for f in (outs - refs) if filter_file(f)]

        return res + ref_only + out_only

    def merge_and_save_metrics(self, metrics, path=None):
        """
        """
        path = path or self._outputs_path
        old_metrics = Metric.load(path)
        new_metrics = {}
        for met in metrics:
            key = (met.scenario, met.asset, met.name)
            new_metrics[key] = met
        for met in old_metrics:
            key = (met.scenario, met.asset, met.name)
            if key not in new_metrics:
                new_metrics[key] = met
        Metric.save(self._outputs_path, list(new_metrics.values()))
