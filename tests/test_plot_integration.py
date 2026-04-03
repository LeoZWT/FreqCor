import configparser
import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from FREQCOR_Read_EP import FREQCOR_Read_EP


def load_example_config():
    repo_root = Path(__file__).resolve().parents[1]
    config_path = repo_root / "examples" / "metadata" / "FREQCOR_config_example.ini"
    config = configparser.ConfigParser()
    config.read(config_path)
    config["TIME_WINDOW"]["enable_time_window"] = "1"
    config["TIME_WINDOW"]["start_datetime"] = "2024-05-01 00:30"
    config["TIME_WINDOW"]["end_datetime"] = "2024-05-01 00:30"
    config["PROCESSED_DATA"]["enable_loading"] = "0"
    config["PROCESSED_DATA"]["enable_saving"] = "0"
    return config


class PlotIntegrationTests(unittest.TestCase):
    def test_example_eddypro_reader_exposes_plot_bundle_variables(self):
        config = load_example_config()

        _, plot_bundle = FREQCOR_Read_EP(config, "BE-Lon", return_plot_bundle=True)

        self.assertIn("ts", plot_bundle["spectral"])
        self.assertIn("co2", plot_bundle["spectral"])
        self.assertIn("w_ts", plot_bundle["cospectral"])


if __name__ == "__main__":
    unittest.main()
