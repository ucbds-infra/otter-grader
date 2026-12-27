"""Tests for ``otter.test_files.GradingResults``"""

import pytest
import traceback

from otter.run import AutograderConfig
from otter.test_files import GradingResults, TestCase, TestCaseResult
from otter.test_files.ok_test import OKTestFile


def make_question(points: float, num_cases: int, num_passed: int) -> OKTestFile:
    """
    Create a graded question worth ``points`` points, split evenly between ``num_cases`` test
    cases, of which the first ``num_passed`` passed.
    """
    test_cases = OKTestFile.resolve_test_file_points(
        points, [TestCase(f"q1 - {i}", "", False, None, None, None) for i in range(num_cases)]
    )
    test_file = OKTestFile("q1", "q1.py", test_cases, all_or_nothing=False)
    test_file.test_case_results = [
        TestCaseResult(tc, None, i < num_passed) for i, tc in enumerate(test_cases)
    ]
    return test_file


class TestGradingResults:
    """
    Tests for ``otter.test_files.GradingResults``.
    """

    def test_without_results(self):
        """
        Tests for ``otter.test_files.GradingResults.wtihout_results``.
        """

        def foo():
            raise Exception("nope")

        try:
            foo()
        except Exception as e:
            # this is a hacky way of ensuring that the exception has a traceback
            excp = e

        r = GradingResults.without_results(excp)

        tb = "".join(traceback.format_exception(type(excp), excp, excp.__traceback__))
        assert r.to_gradescope_dict(AutograderConfig()) == {
            "tests": [
                {
                    "name": "Autograder Failed",
                    "visibility": "visible",
                    "output": "The autograder failed to produce any results. Please alert your instructor to this failure for assistance in debugging it.",
                    "status": "failed",
                },
                {
                    "name": "Autograder Exception",
                    "visibility": "hidden",
                    "output": f"The exception below was thrown when attempting to read the results from executing the notebook. (This message is not visible to students.)\n\n{tb}",
                    "status": "failed",
                },
            ],
            "score": 0,
        }

    @pytest.mark.parametrize(
        "points, num_cases, num_passed, threshold, want_score",
        [
            # exactly at the threshold, but 2.4 / 3 and 4.199... / 7 are slightly below it as floats
            (3, 5, 4, 0.8, 3),
            (7, 5, 3, 0.6, 7),
            # exactly at the threshold with no floating point error
            (4, 4, 3, 0.75, 4),
            # above and below the threshold
            (3, 5, 5, 0.8, 3),
            (3, 5, 3, 0.8, 0),
            (3, 5, 4, 0.8001, 0),
            (3, 5, 0, 0.8, 0),
            # a threshold of 0 always passes
            (3, 5, 0, 0, 3),
        ],
    )
    @pytest.mark.parametrize("points_possible", [None, 10])
    def test_score_threshold(
        self, points, num_cases, num_passed, threshold, want_score, points_possible
    ):
        """
        Tests that ``otter.test_files.GradingResults.to_gradescope_dict`` awards full points at or
        above the score threshold and 0 points below it.
        """
        r = GradingResults([make_question(points, num_cases, num_passed)])
        config = AutograderConfig(
            {"score_threshold": threshold, "points_possible": points_possible}
        )

        if points_possible is not None and want_score != 0:
            want_score = points_possible

        assert r.to_gradescope_dict(config)["score"] == pytest.approx(want_score)
