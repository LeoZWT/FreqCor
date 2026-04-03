"""Parsing helpers for generalized FREQCOR plotting configuration."""

from __future__ import annotations

import warnings

from FREQCOR_plot_registry import get_plot_variable


PLOT_FAMILIES = (
    "PLOT_HH",
    "PLOT_INDIVIDUAL",
    "PLOT_MEAN_COSP",
    "PLOT_TF",
    "PLOT_FILTERING",
    "PLOT_CF",
    "PLOT_LUT",
)

LEGACY_PLOT_ORDER = ("plot_hh", "plot_main", "plot_aux", "plot_save")
FAMILY_TO_LEGACY_FLAG = {
    "PLOT_HH": "plot_hh",
    "PLOT_INDIVIDUAL": "plot_aux",
    "PLOT_MEAN_COSP": "plot_main",
    "PLOT_TF": "plot_main",
    "PLOT_FILTERING": "plot_aux",
    "PLOT_CF": "plot_aux",
    "PLOT_LUT": "plot_aux",
}


class PlotConfigWarning(UserWarning):
    """Warning emitted when a declared plot variable is semantically inconsistent."""


def _parse_bool_int(value, *, field_name):
    if isinstance(value, bool):
        return int(value)

    if value is None:
        raise ValueError(f"{field_name} must be 0 or 1")

    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return 1
    if normalized in {"0", "false", "no", "off"}:
        return 0
    raise ValueError(f"{field_name} must be 0 or 1, got {value!r}")


def _parse_legacy_plot_flags(config):
    if "PROCEDURE_OPTIONS" not in config:
        return {name: 0 for name in LEGACY_PLOT_ORDER}

    procedure_options = config["PROCEDURE_OPTIONS"]
    parsed = {}
    for field_name in LEGACY_PLOT_ORDER:
        parsed[field_name] = _parse_bool_int(procedure_options.get(field_name, 0), field_name=field_name)
    return parsed


def _normalize_mode(mode):
    if mode is None:
        return None

    normalized = str(mode).strip().lower()
    if not normalized:
        return None
    if normalized not in {"spectral", "cospectral"}:
        raise ValueError(
            "mode must be one of: spectral, cospectral"
        )
    return normalized


def _parse_variables(section):
    variables = []
    raw_values = []
    if "variables" in section:
        raw_values.append(section.get("variables", ""))
    if "variable" in section:
        raw_values.append(section.get("variable", ""))

    for raw_value in raw_values:
        for item in raw_value.split(","):
            variable = item.strip()
            if variable and variable not in variables:
                variables.append(variable)

    return variables


def _build_warning(message, *, source_file, section_name, variable_name):
    return warnings.WarningMessage(
        PlotConfigWarning(message),
        PlotConfigWarning,
        source_file,
        0,
        None,
        None,
        None,
    )


def _validate_variables(section_name, variables, declared_mode, warnings_out):
    validated = []
    for variable_name in variables:
        try:
            variable = get_plot_variable(variable_name)
        except KeyError as exc:
            raise ValueError(
                f"Unknown plot variable {variable_name!r} in section {section_name}"
            ) from exc

        validated.append(variable_name)
        if declared_mode is not None and variable["mode"] != declared_mode:
            warnings_out.append(
                _build_warning(
                    (
                        f"{section_name}: variable {variable_name!r} has mode "
                        f"{variable['mode']!r}, expected {declared_mode!r}"
                    ),
                    source_file=__file__,
                    section_name=section_name,
                    variable_name=variable_name,
                )
            )

        if section_name not in variable["families"]:
            warnings_out.append(
                _build_warning(
                    (
                        f"{section_name}: variable {variable_name!r} is not supported "
                        f"by this plot family"
                    ),
                    source_file=__file__,
                    section_name=section_name,
                    variable_name=variable_name,
                )
            )

    return validated


def parse_plot_config(config):
    """Return a generalized plot plan derived from legacy and family-specific config."""

    legacy = _parse_legacy_plot_flags(config)
    warnings_out = []
    sections = {}

    for family_name in PLOT_FAMILIES:
        if family_name in config:
            section = config[family_name]
            enabled = _parse_bool_int(section.get("enabled", 1), field_name=f"{family_name}.enabled")
            declared_mode = _normalize_mode(section.get("mode"))
            variables = _validate_variables(
                family_name,
                _parse_variables(section),
                declared_mode,
                warnings_out,
            )
            sections[family_name] = {
                "enabled": enabled,
                "source": "new",
                "legacy_flag": FAMILY_TO_LEGACY_FLAG[family_name],
                "variables": variables,
                "mode": declared_mode,
            }
        else:
            legacy_flag = FAMILY_TO_LEGACY_FLAG[family_name]
            sections[family_name] = {
                "enabled": legacy[legacy_flag],
                "source": "legacy",
                "legacy_flag": legacy_flag,
                "variables": [],
                "mode": None,
            }

    legacy_plot = [legacy[name] for name in LEGACY_PLOT_ORDER]
    return {
        "legacy_plot": legacy_plot,
        "plot": legacy_plot[:],
        "sections": sections,
        "warnings": warnings_out,
    }


def build_plot_config(config):
    """Compatibility alias for callers that prefer a build-oriented name."""

    return parse_plot_config(config)


load_plot_config = parse_plot_config


__all__ = [
    "PlotConfigWarning",
    "build_plot_config",
    "load_plot_config",
    "parse_plot_config",
    "PLOT_FAMILIES",
]
