"""Dispatch helpers for generalized per-variable plotting."""

from __future__ import annotations

from copy import deepcopy


def build_plot_filename(family, variable, run_tag, mode):
    """Return a deterministic extension-free filename tag for one plot."""

    family_tag = str(family).strip().lower()
    mode_tag = str(mode).strip().lower()
    variable_tag = str(variable).strip()
    run_tag = str(run_tag).strip()
    return f"{family_tag}__{mode_tag}__{variable_tag}__{run_tag}"


def filter_enabled_family_requests(resolved_requests, family_names):
    """Return only the requested families that are present and enabled."""

    if not resolved_requests:
        return {}

    filtered = {}
    for family_name in family_names:
        family_request = resolved_requests.get(family_name)
        if family_request and family_request.get("enabled"):
            filtered[family_name] = family_request
    return filtered


def _init_family_warning_bucket():
    return {
        "missing_variables": [],
        "missing_records": [],
        "unsupported_variables": [],
        "runtime": [],
    }


def _append_unique(sequence, item):
    if item not in sequence:
        sequence.append(item)


def _copy_warning_sequence(items):
    return [deepcopy(item) for item in items]


def _record_family_warnings(summary, family_name, family_request):
    family_bucket = summary["warnings"]["by_family"].setdefault(
        family_name,
        _init_family_warning_bucket(),
    )

    for variable_name in family_request.get("warnings", {}).get("missing_variables", []):
        _append_unique(family_bucket["missing_variables"], variable_name)
        _append_unique(summary["warnings"]["missing_variables"], variable_name)

    for record in family_request.get("warnings", {}).get("missing_records", []):
        copied = deepcopy(record)
        _append_unique(family_bucket["missing_records"], copied)
        _append_unique(summary["warnings"]["missing_records"], copied)

    for record in family_request.get("warnings", {}).get("unsupported_variables", []):
        copied = deepcopy(record)
        _append_unique(family_bucket["unsupported_variables"], copied)
        _append_unique(summary["warnings"]["unsupported_variables"], copied)


def dispatch_plot_requests(resolved_requests, *, run_tag, plot_handlers):
    """
    Dispatch resolved per-family plotting requests.

    Parameters
    ----------
    resolved_requests : dict
        Output of ``resolve_plot_requests`` or an equivalent structure.
    run_tag : str
        Run identifier appended to every generated file tag.
    plot_handlers : dict
        Mapping of plot family name to a callable accepting keyword-only
        arguments:
        ``family_name``, ``mode_name``, ``variable_entry``, ``file_tag``,
        ``family_request``.

    Returns
    -------
    dict
        Summary containing rendered records and grouped warnings.
    """

    summary = {
        "rendered": [],
        "warnings": {
            "missing_variables": [],
            "missing_records": [],
            "unsupported_variables": [],
            "runtime": [],
            "by_family": {},
        },
    }

    for family_name, family_request in resolved_requests.items():
        _record_family_warnings(summary, family_name, family_request)
        family_bucket = summary["warnings"]["by_family"].setdefault(
            family_name,
            _init_family_warning_bucket(),
        )

        if not family_request.get("enabled"):
            continue

        handler = plot_handlers.get(family_name)
        if handler is None:
            for mode_name in ("spectral", "cospectral"):
                for variable_entry in family_request.get("draw", {}).get(mode_name, []):
                    warning_record = {
                        "family": family_name,
                        "mode": mode_name,
                        "reason": "missing_handler",
                        "message": f"No plot handler registered for {family_name}",
                        "variable": variable_entry["name"],
                    }
                    _append_unique(family_bucket["runtime"], warning_record)
                    _append_unique(summary["warnings"]["runtime"], warning_record)
            continue

        for mode_name in ("spectral", "cospectral"):
            for variable_entry in family_request.get("draw", {}).get(mode_name, []):
                file_tag = build_plot_filename(
                    family_name,
                    variable_entry.get("filename_label", variable_entry["name"]),
                    run_tag,
                    mode=mode_name,
                )
                result = handler(
                    family_name=family_name,
                    mode_name=mode_name,
                    variable_entry=deepcopy(variable_entry),
                    file_tag=file_tag,
                    family_request=family_request,
                )

                status = "rendered"
                if isinstance(result, dict):
                    status = result.get("status", "rendered")

                if status == "rendered":
                    record = {
                        "family": family_name,
                        "mode": mode_name,
                        "variable": variable_entry["name"],
                        "file_tag": file_tag,
                    }
                    if isinstance(result, dict):
                        for key, value in result.items():
                            if key != "status":
                                record[key] = deepcopy(value)
                    summary["rendered"].append(record)
                    continue

                warning_record = {
                    "family": family_name,
                    "mode": mode_name,
                    "reason": "skipped",
                    "message": "",
                    "variable": variable_entry["name"],
                }
                if isinstance(result, dict):
                    warning_record["reason"] = result.get("reason", "skipped")
                    warning_record["message"] = result.get("message", "")
                _append_unique(family_bucket["runtime"], warning_record)
                _append_unique(summary["warnings"]["runtime"], warning_record)

    for family_name, family_bucket in summary["warnings"]["by_family"].items():
        summary["warnings"]["by_family"][family_name] = {
            "missing_variables": _copy_warning_sequence(family_bucket["missing_variables"]),
            "unsupported_variables": _copy_warning_sequence(family_bucket["unsupported_variables"]),
            "runtime": _copy_warning_sequence(family_bucket["runtime"]),
        }

    return summary


def merge_dispatch_summary(target, incoming):
    """Merge one dispatch summary into another in place."""

    if target is None or incoming is None:
        return target

    target.setdefault("rendered", [])
    target.setdefault(
        "warnings",
        {
            "missing_variables": [],
            "missing_records": [],
            "unsupported_variables": [],
            "runtime": [],
            "by_family": {},
        },
    )

    for record in incoming.get("rendered", []):
        _append_unique(target["rendered"], deepcopy(record))

    target_warnings = target["warnings"]
    incoming_warnings = incoming.get("warnings", {})

    for key in ("missing_variables", "missing_records", "unsupported_variables", "runtime"):
        target_warnings.setdefault(key, [])
        for record in incoming_warnings.get(key, []):
            _append_unique(target_warnings[key], deepcopy(record))

    target_warnings.setdefault("by_family", {})
    for family_name, family_bucket in incoming_warnings.get("by_family", {}).items():
        merged_bucket = target_warnings["by_family"].setdefault(
            family_name,
            _init_family_warning_bucket(),
        )
        for key in ("missing_variables", "missing_records", "unsupported_variables", "runtime"):
            for record in family_bucket.get(key, []):
                _append_unique(merged_bucket[key], deepcopy(record))

    return target


__all__ = [
    "build_plot_filename",
    "dispatch_plot_requests",
    "filter_enabled_family_requests",
    "merge_dispatch_summary",
]
