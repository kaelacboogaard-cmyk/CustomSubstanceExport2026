"""
Engine tests types
"""
from __future__ import annotations

import csv
import dataclasses
import fnmatch
import glob
import json
import logging
import os
import pathlib
import platform
import types

import substance_painter as sp
import _substance_painter as _sp

from tempfile import NamedTemporaryFile
from typing import Any
from _substance_tests import junit

logger = logging.getLogger(__name__)

RUNTIME_INFOS_FILENAME = "runtime_infos.json"
METRICS_DEFAULT_FILENAME = "metrics.csv"
RESULTS_DEFAULT_FILENAME = "results.csv"
JUNIT_REPORT_DEFAULT_FILENAME = "regression-tests.xml"
MANIFEST_ENVVAR = "SUBSTANCE_PAINTER_REGRESSION_MANIFEST"


def test_id(module_or_name) -> str:
    """Return the test id from a module or a module name."""
    if isinstance(module_or_name, str):
        name = module_or_name
    elif isinstance(module_or_name, types.ModuleType):
        name = module_or_name.__name__
    else:
        raise TypeError("test_id(str|Module) called with wrong parameters")
    return name.split('.', 1)[-1]


@dataclasses.dataclass(frozen=True)
class Platform:
    name: str = dataclasses.field(default_factory=str)
    arch: str = dataclasses.field(default_factory=str)

    def fnmatch(self, system_name, system_arch):
        return fnmatch.fnmatch(system_name, self.name) and fnmatch.fnmatch(system_arch, self.arch)


@dataclasses.dataclass(frozen=True)
class Rule:
    pattern: str = dataclasses.field(default_factory=str)
    platforms: list = dataclasses.field(default_factory=list)

    def is_exclusive(self):
        return self.pattern.startswith('!')

    @property
    def path(self):
        if self.is_exclusive():
            return self.pattern[1:]
        return self.pattern


@dataclasses.dataclass(frozen=True)
class Manifest:
    rules: dict[str, list[Rule]] = dataclasses.field(default_factory=dict)


def _get_manifest_path(path: str) -> str:
    if MANIFEST_ENVVAR in os.environ:
        logger.info("manifest found through env var at '%s'", os.environ[MANIFEST_ENVVAR])
        return os.environ[MANIFEST_ENVVAR]
    manifest_path = os.path.join(path, 'manifest.json')
    return manifest_path


def _process_platform(plat) -> Platform:
    if isinstance(plat, str):
        name = plat
        arch = '*'
        return Platform(name=name, arch=arch)
    if isinstance(plat, dict):
        name = plat["name"]
        arch = plat["arch"]
        return Platform(name=name, arch=arch)
    raise TypeError("invalid platform")


def _process_platforms(platforms):
    if isinstance(platforms, str):
        return [_process_platform(plat) for plat in platforms.split('|')]
    if isinstance(platforms, list):
        return [_process_platform(plat) for plat in platforms]
    raise TypeError("invalid platforms")


def _process_rule(rule) -> Rule:
    if isinstance(rule, str):
        pattern = rule
        platforms = []
        return Rule(pattern=pattern, platforms=platforms)
    if isinstance(rule, dict):
        pattern = rule["path"]
        platforms = _process_platforms(rule["platforms"] if "platforms" in rule else [])
        return Rule(pattern=pattern, platforms=platforms)
    raise TypeError("invalid rule")


def _process_rules(rules) -> Rules:
    if isinstance(rules, str):
        return [_process_rule(rules)]
    if isinstance(rules, list):
        return [_process_rule(rule) for rule in rules]
    raise TypeError("invalid rules")


def get_manifest(path: str) -> Manifest:
    manifest_path = _get_manifest_path(path)
    if not os.path.exists(manifest_path):
        logger.error(f"manifest '{manifest_path}' not found")
        return Manifest()
    with open(manifest_path, "r", encoding='utf-8') as f:
        d = json.load(f)
        assert d["version"] < 2
        rules = {k: _process_rules(v) for k, v in d["rules"].items()}
        return Manifest(rules=rules)


def walk_asset_dir(assets: list[str]) -> list:
    filenames = []
    for path in assets:
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = [d for d in dirs if not d.startswith("disabled_")]
                filenames.extend([pathlib.Path(root) / f for f in files])
        else:
            if not fnmatch.fnmatch(path, '**/disabled_*'):
                filenames.append(pathlib.Path(path))
    return filenames


def _get_assets_from_rule(assets_path: str, rule: Rule):
    system_name = platform.system().lower()
    system_arch = platform.machine().lower()
    if rule.platforms and not any((plat.fnmatch(system_name, system_arch) for plat in rule.platforms)):
        return []
    assets = glob.glob(os.path.join(assets_path, rule.path), recursive=True)
    return walk_asset_dir(assets)


def _get_assets_from_rules(assets_path: str, rules: Rules):
    includes = [x for rule in rules for x in _get_assets_from_rule(assets_path, rule) if not rule.is_exclusive()]
    excludes = [x for rule in rules for x in _get_assets_from_rule(assets_path, rule) if rule.is_exclusive()]
    return set(includes) - set(excludes)


def get_assets_from_manifest(manifest: Manifest, assets_path: str, test_name: str):
    matching_rules = []
    for key, rules in manifest.rules.items():
        if fnmatch.fnmatch(test_name, key):
            matching_rules.extend(rules)
    for asset in _get_assets_from_rules(assets_path, matching_rules):
        yield asset


def save_runtime_infos(dir_path: str) -> None:
    with open(os.path.join(dir_path, RUNTIME_INFOS_FILENAME), "w", encoding='utf-8') as f:
        data = dict()
        data["software"] = _sp.application.get_software_info()
        data.update(_sp.application.get_runtime_info())
        f.write(json.dumps(data, indent=4))


def load_runtime_infos(dir_path: str):
    with open(os.path.join(dir_path, RUNTIME_INFOS_FILENAME), "r", encoding='utf-8') as f:
        return json.load(f)


class CsvTranslater:

    def __init__(self, file: object, class_type):
        keys = [key.name for key in dataclasses.fields(class_type)]
        self.writer = csv.DictWriter(file, keys)
        self.writer.writeheader()

    def writerows(self, data_list: list):
        """
        Write the given data to the end of the file

        :param data_list: should be a list of the type that as
            been passed as argument when constructing this writer
        """
        data = [dataclasses.asdict(res) for res in data_list]
        self.writer.writerows(data)

    @staticmethod
    def save(filename: str, data: list, class_type):
        """Shortcut for saving to a file"""
        with open(filename, mode='w', newline='', encoding='utf-8') as f:
            writer = CsvTranslater(f, class_type)
            writer.writerows(data)

    @staticmethod
    def load(filename: str, factory):
        """Shortcut for loading a csv file"""
        results = []
        if not os.path.exists(filename):
            return results
        with open(filename, "r", encoding='utf-8') as f:
            csv_reader = csv.DictReader(f)
            results = [factory(**row) for row in csv_reader]
        return results


@dataclasses.dataclass(frozen=True)
class Metric:
    scenario: str = None
    asset: str = None
    name: str = None
    value: Any = None
    value_unit: str = None

    @staticmethod
    def writer(path):
        filename = NamedTemporaryFile(mode='w', buffering=1, encoding="utf-8", prefix="metrics_", suffix=".csv", dir=path)
        return CsvTranslater(filename, Metric)

    @staticmethod
    def save(dir_path: str, metrics: list[Metric]) -> None:
        # sort by names, ignore the (possibly missing) values
        metrics.sort(key=lambda m:
                     (m.scenario.lower(), m.asset.lower(), m.name.lower(), m.value_unit.lower()))
        CsvTranslater.save(os.path.join(dir_path, METRICS_DEFAULT_FILENAME), metrics, Metric)

    @staticmethod
    def build(scenario, asset, name, value, value_unit) -> Metric:
        return Metric(scenario, asset, name, float(value), value_unit)

    @staticmethod
    def load(dir_path: str) -> list:
        return CsvTranslater.load(os.path.join(dir_path, METRICS_DEFAULT_FILENAME), Metric.build)


@dataclasses.dataclass(frozen=True)
class Result:
    name: str
    scenario: str
    ref_path: str
    out_path: str
    diff_path: str
    result: float

    @staticmethod
    def writer(path):
        filename = NamedTemporaryFile(mode='w', buffering=1, encoding="utf-8", prefix="results_", suffix=".csv", dir=path)
        return CsvTranslater(filename, Result)

    @staticmethod
    def save(dir_path: str, results: list[Result]) -> None:
        results.sort(key=lambda r: (r.name.lower(), r.scenario.lower()))
        CsvTranslater.save(os.path.join(dir_path, RESULTS_DEFAULT_FILENAME), results, Result)

    @staticmethod
    def build(name, scenario, ref_path, out_path, diff_path, result) -> Result:
        return Result(name, scenario, ref_path, out_path, diff_path, float(result))

    @staticmethod
    def load(dir_path: str) -> list:
        return CsvTranslater.load(os.path.join(dir_path, RESULTS_DEFAULT_FILENAME), Result.build)


class JunitReport:

    @staticmethod
    def _convert(results: list[Result], threshold: float, metrics: list[Metric]):
        tmp = {}
        for res in results:
            asset = str(pathlib.Path(res.name).parent)
            if res.scenario not in tmp:
                tmp[res.scenario] = {}
            if asset not in tmp[res.scenario]:
                tmp[res.scenario][asset] = []
            tmp[res.scenario][asset].append(
                (res.ref_path, res.out_path, res.diff_path, float(res.result)))

        elapsed_time = {}
        for m in metrics:
            if not m.name == 'total_time':
                continue
            if m.scenario not in elapsed_time:
                elapsed_time[m.scenario] = {}
            if m.asset not in elapsed_time[m.scenario]:
                elapsed_time[m.scenario][m.asset] = []
            elapsed_time[m.scenario][m.asset] = m.value

        testsuites = []
        for scenario, assets in tmp.items():
            ts = junit.TestSuite()
            ts.name = scenario
            for asset, res in assets.items():
                has_errors = False
                for _, _, _, result in res:
                    if result > threshold:
                        has_errors = True
                if has_errors:
                    tc = junit.TestCaseFailure()
                    tc.name = asset
                    tc.type = 'ThresholdError'
                    tc.message = 'result above threshold'
                    tc.elapsed_time = elapsed_time[scenario][asset]
                    ts.failures.append(tc)
                else:
                    tc = junit.TestCaseSuccess()
                    tc.name = asset
                    tc.elapsed_time = elapsed_time[scenario][asset]
                    ts.successes.append(tc)
            testsuites.append(ts)

        return testsuites

    @staticmethod
    def save(dir_path: str, results: list[Result], threshold: float, metrics: list[Metric]) -> None:
        res = JunitReport._convert(results, threshold, metrics)
        report_path = os.path.join(dir_path, JUNIT_REPORT_DEFAULT_FILENAME)
        with open(report_path, 'w', encoding='utf-8') as f:
            junit.write(f, res)
