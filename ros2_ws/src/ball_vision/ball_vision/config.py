"""Detector parameter files, profiles, and their validation."""
from math import isfinite
from pathlib import Path

import yaml

NODE = "detector"
PROFILES = ("debug", "competition")
DEFAULTS = {
    "hsv_low": [0, 65, 45],
    "hsv_high": [16, 255, 255],
    "minimum_fill": 0.58,
    "minimum_radius": 7.0,
    "maximum_radius_fraction": 0.13,
}
LIST_PARAMETERS = ("hsv_low", "hsv_high")
SCALAR_PARAMETERS = ("minimum_fill", "minimum_radius", "maximum_radius_fraction")
PARAMETERS = (*LIST_PARAMETERS, *SCALAR_PARAMETERS)


class ConfigError(ValueError):
    """A parameter file that cannot be used safely."""


def _check_type(name, value):
    if name in LIST_PARAMETERS:
        if (not isinstance(value, list) or len(value) != 3
                or any(isinstance(item, bool) or not isinstance(item, int) for item in value)):
            raise ConfigError(f"{name}: expected a list of 3 integers, got {value!r}")
        return
    if isinstance(value, bool) or not isinstance(value, float):
        expected = f"expected a double, got {type(value).__name__} {value!r}"
        if isinstance(value, int):
            expected += f"; write {value}.0"
        raise ConfigError(f"{name}: {expected}")


def _check_ranges(parameters):
    low, high = parameters["hsv_low"], parameters["hsv_high"]
    if any(not 0 <= lo <= hi <= limit for lo, hi, limit in zip(low, high, (179, 255, 255))):
        raise ConfigError(f"invalid HSV bounds: low={low}, high={high}")
    fill = parameters["minimum_fill"]
    radius = parameters["minimum_radius"]
    fraction = parameters["maximum_radius_fraction"]
    if not (isfinite(fill) and 0 <= fill <= 1):
        raise ConfigError(f"minimum_fill: expected a double in [0, 1], got {fill!r}")
    if not (isfinite(radius) and radius > 0):
        raise ConfigError(f"minimum_radius: expected a positive double, got {radius!r}")
    if not (isfinite(fraction) and 0 < fraction <= 1):
        raise ConfigError(f"maximum_radius_fraction: expected a double in (0, 1], got {fraction!r}")


def validate_config(path, profile):
    """Return the merged detector parameters or raise ConfigError."""
    if profile not in PROFILES:
        raise ConfigError(f"profile: expected one of {PROFILES}, got {profile!r}")
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    try:
        document = yaml.safe_load(path.read_text())
    except yaml.YAMLError as error:
        raise ConfigError(f"cannot parse {path}: {error}") from error
    if not isinstance(document, dict):
        raise ConfigError(f"{path}: expected a YAML mapping with a '{NODE}' node")

    unexpected = sorted(set(document) - {NODE})
    if NODE not in document:
        raise ConfigError(f"{path}: expected node '{NODE}', found {sorted(document)}")
    if unexpected:
        raise ConfigError(f"{path}: unexpected node(s) {unexpected}; only '{NODE}' is supported")

    section = document[NODE]
    if not isinstance(section, dict) or set(section) - {"ros__parameters"}:
        raise ConfigError(f"{path}: '{NODE}' must contain only 'ros__parameters'")
    overrides = section.get("ros__parameters", {})
    if not isinstance(overrides, dict):
        raise ConfigError(f"{path}: 'ros__parameters' must be a mapping")
    unknown = sorted(set(overrides) - set(PARAMETERS))
    if unknown:
        raise ConfigError(f"{path}: unknown detector parameter(s) {unknown}")
    for name, value in overrides.items():
        _check_type(name, value)
    missing = [name for name in PARAMETERS if name not in overrides]
    if profile == "competition" and missing:
        raise ConfigError(
            f"{path}: competition profile requires every detector parameter; missing {missing}")

    resolved = DEFAULTS | overrides
    _check_ranges(resolved)
    return resolved
