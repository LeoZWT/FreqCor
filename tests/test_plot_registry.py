import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import FREQCOR_plot_registry as registry_module
from FREQCOR_plot_registry import PLOT_VARIABLES, get_plot_variable


class PlotRegistryTests(unittest.TestCase):
    def test_registry_covers_first_phase_variables_and_metadata(self):
        expected_spectral = {"u", "v", "w", "ts", "co2", "h2o", "o3", "ch4", "n2o"}
        expected_cospectral = {"w_u", "w_v", "w_ts", "w_co2", "w_h2o", "w_o3", "w_ch4", "w_n2o"}
        expected_source_columns = {
            "u": "f_nat*spec(u)/var(u)",
            "v": "f_nat*spec(v)/var(v)",
            "w": "f_nat*spec(w)/var(w)",
            "ts": "f_nat*spec(ts)/var(ts)",
            "co2": "f_nat*spec(co2)/var(co2)",
            "h2o": "f_nat*spec(h2o)/var(h2o)",
            "o3": "f_nat*spec(o3)/var(o3)",
            "ch4": "f_nat*spec(ch4)/var(ch4)",
            "n2o": "f_nat*spec(n2o)/var(n2o)",
            "w_u": "f_nat*cospec(w_u)/cov(w_u)",
            "w_v": "f_nat*cospec(w_v)/cov(w_v)",
            "w_ts": "f_nat*cospec(w_ts)/cov(w_ts)",
            "w_co2": "f_nat*cospec(w_co2)/cov(w_co2)",
            "w_h2o": "f_nat*cospec(w_h2o)/cov(w_h2o)",
            "w_o3": "f_nat*cospec(w_o3)/cov(w_o3)",
            "w_ch4": "f_nat*cospec(w_ch4)/cov(w_ch4)",
            "w_n2o": "f_nat*cospec(w_n2o)/cov(w_n2o)",
        }
        core_cospectral_families = {"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP"}
        tf_supported_cospectra = {"w_co2", "w_h2o"}
        cf_lut_supported_cospectra = {"w_co2", "w_h2o", "w_o3", "w_ch4", "w_n2o"}

        self.assertEqual(expected_spectral | expected_cospectral, set(PLOT_VARIABLES))

        for name in expected_spectral:
            variable = get_plot_variable(name)
            self.assertEqual("spectral", variable["mode"])
            self.assertEqual({"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP"}, variable["families"])
            self.assertEqual(name, variable["filename_label"])
            self.assertEqual(expected_source_columns[name], variable["source_column"])
            self.assertIn("display_label", variable)

        for name in expected_cospectral:
            variable = get_plot_variable(name)
            self.assertEqual("cospectral", variable["mode"])
            expected_families = set(core_cospectral_families)
            if name in tf_supported_cospectra:
                expected_families.add("PLOT_TF")
            if name in cf_lut_supported_cospectra:
                expected_families.update({"PLOT_CF", "PLOT_LUT"})
            self.assertEqual(expected_families, variable["families"])
            self.assertEqual(name, variable["filename_label"])
            self.assertEqual(expected_source_columns[name], variable["source_column"])
            self.assertIn("display_label", variable)

        self.assertNotIn("PLOT_CF", get_plot_variable("w_u")["families"])
        self.assertNotIn("PLOT_LUT", get_plot_variable("w_ts")["families"])

        self.assertEqual("CO2", get_plot_variable("co2")["display_label"])
        self.assertEqual("wCO2", get_plot_variable("w_co2")["display_label"])

    def test_registry_contains_core_spectral_and_cospectral_variables(self):
        self.assertIn("u", PLOT_VARIABLES)
        self.assertIn("w_ts", PLOT_VARIABLES)
        self.assertEqual(get_plot_variable("co2")["mode"], "spectral")
        self.assertEqual(get_plot_variable("w_co2")["mode"], "cospectral")

    def test_registry_entries_are_read_only_for_callers(self):
        variable = get_plot_variable("co2")

        with self.assertRaises(TypeError):
            variable["mode"] = "cospectral"

        self.assertIsInstance(variable["families"], frozenset)

        with self.assertRaises(TypeError):
            PLOT_VARIABLES["co2"] = variable

    def test_registry_does_not_expose_a_mutable_backing_store(self):
        self.assertFalse(hasattr(registry_module, "_PLOT_VARIABLES"))


if __name__ == "__main__":
    unittest.main()
