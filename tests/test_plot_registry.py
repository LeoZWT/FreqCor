import unittest

from FREQCOR_plot_registry import PLOT_VARIABLES, get_plot_variable


class PlotRegistryTests(unittest.TestCase):
    def test_registry_covers_first_phase_variables_and_metadata(self):
        expected_spectral = {"u", "v", "w", "ts", "co2", "h2o", "o3", "ch4", "n2o"}
        expected_cospectral = {"w_u", "w_v", "w_ts", "w_co2", "w_h2o", "w_o3", "w_ch4", "w_n2o"}

        self.assertEqual(expected_spectral | expected_cospectral, set(PLOT_VARIABLES))

        for name in expected_spectral:
            variable = get_plot_variable(name)
            self.assertEqual("spectral", variable["mode"])
            self.assertEqual({"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP"}, variable["families"])
            self.assertEqual(name, variable["filename_label"])
            self.assertIn("display_label", variable)
            self.assertIn("source_column", variable)

        for name in expected_cospectral:
            variable = get_plot_variable(name)
            self.assertEqual("cospectral", variable["mode"])
            self.assertEqual({"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP", "PLOT_TF"}, variable["families"])
            self.assertEqual(name, variable["filename_label"])
            self.assertIn("display_label", variable)
            self.assertIn("source_column", variable)

        self.assertEqual("CO2", get_plot_variable("co2")["display_label"])
        self.assertEqual("wCO2", get_plot_variable("w_co2")["display_label"])

    def test_registry_contains_core_spectral_and_cospectral_variables(self):
        self.assertIn("u", PLOT_VARIABLES)
        self.assertIn("w_ts", PLOT_VARIABLES)
        self.assertEqual(get_plot_variable("co2")["mode"], "spectral")
        self.assertEqual(get_plot_variable("w_co2")["mode"], "cospectral")


if __name__ == "__main__":
    unittest.main()
