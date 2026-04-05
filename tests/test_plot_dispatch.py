import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from FREQCOR_plot_dispatch import (
    build_plot_filename,
    dispatch_plot_requests,
    filter_enabled_family_requests,
)


def make_resolved_requests():
    return {
        "PLOT_HH": {
            "enabled": True,
            "spectral_vars": ["u", "ts"],
            "cospectral_vars": [],
            "draw": {
                "spectral": [
                    {
                        "name": "u",
                        "mode": "spectral",
                        "display_label": "u",
                        "filename_label": "u",
                        "data": {"series": [1, 2, 3]},
                    },
                    {
                        "name": "ts",
                        "mode": "spectral",
                        "display_label": "Ts",
                        "filename_label": "ts",
                        "data": {"series": [4, 5, 6]},
                    },
                ],
                "cospectral": [],
            },
            "warnings": {
                "missing_variables": [],
                "unsupported_variables": [],
            },
        },
        "PLOT_CF": {
            "enabled": True,
            "spectral_vars": [],
            "cospectral_vars": ["w_co2"],
            "draw": {
                "spectral": [],
                "cospectral": [
                    {
                        "name": "w_co2",
                        "mode": "cospectral",
                        "display_label": "wCO2",
                        "filename_label": "w_co2",
                        "data": {"series": [7, 8, 9]},
                    }
                ],
            },
            "warnings": {
                "missing_variables": ["w_h2o"],
                "unsupported_variables": [
                    {
                        "family": "PLOT_CF",
                        "mode": "cospectral",
                        "reason": "family",
                        "variable": "w_u",
                    }
                ],
            },
        },
        "PLOT_DISABLED": {
            "enabled": False,
            "spectral_vars": ["u"],
            "cospectral_vars": [],
            "draw": {
                "spectral": [
                    {
                        "name": "u",
                        "mode": "spectral",
                        "display_label": "u",
                        "filename_label": "u",
                        "data": {"series": [10]},
                    }
                ],
                "cospectral": [],
            },
            "warnings": {
                "missing_variables": [],
                "unsupported_variables": [],
            },
        },
    }


class PlotDispatchTests(unittest.TestCase):
    def test_filename_contains_family_variable_and_run_tag(self):
        name = build_plot_filename("PLOT_HH", "u", "demo_run", mode="spectral")

        self.assertEqual("plot_hh__spectral__u__demo_run", name)

    def test_dispatch_renders_one_file_per_variable(self):
        resolved_requests = make_resolved_requests()
        calls = []

        def handler(*, family_name, mode_name, variable_entry, file_tag, family_request):
            calls.append(
                {
                    "family_name": family_name,
                    "mode_name": mode_name,
                    "variable_name": variable_entry["name"],
                    "display_label": variable_entry["display_label"],
                    "file_tag": file_tag,
                    "family_request": family_request,
                }
            )
            return {"status": "rendered"}

        summary = dispatch_plot_requests(
            resolved_requests,
            run_tag="demo_run",
            plot_handlers={
                "PLOT_HH": handler,
                "PLOT_CF": handler,
            },
        )

        self.assertEqual(
            [
                "plot_hh__spectral__u__demo_run",
                "plot_hh__spectral__ts__demo_run",
                "plot_cf__cospectral__w_co2__demo_run",
            ],
            [call["file_tag"] for call in calls],
        )
        self.assertEqual(["u", "ts", "w_co2"], [call["variable_name"] for call in calls])
        self.assertEqual(
            ["u", "Ts", "wCO2"],
            [call["display_label"] for call in calls],
        )
        self.assertEqual(3, len(summary["rendered"]))

    def test_dispatch_collects_resolver_and_runtime_warnings(self):
        resolved_requests = make_resolved_requests()

        def hh_handler(**kwargs):
            return {"status": "rendered"}

        def cf_handler(**kwargs):
            return {
                "status": "skipped",
                "reason": "unsupported",
                "message": "CF plotting not supported for this variable",
            }

        summary = dispatch_plot_requests(
            resolved_requests,
            run_tag="demo_run",
            plot_handlers={
                "PLOT_HH": hh_handler,
                "PLOT_CF": cf_handler,
            },
        )

        self.assertEqual(["w_h2o"], summary["warnings"]["missing_variables"])
        self.assertEqual(
            [
                {
                    "family": "PLOT_CF",
                    "mode": "cospectral",
                    "reason": "family",
                    "variable": "w_u",
                }
            ],
            summary["warnings"]["unsupported_variables"],
        )
        self.assertEqual(
            [
                {
                    "family": "PLOT_CF",
                    "mode": "cospectral",
                    "reason": "unsupported",
                    "message": "CF plotting not supported for this variable",
                    "variable": "w_co2",
                }
            ],
            summary["warnings"]["runtime"],
        )

    def test_filter_enabled_family_requests_ignores_missing_or_disabled_lut_mean_families(self):
        requests = {
            "PLOT_INDIVIDUAL": {
                "enabled": True,
                "draw": {"spectral": [], "cospectral": []},
                "warnings": {},
            },
            "PLOT_TF": {
                "enabled": False,
                "draw": {"spectral": [], "cospectral": []},
                "warnings": {},
            },
        }

        filtered = filter_enabled_family_requests(requests, ("PLOT_TF", "PLOT_MEAN_COSP"))

        self.assertEqual({}, filtered)


if __name__ == "__main__":
    unittest.main()
