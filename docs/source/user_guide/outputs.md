# Outputs

This page describes generated outputs (CSV tables, LUTs, corrected fluxes, and diagnostic figures).

## Output folder structure

Outputs are written to the folder configured by `output_path`. In the repository example run, outputs are
available under:

`examples/output/`

Filenames include a site name and run metadata (gas, workflow, time window, timestamp).

## CSV outputs

The following CSV files are typically produced.

### Cut-off frequency LUT

- `4_LUT_cof__<site>__<gas>__<mode>__... .csv`

This table stores the cut-off frequency look-up table used by the workflow. In the example run it contains
one row per wind-direction / wind-speed class (depending on configuration), with columns such as:

- `wd_mean`, `wd_max`, `unc_wdclass`
- `ws_mean`, `ws_max`
- `cof_L`, `cof_G`: cut-off frequencies for the Lorentzian / Gaussian transfer-function fits
- `fn_L`, `fn_G`: normalized frequencies
- `unc_*`: uncertainty estimates

### Mean (co)spectra

- `4_mean_cosp__<site>__<gas>__<mode>__... .csv`

This table stores averaged (co)spectra per class and frequency bin. It is primarily used for diagnostics
and plotting.

### Correction factor LUT

- `5_LUT_CF__<site>__<gas>__<mode>__... .csv`

This table stores correction factors (stable/unstable) aggregated by class. In the example output, the file
contains two blocks (`unstable` then `stable`), each providing (among others):

- `wd_mean`, `ws_mean`
- `CF_L`, `CF_G`: correction factors for Lorentzian / Gaussian approaches
- `unc_L`, `unc_G`: uncertainty estimates

### Corrected flux output

- `6_flux_out__<site>__<gas>__<mode>__... .csv`

This is the main half-hourly output time series. In the example output it includes:

- `Timestamp`
- meteorological descriptors used for classification (e.g. `wind_speed (m s-1)`, `wind_dir (deg)`, `(z-d)/L (-)`)
- original flux columns (e.g. `Fc (µmol m-2 s-1)`, `FcEP (µmol m-2 s-1)`)
- corrected fluxes (e.g. `FCcorL`, `FCcorG`)
- correction factors applied (`CF_L`, `CF_G`)

## Diagnostic figures

When plotting is enabled, FREQCOR generates diagnostic figures to help evaluate selection steps, transfer
function fitting, LUT construction, and correction-factor behavior.

With the generalized plotting sections, one requested variable produces one figure file. The generated
basename follows:

- `<plot-family>__<mode>__<variable>__<run_tag>`

Examples:

- `plot_mean_cosp__cospectral__w_co2__BE-Lon__co2__cosp__...`
- `plot_cf__cospectral__w_h2o__unst__BE-Lon__h2o__cosp__...`

In the current phase, this per-variable naming is used for the generalized families that are already
wired to the dispatcher: `PLOT_INDIVIDUAL`, `PLOT_MEAN_COSP`, `PLOT_TF`, and `PLOT_CF`.
For LUT-backed families, figures are still limited to the active target variable of the run; other
requested variables appear in the warning summary instead of aborting the workflow.

The following figures are shown from the example BE-Lon CO2 cospectral run.

### Individual (co)spectra

This figure shows individual (co)spectra contributing to the computation (after initial selection), used to
evaluate variability and potential outliers.

![Individual cospectra (example output)](../_static/example_outputs/2_all_individual_co2__BE-Lon__co2__cosp__all__260324T2302.png)

### Filtering diagnostics

These figures illustrate how data were filtered when estimating cut-off frequencies and correction factors.

![Cut-off frequency filtering (example output)](../_static/example_outputs/3_filtering_cof_gas__BE-Lon__co2__cosp__all__260324T2302.png)

![Correction factor filtering (unstable) (example output)](../_static/example_outputs/3_filtering_CF_H_unst__BE-Lon__co2__cosp__all__260324T2302.png)

### Mean transfer functions and mean cospectra

These figures summarize transfer functions and (co)spectra averaged over classes.

![Mean transfer functions by class (example output)](../_static/example_outputs/4_mean_TF_all_classes__wd1__BE-Lon__co2__cosp__all__260324T2302.png)

![Mean cospectra by class (example output)](../_static/example_outputs/4_mean_cosp_all_classes__wd1__BE-Lon__co2__cosp__all__260324T2302.png)

### Correction factors

These figures show the correction factors as a function of wind speed for stable and unstable regimes.

![Correction factors vs wind speed (stable) (example output)](../_static/example_outputs/5_CF_vs_ws__st__BE-Lon__co2__cosp__all__260324T2302.png)

![Correction factors vs wind speed (unstable) (example output)](../_static/example_outputs/5_CF_vs_ws__unst__BE-Lon__co2__cosp__all__260324T2302.png)

## Plot warning summary

When generalized plot requests contain missing or unsupported variables, FREQCOR does not abort the run.
Instead, it writes a plain-text summary next to the other outputs:

- `7_plot_warnings__<site>__<gas>__<mode>__... .txt`

Typical entries look like:

```text
Missing plotting variables:
- PLOT_HH: h2o

Unsupported plotting variables:
- PLOT_CF cospectral: w_ch4 (unsupported in current phase)
```

The same summary is also printed at the end of the run so missing plot variables are easy to spot in
batch runs.
