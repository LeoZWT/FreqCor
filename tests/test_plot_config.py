import configparser
import sys
import unittest
import warnings
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from FREQCOR_plot_config import parse_plot_config


def build_config(text):
    config = configparser.ConfigParser()
    config.read_string(text)
    return config


class PlotConfigTests(unittest.TestCase):
    def test_new_sections_override_legacy_flags_and_keep_save_flag(self):
        config = build_config(
            """
            [PROCEDURE_OPTIONS]
            plot_hh = 0
            plot_main = 1
            plot_aux = 1
            plot_save = 0

            [PLOT_TF]
            enabled = 0
            cospectral_vars = w_co2, w_h2o

            [PLOT_CF]
            enabled = 1
            cospectral_vars = w_co2, w_h2o, w_ch4

            [PLOT_LUT]
            enabled = 1
            cospectral_vars = w_co2, w_h2o, w_ch4
            """
        )

        plan = parse_plot_config(config)

        self.assertEqual([0, 1, 1, 0], plan["legacy_plot"])
        self.assertEqual(0, plan["PLOT_TF"]["enabled"])
        self.assertEqual(["w_co2", "w_h2o"], plan["PLOT_TF"]["cospectral_vars"])
        self.assertEqual([], plan["PLOT_MEAN_COSP"]["cospectral_vars"])
        self.assertEqual(1, plan["PLOT_MEAN_COSP"]["enabled"])
        self.assertEqual(1, plan["PLOT_FILTERING"]["enabled"])
        self.assertEqual(["w_co2", "w_h2o", "w_ch4"], plan["PLOT_CF"]["cospectral_vars"])
        self.assertEqual(["w_co2", "w_h2o", "w_ch4"], plan["PLOT_LUT"]["cospectral_vars"])
        self.assertEqual([], plan["warnings"])

    def test_mode_mismatch_returns_warning_objects(self):
        config = build_config(
            """
            [PROCEDURE_OPTIONS]
            plot_hh = 1
            plot_main = 1
            plot_aux = 1
            plot_save = 1

            [PLOT_TF]
            enabled = 1
            spectral_vars = w_co2, ts
            """
        )

        plan = parse_plot_config(config)

        self.assertEqual(2, len(plan["warnings"]))
        self.assertTrue(all(isinstance(item, warnings.WarningMessage) for item in plan["warnings"]))
        warning_text = " ".join(str(item.message) for item in plan["warnings"])
        self.assertIn("w_co2", warning_text)
        self.assertIn("ts", warning_text)
        self.assertEqual([], plan["PLOT_TF"]["spectral_vars"])

    def test_family_incompatible_variable_emits_warning(self):
        config = build_config(
            """
            [PROCEDURE_OPTIONS]
            plot_hh = 1
            plot_main = 1
            plot_aux = 1
            plot_save = 1

            [PLOT_TF]
            enabled = 1
            cospectral_vars = w_u
            """
        )

        plan = parse_plot_config(config)

        self.assertEqual(1, len(plan["warnings"]))
        self.assertTrue(isinstance(plan["warnings"][0], warnings.WarningMessage))
        warning_text = str(plan["warnings"][0].message)
        self.assertIn("w_u", warning_text)
        self.assertIn("PLOT_TF", warning_text)
        self.assertEqual([], plan["PLOT_TF"]["cospectral_vars"])

    def test_spectral_vars_are_allowed_for_spectral_families_and_invalid_entries_are_filtered(self):
        config = build_config(
            """
            [PROCEDURE_OPTIONS]
            plot_hh = 1
            plot_main = 1
            plot_aux = 1
            plot_save = 1

            [PLOT_INDIVIDUAL]
            enabled = 1
            spectral_vars = u, w_u

            [PLOT_MEAN_COSP]
            enabled = 1
            spectral_vars = ts, w_ts
            """
        )

        plan = parse_plot_config(config)

        self.assertEqual(["u"], plan["PLOT_INDIVIDUAL"]["spectral_vars"])
        self.assertEqual(["ts"], plan["PLOT_MEAN_COSP"]["spectral_vars"])
        warning_text = " ".join(str(item.message) for item in plan["warnings"])
        self.assertIn("w_u", warning_text)
        self.assertIn("w_ts", warning_text)

    def test_legacy_fallback_applies_when_new_sections_are_absent(self):
        config = build_config(
            """
            [PROCEDURE_OPTIONS]
            plot_hh = 1
            plot_main = 0
            plot_aux = 1
            plot_save = 1
            """
        )

        plan = parse_plot_config(config)

        self.assertEqual(1, plan["PLOT_HH"]["enabled"])
        self.assertEqual([], plan["PLOT_HH"]["spectral_vars"])
        self.assertEqual([], plan["PLOT_HH"]["cospectral_vars"])
        self.assertEqual(0, plan["PLOT_MEAN_COSP"]["enabled"])
        self.assertEqual(0, plan["PLOT_TF"]["enabled"])
        self.assertEqual(1, plan["PLOT_INDIVIDUAL"]["enabled"])
        self.assertEqual(1, plan["PLOT_FILTERING"]["enabled"])
        self.assertEqual(1, plan["PLOT_CF"]["enabled"])
        self.assertEqual(1, plan["PLOT_LUT"]["enabled"])


if __name__ == "__main__":
    unittest.main()
