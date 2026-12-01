##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2023 Adobe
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

"""Painter testing automation"""

import contextlib
import dataclasses
import importlib
import json
import os
import signal
import time
import unittest

from fnmatch import fnmatchcase
from typing import List
from _substance_tests import junit

from . import resources

_DEFAULT_JUNIT_REPORT_NAME = "automation-tests.xml"
_OUTPUT_STREAM = None
_CONFIG = None

# unittest interfer with signal handling, rollback to default
signal.signal(signal.SIGINT, signal.SIG_DFL)


def log_message(msg):
    """Log a message in the same stream than tests output."""
    if _OUTPUT_STREAM:
        _OUTPUT_STREAM.write(msg)


@contextlib.contextmanager
def override_context(output_stream, config):
    """Redirect log_message stream and set config."""
    global _OUTPUT_STREAM
    global _CONFIG
    old_stream = _OUTPUT_STREAM
    old_config = _CONFIG
    _OUTPUT_STREAM = output_stream
    _CONFIG = config
    try:
        yield
    finally:
        _OUTPUT_STREAM = old_stream
        _CONFIG = old_config


def get_tests_modules():
    """Find all sub-modules named `test_*`"""
    for (_, _, filenames) in os.walk(os.path.dirname(__file__)):
        return [
            importlib.import_module(".".join([__name__, filename[:-3]])) for filename in filenames
            if filename.startswith('test_') and filename.endswith('.py')
        ]


def get_resources_modules():
    """Get the resources module."""
    return [resources]


def get_tests_directory():
    """Get the tests directory."""
    return os.path.dirname(__file__)


@dataclasses.dataclass(frozen=True)
class Config:
    name_patterns: List[str] = None
    exclude_name_patterns: List[str] = None
    exclude_tags: List[str] = None
    report_junit: str = None


def is_tag_disabled(tag):
    """Return whether a tag is disabled. Default is enabled."""
    if _CONFIG is None or _CONFIG.exclude_tags is None:
        return False
    return any(fnmatchcase(tag, ptn) for ptn in _CONFIG.exclude_tags)


def _convert(result):
    testsuite = junit.TestSuite()
    testsuite.name = 'automated_tests'

    for test in result.successes:
        tc = junit.TestCaseSuccess()
        tc.name = test.id()
        tc.elapsed_time = result.elapsed_times[test]
        testsuite.successes.append(tc)

    for test, _ in result.failures:
        tc = junit.TestCaseFailure()
        tc.name = test.id()
        tc.elapsed_time = result.elapsed_times[test]
        err = result.exc[test]
        tc.type = str(err[0].__name__)
        tc.message = str(err[1])
        testsuite.failures.append(tc)

    for tests in (result.errors, result.expectedFailures, result.unexpectedSuccesses):
        for test, _ in tests:
            tc = junit.TestCaseError()
            tc.name = test.id()
            tc.elapsed_time = result.elapsed_times[test]
            err = result.exc[test]
            tc.type = str(err[0].__name__)
            tc.message = str(err[1])
            testsuite.errors.append(tc)

    for test, reason in result.skipped:
        tc = junit.TestCaseSkipped()
        tc.name = test.id()
        tc.message = str(reason)
        testsuite.skipped.append(tc)

    return [testsuite]


class TestResult(unittest.TextTestResult):
    """A test result class that can express test results in a XML report."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.successes = []
        self.exc = {}
        self.elapsed_times = {}

    def startTest(self, test):
        """Called before execute each test method."""
        self.start_time = time.time()
        super().startTest(test)

    def stopTest(self, test):
        """Called after execute each test method."""
        super().stopTest(test)
        self.stop_time = time.time()
        self.elapsed_times[test] = self.stop_time - self.start_time

    def addSuccess(self, test):
        """Called when a test executes successfully."""
        super().addSuccess(test)
        self.successes.append(test)

    def _exc_info_to_string(self, err, test):
        self.exc[test] = err
        return super()._exc_info_to_string(err, test)


class TestRunner(unittest.TextTestRunner):
    """A test runner class that outputs the results in JUnit like XML files."""

    def __init__(self, output, **kwargs):
        super().__init__(resultclass=TestResult, **kwargs)
        self.output = output

    def run(self, testsuite):
        """Runs the given test case or test suite."""
        result = super().run(testsuite)
        junit.write(self.output, _convert(result))
        return result


class TestLoader(unittest.TestLoader):
    """Add exclude pattern to base class."""

    def __init__(self):
        super().__init__()
        self.excludeNamePatterns = None

    def getTestCaseNames(self, testCaseClass):
        """Return a sorted sequence of method names found within testCaseClass."""

        def should_include(attrname):
            fullname = '%s.%s.%s' % (testCaseClass.__module__, testCaseClass.__qualname__, attrname)
            return all(not fnmatchcase(fullname, ptn) for ptn in self.excludeNamePatterns)

        testfnnames = super().getTestCaseNames(testCaseClass)
        if self.excludeNamePatterns is None:
            return testfnnames
        return list(filter(should_include, testfnnames))


# --8<-- [start:run_tests]
def run_tests(output_stream, *, selected_tests: List[str] = None, config: Config = Config()):
    """
    Run the selection of tests and output results in output_stream.

    This function load the tests as requested by the caller, run them with
    a unittest test runner and return the exit status of the runner.

    The caller can pass a list of modules name to load with the `selected_tests`
    parameters, all tests defined in matching modules will be included.

    Additionally, the caller can filter tests with a list of glob expressions:
    - for inclusing with `config.name_patterns`: all test name matching will be run
    - for exclusing with `config.exclude_name_patterns`: all test name matching will not be run.
    The glob expression is applied to the test's fully qualified function name,
    ie `module_name.class_name.function_name`.

    The output of the test runner and every calls to `log_message` are redirected
    to `output_stream`.
    """
    with override_context(output_stream, config):
        loader = TestLoader()
        if config.name_patterns is not None:
            loader.testNamePatterns = config.name_patterns
        if config.exclude_name_patterns is not None:
            loader.excludeNamePatterns = config.exclude_name_patterns

        tests = get_tests_modules()
        if selected_tests is not None:
            tests = [mod for mod in tests if mod.__name__ in selected_tests]

        suite = unittest.TestSuite()
        suite.addTests([loader.loadTestsFromModule(test) for test in tests])

        # Sanity check before running the suite.
        # If patterns or selected tests were defined and nothing runs
        # it is probably a badly configurated call from the client.
        # In this case we raise to warn him.
        # This is particularly helpful to check our patterns in our review message
        if (suite.countTestCases() == 0 and any((config.name_patterns, config.exclude_name_patterns,
                                                 config.exclude_tags, selected_tests))):
            raise Exception(
                'No tests were run whereas non empty test selection or patterns where used. This is probably a mistake.'
            )

        resources.setup_resources()
        try:
            report_junit = config.report_junit or _DEFAULT_JUNIT_REPORT_NAME
            with open(report_junit, 'w', encoding='utf-8') as output:
                runner = TestRunner(output=output, stream=output_stream, verbosity=2)
                res = runner.run(suite)
        finally:
            resources.teardown_resources()

        return res.wasSuccessful()


# --8<-- [end:run_tests]
