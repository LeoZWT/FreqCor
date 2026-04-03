"""Registry of plotting variables and their source metadata."""

from types import MappingProxyType


SPECTRAL_FAMILIES = {"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP"}
COSPECTRAL_FAMILIES = set(SPECTRAL_FAMILIES)
TF_SUPPORTED_COSPECTRAL_FAMILIES = COSPECTRAL_FAMILIES | {"PLOT_TF"}
CF_LUT_SUPPORTED_COSPECTRAL_FAMILIES = COSPECTRAL_FAMILIES | {"PLOT_CF", "PLOT_LUT"}
TF_AND_CF_LUT_SUPPORTED_GAS_COSPECTRAL_FAMILIES = CF_LUT_SUPPORTED_COSPECTRAL_FAMILIES | {"PLOT_TF"}


def _build_entry(name, mode, display_label, families):
    if mode == "spectral":
        source_column = f"f_nat*spec({name})/var({name})"
    else:
        source_column = f"f_nat*cospec({name})/cov({name})"

    return MappingProxyType({
        "mode": mode,
        "source_column": source_column,
        "display_label": display_label,
        "filename_label": name,
        "families": frozenset(families),
    })


def _build_plot_variables():
    return {
        "u": _build_entry("u", "spectral", "u", SPECTRAL_FAMILIES),
        "v": _build_entry("v", "spectral", "v", SPECTRAL_FAMILIES),
        "w": _build_entry("w", "spectral", "w", SPECTRAL_FAMILIES),
        "ts": _build_entry("ts", "spectral", "Ts", SPECTRAL_FAMILIES),
        "co2": _build_entry("co2", "spectral", "CO2", SPECTRAL_FAMILIES),
        "h2o": _build_entry("h2o", "spectral", "H2O", SPECTRAL_FAMILIES),
        "o3": _build_entry("o3", "spectral", "O3", SPECTRAL_FAMILIES),
        "ch4": _build_entry("ch4", "spectral", "CH4", SPECTRAL_FAMILIES),
        "n2o": _build_entry("n2o", "spectral", "N2O", SPECTRAL_FAMILIES),
        "w_u": _build_entry("w_u", "cospectral", "wu", COSPECTRAL_FAMILIES),
        "w_v": _build_entry("w_v", "cospectral", "wv", COSPECTRAL_FAMILIES),
        "w_ts": _build_entry("w_ts", "cospectral", "wTs", COSPECTRAL_FAMILIES),
        "w_co2": _build_entry("w_co2", "cospectral", "wCO2", TF_AND_CF_LUT_SUPPORTED_GAS_COSPECTRAL_FAMILIES),
        "w_h2o": _build_entry("w_h2o", "cospectral", "wH2O", TF_AND_CF_LUT_SUPPORTED_GAS_COSPECTRAL_FAMILIES),
        "w_o3": _build_entry("w_o3", "cospectral", "wO3", CF_LUT_SUPPORTED_COSPECTRAL_FAMILIES),
        "w_ch4": _build_entry("w_ch4", "cospectral", "wCH4", CF_LUT_SUPPORTED_COSPECTRAL_FAMILIES),
        "w_n2o": _build_entry("w_n2o", "cospectral", "wN2O", CF_LUT_SUPPORTED_COSPECTRAL_FAMILIES),
    }


PLOT_VARIABLES = MappingProxyType(_build_plot_variables())


def get_plot_variable(name):
    return PLOT_VARIABLES[name]
