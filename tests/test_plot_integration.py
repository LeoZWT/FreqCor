import configparser
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd


SRC_DIR = Path(__file__).resolve().parents[1] / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from FREQCOR_Main import FREQCOR_Main
from FREQCOR_Read_EP import FREQCOR_Read_EP
from FREQCOR_plot_resolver import build_plot_bundle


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


def make_main_config(output_path):
    config = configparser.ConfigParser()
    config.read_dict(
        {
            "EC_SETUP": {
                "jsite": "TESTSITE",
                "zmeas": "10",
                "disph": "0",
                "rsz": "0.1",
                "rseast": "0.1",
                "rsnorth": "0.1",
            },
            "PROCEDURE_OPTIONS": {
                "gss": "1",
                "sps": "1",
                "plot_hh": "0",
                "plot_main": "0",
                "plot_aux": "0",
                "plot_save": "1",
                "tf_sonic": "0",
                "tf_peltola": "0",
                "eq": "0",
                "classnumwd": "2",
                "classnumrh": "2",
                "classnumcofws": "2",
                "classnumcf_u": "2",
                "classnumcf_s": "2",
            },
            "USER_LIMITS": {
                "hl_cof_min": "0.1",
                "hl_cof_max": "10",
                "fcl_cof_min": "0.1",
                "fcl_cof_max": "10",
                "lel_cof_min": "0.1",
                "lel_cof_max": "10",
                "cospec_abs_limit": "10",
                "hl_cf_u_min": "0.1",
                "hl_cf_s_max": "10",
                "hl_cf_abs_max": "10",
                "fvm": "0",
                "ff": "0",
                "jtmin": "0.1",
                "jtmax": "1.0",
                "varclim": "1.0",
                "tfmin": "0.1",
                "tfmax": "1.0",
            },
            "IO": {
                "output_path": str(output_path),
                "read_routine": "FREQCOR_Read_EP",
            },
        }
    )
    return config


def make_reader_outputs():
    timestamp = "20240501-0030"
    icon_raw = pd.DataFrame({timestamp: [1.0]})
    rcon_raw = pd.DataFrame({timestamp: [0.9]})
    icosp_raw = pd.DataFrame({timestamp: [0.8]})
    freq = pd.Series([0.1], name="freq")
    freqn = pd.DataFrame([[1.0]], columns=[timestamp])
    freqcount = pd.Series([320], name="freqcount")
    meteo_df = pd.DataFrame(
        {
            "Fc": [1.0],
            "FcEP": [1.0],
            "LE": [2.0],
            "LEEP": [2.0],
            "RH": [50.0],
        }
    )
    wind_speed = pd.Series([3.0], name="wind_speed")
    wind_dir = pd.Series([180.0], name="wind_dir")
    ustar = pd.Series([0.3], name="ustar")
    zeta = pd.Series([0.1], name="(z-d)/L")
    flag = pd.Series([0], name="flag")
    legacy_output = [
        1,
        icon_raw,
        rcon_raw,
        icosp_raw,
        1,
        freq,
        freqn,
        freqcount,
        meteo_df,
        wind_speed,
        wind_dir,
        ustar,
        zeta,
        flag,
        flag,
        flag,
        flag,
        flag,
        flag,
        {"massman": 1.0},
    ]
    selected_output = (
        icon_raw,
        rcon_raw,
        icosp_raw,
        meteo_df,
        wind_speed,
        wind_dir,
        ustar,
        zeta,
        flag,
        flag,
        flag,
        flag,
        flag,
    )
    return legacy_output, selected_output


def build_main_plot_bundle(*, include_w_ch4=False):
    spectral = {
        "ts": "spectral-ts",
        "co2": "spectral-co2",
    }
    cospectral = {
        "w_ts": "cospectral-w-ts",
        "w_co2": "cospectral-w-co2",
    }
    phase_family_support = {
        "ts": ["PLOT_HH"],
        "co2": ["PLOT_HH"],
        "w_ts": ["PLOT_HH"],
        "w_co2": ["PLOT_HH"],
    }

    if include_w_ch4:
        cospectral["w_ch4"] = "cospectral-w-ch4"
        phase_family_support["w_ch4"] = ["PLOT_HH"]

    return build_plot_bundle(
        spectral=spectral,
        cospectral=cospectral,
        meta={"phase_family_support": phase_family_support},
    )


def run_main_with_mocks(config, plot_bundle):
    legacy_output, selected_output = make_reader_outputs()

    def fake_read_ep(config_arg, jsite_arg, return_plot_bundle=False):
        if return_plot_bundle:
            return legacy_output, plot_bundle
        return legacy_output

    with patch("FREQCOR_Main.validate_config", return_value=(True, [])) as validate_mock, \
         patch("FREQCOR_Main.print_validation_results") as print_validation_mock, \
         patch("FREQCOR_Main.FREQCOR_Read_EP", side_effect=fake_read_ep) as read_mock, \
         patch("FREQCOR_Main.FREQCOR_Sel_general", return_value=selected_output) as select_mock, \
         patch(
             "FREQCOR_Main.FREQCOR_Compute",
             return_value=({"cof": 1}, 1, {"cf_u": 1}, None, 1, {"cf_s": 1}, None, 1),
         ) as compute_mock, \
         patch(
             "FREQCOR_Main.FREQCOR_Flux",
             return_value=(
                 pd.Series([1.0], name="FccorL"),
                 pd.Series([1.0], name="FccorG"),
                 [1.0],
                 [1.0],
                 [1.0],
             ),
         ) as flux_mock, \
         patch("FREQCOR_Main.FREQCOR_write_outputs") as write_outputs_mock:
        FREQCOR_Main(config)
        return {
            "validate": validate_mock,
            "print_validation": print_validation_mock,
            "read": read_mock,
            "select": select_mock,
            "compute": compute_mock,
            "flux": flux_mock,
            "write_outputs": write_outputs_mock,
        }


class PlotIntegrationTests(unittest.TestCase):
    def test_example_eddypro_reader_exposes_plot_bundle_variables(self):
        config = load_example_config()

        _, plot_bundle = FREQCOR_Read_EP(config, "BE-Lon", return_plot_bundle=True)

        self.assertIn("ts", plot_bundle["spectral"])
        self.assertIn("co2", plot_bundle["spectral"])
        self.assertIn("w_ts", plot_bundle["cospectral"])

    def test_main_uses_new_plot_sections_without_changing_gss_target(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = make_main_config(tmpdir)
            config["PLOT_HH"] = {
                "enabled": "1",
                "spectral_vars": "ts, co2",
                "cospectral_vars": "w_ts, w_co2",
            }

            mocks = run_main_with_mocks(config, build_main_plot_bundle())

        mocks["read"].assert_called_once_with(config, "TESTSITE", return_plot_bundle=True)
        self.assertEqual(1, mocks["compute"].call_args.args[5])
        resolved_sections = mocks["compute"].call_args.kwargs["resolved_plot_sections"]
        self.assertEqual(["ts", "co2"], resolved_sections["PLOT_HH"]["spectral_vars"])
        self.assertEqual(["w_ts", "w_co2"], resolved_sections["PLOT_HH"]["cospectral_vars"])
        self.assertEqual([], mocks["compute"].call_args.kwargs["plot_warning_summary"]["warnings"]["missing_variables"])
        self.assertIs(
            mocks["compute"].call_args.kwargs["plot_warning_summary"],
            mocks["write_outputs"].call_args.kwargs["plot_warning_summary"],
        )

    def test_main_passes_missing_and_unsupported_plot_warnings_to_output_writer(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = make_main_config(tmpdir)
            config["PLOT_HH"] = {
                "enabled": "1",
                "spectral_vars": "ts, h2o",
                "cospectral_vars": "w_ts",
            }
            config["PLOT_CF"] = {
                "enabled": "1",
                "cospectral_vars": "w_ch4",
            }

            mocks = run_main_with_mocks(config, build_main_plot_bundle(include_w_ch4=True))

        warning_summary = mocks["write_outputs"].call_args.kwargs["plot_warning_summary"]["warnings"]
        self.assertEqual(["h2o"], warning_summary["missing_variables"])
        self.assertEqual(
            [
                {
                    "family": "PLOT_CF",
                    "mode": "cospectral",
                    "reason": "phase",
                    "variable": "w_ch4",
                }
            ],
            warning_summary["unsupported_variables"],
        )
        self.assertEqual(["ts"], mocks["compute"].call_args.kwargs["resolved_plot_sections"]["PLOT_HH"]["spectral_vars"])
        self.assertEqual([], mocks["compute"].call_args.kwargs["resolved_plot_sections"]["PLOT_CF"]["cospectral_vars"])


if __name__ == "__main__":
    unittest.main()
