"""Helpers for building and resolving plotting bundles."""

from __future__ import annotations

from copy import deepcopy

from FREQCOR_plot_registry import PLOT_VARIABLES, get_plot_variable


def _ordered_variable_names(mode_name, available_names):
    available = set(available_names)
    return [
        variable_name
        for variable_name, variable in PLOT_VARIABLES.items()
        if variable["mode"] == mode_name and variable_name in available
    ]


def _dedupe_preserve_order(items):
    deduped = []
    for item in items:
        if item not in deduped:
            deduped.append(item)
    return deduped


def build_plot_bundle(*, spectral=None, cospectral=None, meta=None):
    """Return a stable plot bundle structure keyed by semantic variable name."""

    bundle = {
        "spectral": {},
        "cospectral": {},
        "meta": dict(meta or {}),
    }

    phase_family_support = {
        name: list(families)
        for name, families in bundle["meta"].get("phase_family_support", {}).items()
    }

    for mode_name, variable_frames in (
        ("spectral", spectral or {}),
        ("cospectral", cospectral or {}),
    ):
        for variable_name in _ordered_variable_names(mode_name, variable_frames):
            variable = get_plot_variable(variable_name)
            bundle[mode_name][variable_name] = {
                "name": variable_name,
                "mode": mode_name,
                "display_label": variable["display_label"],
                "filename_label": variable["filename_label"],
                "source_column": variable["source_column"],
                "data": variable_frames[variable_name],
            }
            phase_family_support.setdefault(variable_name, sorted(variable["families"]))

    bundle["meta"]["phase_family_support"] = phase_family_support
    bundle["meta"]["available_variables"] = {
        "spectral": list(bundle["spectral"]),
        "cospectral": list(bundle["cospectral"]),
    }
    return bundle


def _family_phase_supports_variable(plot_bundle, family_name, variable_name):
    phase_support = plot_bundle.get("meta", {}).get("phase_family_support", {})
    supported_families = phase_support.get(variable_name)
    if supported_families is None:
        return True
    return family_name in supported_families


def _build_default_requests(family_name, mode_name, plot_bundle):
    available_names = plot_bundle.get(mode_name, {})
    requested = []
    for variable_name in _ordered_variable_names(mode_name, available_names):
        variable = get_plot_variable(variable_name)
        if family_name in variable["families"] and _family_phase_supports_variable(plot_bundle, family_name, variable_name):
            requested.append(variable_name)
    return requested


def _append_unique(sequence, item):
    if item not in sequence:
        sequence.append(item)


def _resolve_mode_requests(family_name, mode_name, requested_variables, plot_bundle, warnings_out):
    resolved_variables = []
    draw_entries = []
    family_warnings = {
        "missing_variables": [],
        "missing_records": [],
        "unsupported_variables": [],
    }

    requested = _dedupe_preserve_order(requested_variables)
    if not requested:
        requested = _build_default_requests(family_name, mode_name, plot_bundle)

    for variable_name in requested:
        unsupported_reason = None
        try:
            variable = get_plot_variable(variable_name)
        except KeyError:
            unsupported_reason = "unknown"
            variable = None

        if variable is not None and variable["mode"] != mode_name:
            unsupported_reason = "mode"
        elif variable is not None and family_name not in variable["families"]:
            unsupported_reason = "family"
        elif variable is not None and not _family_phase_supports_variable(plot_bundle, family_name, variable_name):
            unsupported_reason = "phase"

        if unsupported_reason is not None:
            record = {
                "family": family_name,
                "mode": mode_name,
                "reason": unsupported_reason,
                "variable": variable_name,
            }
            family_warnings["unsupported_variables"].append(record)
            _append_unique(warnings_out["unsupported_variables"], record)
            continue

        if variable_name not in plot_bundle.get(mode_name, {}):
            record = {
                "family": family_name,
                "mode": mode_name,
                "variable": variable_name,
            }
            family_warnings["missing_variables"].append(variable_name)
            _append_unique(family_warnings["missing_records"], record)
            _append_unique(warnings_out["missing_variables"], variable_name)
            _append_unique(warnings_out["missing_records"], record)
            continue

        resolved_variables.append(variable_name)
        draw_entries.append(deepcopy(plot_bundle[mode_name][variable_name]))

    return resolved_variables, draw_entries, family_warnings


def resolve_plot_requests(plot_requests, plot_bundle):
    """
    Resolve requested plot variables against an available plot bundle.

    Returns a pair of:
    - family-keyed resolved requests
    - aggregated warnings for missing and unsupported variables
    """

    resolved = {}
    warnings_out = {
        "missing_variables": [],
        "missing_records": [],
        "unsupported_variables": [],
        "by_family": {},
    }

    for family_name, family_request in plot_requests.items():
        if not isinstance(family_request, dict) or "enabled" not in family_request:
            continue

        resolved_family = {
            **family_request,
            "spectral_vars": [],
            "cospectral_vars": [],
            "draw": {
                "spectral": [],
                "cospectral": [],
            },
            "warnings": {
                "missing_variables": [],
                "missing_records": [],
                "unsupported_variables": [],
            },
        }

        if family_request.get("enabled"):
            spectral_vars, spectral_draw, spectral_warnings = _resolve_mode_requests(
                family_name,
                "spectral",
                family_request.get("spectral_vars", []),
                plot_bundle,
                warnings_out,
            )
            cospectral_vars, cospectral_draw, cospectral_warnings = _resolve_mode_requests(
                family_name,
                "cospectral",
                family_request.get("cospectral_vars", []),
                plot_bundle,
                warnings_out,
            )

            resolved_family["spectral_vars"] = spectral_vars
            resolved_family["cospectral_vars"] = cospectral_vars
            resolved_family["draw"]["spectral"] = spectral_draw
            resolved_family["draw"]["cospectral"] = cospectral_draw
            resolved_family["warnings"]["missing_variables"] = (
                spectral_warnings["missing_variables"] + cospectral_warnings["missing_variables"]
            )
            resolved_family["warnings"]["missing_records"] = (
                spectral_warnings["missing_records"] + cospectral_warnings["missing_records"]
            )
            resolved_family["warnings"]["unsupported_variables"] = (
                spectral_warnings["unsupported_variables"] + cospectral_warnings["unsupported_variables"]
            )

        resolved[family_name] = resolved_family
        warnings_out["by_family"][family_name] = deepcopy(resolved_family["warnings"])

    return resolved, warnings_out


__all__ = [
    "build_plot_bundle",
    "resolve_plot_requests",
]
