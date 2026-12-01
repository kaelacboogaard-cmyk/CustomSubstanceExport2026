from dataclasses import dataclass, field
from typing import Dict
from xml.dom.minidom import Document


@dataclass
class TestCaseSuccess:
    name: str = ""
    elapsed_time: float = 0.0


@dataclass
class TestCaseFailure:
    name: str = ""
    type: str = None
    message: str = None
    elapsed_time: float = 0.0


@dataclass
class TestCaseError:
    name: str = ""
    type: str = None
    message: str = None
    elapsed_time: float = 0.0


@dataclass
class TestCaseSkipped:
    name: str = ""
    message: str = None


@dataclass
class TestSuite:
    name: str = ""
    successes: [TestCaseSuccess] = field(default_factory=list)
    failures: [TestCaseFailure] = field(default_factory=list)
    errors: [TestCaseError] = field(default_factory=list)
    skipped: [TestCaseSkipped] = field(default_factory=list)


def to_xml(results):
    doc = Document()
    tss = doc.createElement('testsuites')
    doc.appendChild(tss)

    for result in results:
        failures_count = len(result.failures)
        errors_count = len(result.errors)
        skipped_count = len(result.skipped)
        tests_count = len(result.successes) + failures_count + errors_count + skipped_count

        elapsed_time = 0
        for tests in (result.successes, result.failures, result.errors):
            for test in tests:
                elapsed_time += test.elapsed_time

        ts = doc.createElement('testsuite')
        tss.appendChild(ts)
        ts.setAttribute('name', result.name)
        ts.setAttribute('tests', str(tests_count))
        ts.setAttribute('failures', str(failures_count))
        ts.setAttribute('errors', str(errors_count))
        ts.setAttribute('skipped', str(skipped_count))
        ts.setAttribute('time', '%.3f' % elapsed_time)

        for test in result.successes:
            tc = doc.createElement('testcase')
            ts.appendChild(tc)
            tc.setAttribute('name', test.name)
            tc.setAttribute('time', '%.3f' % test.elapsed_time)

        for test in result.failures:
            tc = doc.createElement('testcase')
            ts.appendChild(tc)
            tc.setAttribute('name', test.name)
            tc.setAttribute('time', '%.3f' % test.elapsed_time)

            failure = doc.createElement('failure')
            tc.appendChild(failure)
            failure.setAttribute('type', test.type)
            failure.setAttribute('message', test.message)

        for test in result.errors:
            tc = doc.createElement('testcase')
            ts.appendChild(tc)
            tc.setAttribute('name', test.name)
            tc.setAttribute('time', '%.3f' % test.elapsed_time)

            error = doc.createElement('error')
            tc.appendChild(error)
            error.setAttribute('type', test.type)
            error.setAttribute('message', test.message)

        for test in result.skipped:
            tc = doc.createElement('testcase')
            ts.appendChild(tc)
            tc.setAttribute('name', test.name)

            skip = doc.createElement('skip')
            tc.appendChild(skip)
            skip.setAttribute('message', test.message)

    return doc


def write(output, results):
    doc = to_xml(results)
    xml_content = doc.toprettyxml(indent='\t', encoding='utf-8')
    output.write(xml_content.decode('utf-8'))
