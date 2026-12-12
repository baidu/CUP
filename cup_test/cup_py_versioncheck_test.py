#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Copyright: See LICENSE for details.

"""Minimum-version checks use the real interpreter and normal API inputs."""

import platform

import pytest

from cup import decorators, err


CURRENT = tuple(int(part) for part in platform.python_version_tuple())
LOWER_MINOR = (
    (CURRENT[0], CURRENT[1] - 1, CURRENT[2] + 10)
    if CURRENT[1]
    else (CURRENT[0] - 1, 10, CURRENT[2] + 10)
)
LOWER_PATCH = (
    (CURRENT[0], CURRENT[1], CURRENT[2] - 1)
    if CURRENT[2]
    else LOWER_MINOR
)


@pytest.mark.parametrize(
    "minimum",
    [
        pytest.param(("2", "7", "0"), id="documented-string-tuple"),
        pytest.param((2, 7, 0), id="numeric-tuple"),
        pytest.param(CURRENT, id="equal-runtime-numeric"),
        pytest.param(tuple(str(part) for part in CURRENT), id="equal-runtime-string"),
        pytest.param(LOWER_PATCH, id="lower-patch"),
        pytest.param(LOWER_MINOR, id="lower-minor-despite-higher-patch"),
        pytest.param(
            (CURRENT[0] - 1, CURRENT[1] + 10, CURRENT[2] + 10),
            id="lower-major-despite-higher-minor-and-patch",
        ),
        pytest.param(
            (str(CURRENT[0]), "9", "0"),
            id="numeric-multi-digit-minor-comparison",
            marks=pytest.mark.skipif(
                CURRENT[1] < 10,
                reason="Requires a real interpreter with a two-digit minor",
            ),
        ),
    ],
)
def test_py_versioncheck_accepts_satisfied_minimum(minimum):
    calls = []
    sentinel = object()

    def function(value, *, suffix):
        calls.append((value, suffix))
        return sentinel

    checked = decorators.py_versioncheck(function, minimum)

    assert checked is function
    assert calls == []
    assert checked("value", suffix="suffix") is sentinel
    assert calls == [("value", "suffix")]


@pytest.mark.parametrize(
    "minimum",
    [
        pytest.param(
            (CURRENT[0], CURRENT[1], CURRENT[2] + 1), id="higher-patch"
        ),
        pytest.param(
            (CURRENT[0], CURRENT[1], CURRENT[2] + 10),
            id="multi-digit-higher-patch",
        ),
        pytest.param((CURRENT[0], CURRENT[1] + 1, 0), id="higher-minor"),
        pytest.param(
            (CURRENT[0], CURRENT[1] + 10, 0), id="multi-digit-higher-minor"
        ),
        pytest.param(
            (CURRENT[0] + 1, 0, 0),
            id="higher-major-despite-lower-minor-and-patch",
        ),
    ],
)
def test_py_versioncheck_rejects_unsatisfied_minimum(minimum):
    calls = []

    def function():
        calls.append(True)

    with pytest.raises(err.DecoratorException) as failure:
        decorators.py_versioncheck(function, minimum)

    assert "Python version check failed" in str(failure.value)
    assert str(minimum) in str(failure.value)
    assert str(platform.python_version_tuple()) in str(failure.value)
    assert calls == []
