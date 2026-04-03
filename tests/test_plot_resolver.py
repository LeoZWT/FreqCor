import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from FREQCOR_plot_resolver import resolve_plot_requests


def make_plot_bundle():
    return {
        "spectral": {
            "u": {
                "name": "u",
                "source_column": "f_nat*spec(u)/var(u)",
                "data": None,
            },
            "ts": {
                "name": "ts",
                "source_column": "f_nat*spec(ts)/var(ts)",
                "data": None,
            },
            "co2": {
                "name": "co2",
                "source_column": "f_nat*spec(co2)/var(co2)",
                "data": None,
            },
        },
        "cospectral": {
            "w_ts": {
                "name": "w_ts",
                "source_column": "f_nat*cospec(w_ts)/cov(w_ts)",
                "data": None,
            },
            "w_co2": {
                "name": "w_co2",
                "source_column": "f_nat*cospec(w_co2)/cov(w_co2)",
                "data": None,
            },
        },
        "meta": {
            "source": "EddyPro",
            "current_phase": "eddypro_reader",
        },
    }


class PlotResolverTests(unittest.TestCase):
    def test_enabled_family_with_no_requested_vars_uses_all_available_compatible_variables(self):
        requests = {
            "PLOT_HH": {
                "enabled": True,
                "spectral_vars": [],
                "cospectral_vars": [],
            }
        }

        resolved, warnings = resolve_plot_requests(requests, make_plot_bundle())

        self.assertEqual(["u", "ts", "co2"], resolved["PLOT_HH"]["spectral_vars"])
        self.assertEqual(["w_ts", "w_co2"], resolved["PLOT_HH"]["cospectral_vars"])
        self.assertEqual([], warnings["missing_variables"])
        self.assertEqual([], warnings["unsupported_variables"])

    def test_requested_variables_missing_from_dataset_are_reported_and_removed(self):
        plot_bundle = make_plot_bundle()
        del plot_bundle["spectral"]["co2"]

        requests = {
            "PLOT_HH": {
                "enabled": True,
                "spectral_vars": ["u", "co2"],
                "cospectral_vars": [],
            }
        }

        resolved, warnings = resolve_plot_requests(requests, plot_bundle)

        self.assertEqual(["u"], resolved["PLOT_HH"]["spectral_vars"])
        self.assertIn("co2", warnings["missing_variables"])
        self.assertEqual(["co2"], resolved["PLOT_HH"]["warnings"]["missing_variables"])

    def test_unsupported_variables_are_reported_for_family_and_phase(self):
        plot_bundle = make_plot_bundle()
        plot_bundle["meta"]["phase_family_support"] = {
            "w_co2": ["PLOT_HH", "PLOT_MEAN_COSP"],
        }

        requests = {
            "PLOT_TF": {
                "enabled": True,
                "spectral_vars": [],
                "cospectral_vars": ["w_u", "w_co2"],
            }
        }

        resolved, warnings = resolve_plot_requests(requests, plot_bundle)

        self.assertEqual([], resolved["PLOT_TF"]["cospectral_vars"])
        self.assertEqual(
            [
                {"family": "PLOT_TF", "mode": "cospectral", "reason": "family", "variable": "w_u"},
                {"family": "PLOT_TF", "mode": "cospectral", "reason": "phase", "variable": "w_co2"},
            ],
            warnings["unsupported_variables"],
        )


if __name__ == "__main__":
    unittest.main()
