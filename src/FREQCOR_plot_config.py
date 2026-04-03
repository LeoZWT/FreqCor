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

FAMILY_ALLOWED_LISTS = {
    "PLOT_HH": {"spectral_vars", "cospectral_vars"},
    "PLOT_INDIVIDUAL": {"cospectral_vars"},
    "PLOT_MEAN_COSP": {"cospectral_vars"},
    "PLOT_TF": {"cospectral_vars"},
    "PLOT_FILTERING": set(),
    "PLOT_CF": {"cospectral_vars"},
    "PLOT_LUT": {"cospectral_vars"},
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


def _parse_csv_list(raw_value):
    variables = []
    if raw_value is None:
        return variables

    for item in str(raw_value).split(","):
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


def _validate_variables(section_name, key_name, variables, warnings_out, *, check_mode=True):
    validated = []
    for variable_name in variables:
        try:
            variable = get_plot_variable(variable_name)
        except KeyError as exc:
            raise ValueError(
                f"Unknown plot variable {variable_name!r} in section {section_name}"
            ) from exc

        validated.append(variable_name)

        if not check_mode:
            continue

        if key_name == "spectral_vars" and variable["mode"] != "spectral":
            warnings_out.append(
                _build_warning(
                    (
                        f"{section_name}.{key_name}: variable {variable_name!r} "
                        "is not a spectral variable"
                    ),
                    source_file=__file__,
                    section_name=section_name,
                    variable_name=variable_name,
                )
            )
        elif key_name == "cospectral_vars" and variable["mode"] != "cospectral":
            warnings_out.append(
                _build_warning(
                    (
                        f"{section_name}.{key_name}: variable {variable_name!r} "
                        "is not a cospectral variable"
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
                        f"{section_name}.{key_name}: variable {variable_name!r} "
                        "is not compatible with this plot family"
                    ),
                    source_file=__file__,
                    section_name=section_name,
                    variable_name=variable_name,
                )
            )

    return validated


def _parse_family_section(config, family_name, legacy_enabled, warnings_out):
    section = config[family_name] if family_name in config else None
    enabled = legacy_enabled
    spectral_vars = []
    cospectral_vars = []
    source = "legacy"

    if section is not None:
        enabled = _parse_bool_int(section.get("enabled", 1), field_name=f"{family_name}.enabled")
        source = "new"

        parsed_spectral_vars = _parse_csv_list(section.get("spectral_vars"))
        parsed_cospectral_vars = _parse_csv_list(section.get("cospectral_vars"))
        spectral_vars = parsed_spectral_vars
        cospectral_vars = parsed_cospectral_vars

        if "spectral_vars" in section and "spectral_vars" not in FAMILY_ALLOWED_LISTS[family_name]:
            _validate_variables(
                family_name,
                "spectral_vars",
                parsed_spectral_vars,
                warnings_out,
                check_mode=False,
            )
            for variable_name in parsed_spectral_vars:
                warnings_out.append(
                    _build_warning(
                        (
                            f"{family_name}.spectral_vars: variable {variable_name!r} "
                            "is incompatible with this plot family"
                        ),
                        source_file=__file__,
                        section_name=family_name,
                        variable_name=variable_name,
                    )
                )
        elif parsed_spectral_vars:
            spectral_vars = _validate_variables(
                family_name,
                "spectral_vars",
                parsed_spectral_vars,
                warnings_out,
            )

        if "cospectral_vars" in section and "cospectral_vars" not in FAMILY_ALLOWED_LISTS[family_name]:
            _validate_variables(
                family_name,
                "cospectral_vars",
                parsed_cospectral_vars,
                warnings_out,
                check_mode=False,
            )
            for variable_name in parsed_cospectral_vars:
                warnings_out.append(
                    _build_warning(
                        (
                            f"{family_name}.cospectral_vars: variable {variable_name!r} "
                            "is incompatible with this plot family"
                        ),
                        source_file=__file__,
                        section_name=family_name,
                        variable_name=variable_name,
                    )
                )
        elif parsed_cospectral_vars:
            cospectral_vars = _validate_variables(
                family_name,
                "cospectral_vars",
                parsed_cospectral_vars,
                warnings_out,
            )

    return {
        "enabled": enabled,
        "source": source,
        "legacy_flag": FAMILY_TO_LEGACY_FLAG[family_name],
        "spectral_vars": spectral_vars,
        "cospectral_vars": cospectral_vars,
    }


def parse_plot_config(config):
    """Return a generalized plot plan derived from legacy and family-specific config."""

    legacy = _parse_legacy_plot_flags(config)
    warnings_out = []
    plan = {}

    for family_name in PLOT_FAMILIES:
        plan[family_name] = _parse_family_section(config, family_name, legacy[FAMILY_TO_LEGACY_FLAG[family_name]], warnings_out)

    legacy_plot = [legacy[name] for name in LEGACY_PLOT_ORDER]
    plan["legacy_plot"] = legacy_plot
    plan["plot"] = legacy_plot[:]
    plan["warnings"] = warnings_out
    plan["sections"] = {family_name: plan[family_name] for family_name in PLOT_FAMILIES}
    return {
        **plan,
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
