# FreqCor Plotting Generalization Design

Date: 2026-04-03

## Summary

This design expands FREQCOR's plotting system from a gas-centric, mostly hard-coded workflow into a configurable plotting layer that can render multiple spectral and cospectral variables in a single run. The goal is to make plotting more useful for sonic-only experiments and richer EddyPro exports without changing the mathematical correction target of the current pipeline.

The implementation scope of this spec is limited to plotting generalization. The existing correction target remains controlled by `gss`. A later follow-on project may extend the main processing chain to support sonic-only or `H`-only correction outputs.

## Problem

The current codebase supports plotting in both spectral and cospectral modes, but plotting is effectively bound to the current correction target and legacy switches:

- plotting is controlled through coarse flags such as `plot_hh`, `plot_main`, `plot_aux`, and `plot_save`
- variable selection is mostly implicit and tied to `gss`
- different plot families cannot independently request different variable sets
- missing variables are handled inconsistently because plotting logic is spread across multiple modules

This prevents users from treating FREQCOR as a broader `(co)spectra` diagnostics tool. It is especially limiting for datasets that contain only sonic wind and sonic temperature, or for datasets with multiple gas channels that users want to inspect together even though the correction workflow still operates on one target variable at a time.

## Goals

- Add highly configurable plotting through `.ini` sections, with one section per plot family.
- Support semantic variable names instead of raw EddyPro column names.
- Allow multiple gas variables to be requested in the same run for plotting.
- Keep each requested variable as its own output figure rather than overlaying many variables on one plot.
- Warn and continue when a requested variable is unavailable, and emit a final missing-variable summary.
- Preserve backward compatibility with existing plotting flags, with new plot sections taking precedence when present.
- Keep the current correction workflow intact. `gss` continues to define the correction target.

## Non-Goals

- Do not add sonic-only or `H`-only correction outputs in this phase.
- Do not change the mathematics of transfer-function fitting, LUT construction, or flux correction.
- Do not redesign the entire reader stack for every supported input format in one pass.
- Do not remove existing plot flags or break existing `.ini` files.

## Scope

This spec covers:

- new plot configuration sections
- semantic plotting variable names
- internal variable registry and plotting request resolution
- per-plot-family variable dispatch
- missing-variable reporting
- backward compatibility behavior

This spec does not cover:

- adding a new correction target for sensible heat
- adding new scientific variables beyond those already present in current EddyPro exports
- changing output CSV structure for corrected fluxes

## User-Facing Configuration

### New Plot Sections

Add independent configuration sections for plot families. The initial set is:

- `[PLOT_HH]`
- `[PLOT_INDIVIDUAL]`
- `[PLOT_MEAN_COSP]`
- `[PLOT_TF]`
- `[PLOT_FILTERING]`
- `[PLOT_CF]`
- `[PLOT_LUT]`

Each section uses the same field shape:

```ini
[PLOT_HH]
enabled = 1
spectral_vars = u,v,w,ts,co2,ch4
cospectral_vars = w_u,w_v,w_ts,w_co2,w_ch4
```

Field definitions:

- `enabled`
  - `0` disables the plot family
  - `1` enables the plot family
- `spectral_vars`
  - comma-separated semantic variable names for spectral-mode plots
- `cospectral_vars`
  - comma-separated semantic variable names for cospectral-mode plots

If a plot family only uses one mode internally, the irrelevant list is ignored with a warning only when explicitly configured with incompatible values.

### Legacy Flag Compatibility

The existing plotting options remain valid:

- `plot_hh`
- `plot_main`
- `plot_aux`
- `plot_save`

Compatibility rules:

- if no new `[PLOT_*]` section is present, behavior stays unchanged
- if a new `[PLOT_*]` section is present for a given plot family, that section overrides the legacy flag mapping for that family
- `plot_save` remains the global save/display switch for all plot families in this phase

This keeps existing `.ini` files working while allowing newer, fine-grained plot configuration to take precedence.

## Semantic Variable Names

Users configure variables using semantic names, not raw EddyPro column names.

### Supported Spectral Variables

- `u`
- `v`
- `w`
- `ts`
- `co2`
- `h2o`
- `o3`
- `ch4`
- `n2o`

### Supported Cospectral Variables

- `w_u`
- `w_v`
- `w_ts`
- `w_co2`
- `w_h2o`
- `w_o3`
- `w_ch4`
- `w_n2o`

The EddyPro placeholder channels such as `none` or `w_none` are not exposed as public configuration variables in this phase.

## Internal Design

### 1. Plot Variable Registry

Introduce a dedicated registry module, for example `src/FREQCOR_plot_registry.py`, that defines:

- semantic variable name
- mode: `spectral` or `cospectral`
- raw EddyPro source column name
- supported plot families
- display label for titles and filenames

Example mapping entries:

- `u -> f_nat*spec(u)/var(u)`
- `ts -> f_nat*spec(ts)/var(ts)`
- `w_ts -> f_nat*cospec(w_ts)/cov(w_ts)`
- `w_co2 -> f_nat*cospec(w_co2)/cov(w_co2)`

This registry becomes the only place where semantic names are translated to raw columns.

### 2. Plot Config Parser

Introduce a parser module, for example `src/FREQCOR_plot_config.py`, responsible for:

- reading `[PLOT_*]` sections
- normalizing comma-separated lists
- validating variable names against the registry
- validating mode compatibility for each plot family
- applying backward compatibility rules when no new section exists

The parser output is a normalized plotting request object. It is not responsible for checking whether a requested variable is present in the current dataset.

### 3. Plot Data Resolver

Introduce a resolver module, for example `src/FREQCOR_plot_resolver.py`, responsible for:

- receiving the normalized plotting request
- receiving the available spectral and cospectral variables from the current dataset
- computing:
  - variables that are available and should be drawn
  - variables requested but missing from the dataset
  - variables requested but not valid for the current plot family or mode

The resolver returns a per-plot-family resolved request and a structured warning summary.

### 4. Plot Dispatcher

Introduce a dispatcher module, for example `src/FREQCOR_plot_dispatch.py`, responsible for:

- iterating over plot families
- iterating over variables within each enabled family
- calling existing plotting functions once per variable
- building consistent filenames per variable and plot family

This keeps individual plotting functions focused on rendering a single figure for a single variable.

## Data Flow

### Current Constraint

`FREQCOR_Read_EP.py` currently reads:

- algorithm inputs tied to the selected correction target
- some additional `(co)spectra` data used as reference

That is not sufficient for generalized plotting because generalized plotting needs a mode-aware dictionary of every available spectral and cospectral variable, not just the selected gas path.

### Proposed Plot Bundle

Extend the EddyPro reader path to build a `plot_bundle` alongside the existing algorithm outputs.

Suggested structure:

```text
plot_bundle = {
  "spectral": {
    "u": ...,
    "v": ...,
    "w": ...,
    "ts": ...,
    "co2": ...,
    ...
  },
  "cospectral": {
    "w_u": ...,
    "w_v": ...,
    "w_ts": ...,
    "w_co2": ...,
    ...
  },
  "meta": {
    "freq": ...,
    "freqn": ...,
    "wind_speed": ...,
    "zeta": ...,
    "timestamps": ...
  }
}
```

This plot bundle is used only by plotting. The correction workflow continues to consume the existing algorithm data structures.

### Reader Scope

In this phase, full generalized plotting support is required for `FREQCOR_Read_EP`.

For other readers such as `FREQCOR_Read_TOF`, acceptable behavior in this phase is:

- either reduced plotting support with explicit warnings
- or fallback to legacy plotting behavior

The implementation plan should choose the lower-risk option unless extending the alternate reader is trivial.

## Plot Family Semantics

Each plot family is independently configurable.

### `[PLOT_HH]`

Used for single half-hour spectral or cospectral plots. Each requested variable produces its own figure.

### `[PLOT_INDIVIDUAL]`

Used for aggregate visualizations over all individual spectral or cospectral curves for one variable at a time.

### `[PLOT_MEAN_COSP]`

Used for class-averaged `(co)spectra`. The name is kept for compatibility, but the implementation must support both spectral and cospectral variables.

### `[PLOT_TF]`

Controls transfer-function plots. Requested variables must be filtered to variables for which transfer-function plots are meaningful in the current workflow.

### `[PLOT_FILTERING]`

Controls diagnostic plots related to filtering. Requested variables may be reduced further if the existing filtering visualizations are inherently tied to algorithm stages rather than arbitrary variables. If a variable-specific filtering plot is unsupported, the resolver should record an explanatory warning instead of failing.

### `[PLOT_CF]`

Controls correction-factor versus wind-speed plots. This plot family may remain limited to variables with existing correction-factor support in the current phase. Unsupported combinations are warned and skipped.

### `[PLOT_LUT]`

Controls LUT-related diagnostics. As with `[PLOT_CF]`, if a plot is intrinsically tied to the current correction target, the dispatcher may only render compatible requested variables and must report skipped ones clearly.

## Error Handling

### Configuration Errors

These should fail fast:

- unknown semantic variable names
- malformed section values
- invalid boolean-like values for `enabled`

### Data Availability Problems

These should warn and continue:

- requested variable not present in the current input dataset
- requested variable incompatible with the current plot family
- requested variable unsupported for the current reader path in this phase

At the end of the run, FREQCOR writes or prints a summary that groups skipped variables by reason.

## Output Naming

Each requested variable is rendered separately. Filenames should include:

- plot family
- semantic variable name
- existing `run_tag`

Example patterns:

- `2_hh_spec__u__{run_tag}.png`
- `2_hh_cosp__w_ts__{run_tag}.png`
- `4_mean_spec__co2__{run_tag}.png`
- `4_mean_cosp__w_ch4__{run_tag}.png`

The implementation plan may refine the exact numeric prefixes, but the naming must be deterministic and collision-free.

## Testing Strategy

### Configuration Tests

- new `[PLOT_*]` sections parse correctly
- legacy plotting still works when no new sections are present
- new sections override legacy behavior for the corresponding plot family

### Registry and Resolver Tests

- semantic names map to correct raw columns
- incompatible variables are rejected or warned appropriately
- missing variables are collected in the final summary

### Plot Dispatch Tests

- multiple requested variables in one family produce multiple figures
- each variable gets its own output file
- filename collisions do not occur

### Regression Tests

- existing example runs without `[PLOT_*]` keep current plotting behavior
- current gas-targeted runs still complete without changing correction outputs

## Implementation Phasing

### Phase 1: Plotting Generalization

Deliverables:

- variable registry
- plot config parser
- plot data resolver
- plot dispatcher
- `.ini` support for `[PLOT_*]`
- missing-variable warning summary
- backward compatibility with existing plotting flags

### Phase 2: Sonic-Only or `H`-Only Workflow

This is explicitly out of scope for this spec. It should be handled by a separate design and implementation plan after Phase 1 is complete and validated.

## Rationale for Scope

The plotting system is the clearest current need and the least risky foundation. It also creates reusable infrastructure for future sonic-only support. Trying to solve plotting generalization and `H`-only correction in one implementation cycle would mix a UI/configuration expansion with a scientific-workflow extension, which would increase planning risk and make regression control harder.

## Approval Criteria

This spec is ready for implementation planning when:

- plot families are independently configurable via new `.ini` sections
- semantic variable names are the public interface
- multiple gases can be requested in a single plotting run
- each variable produces its own figure
- missing variables warn and summarize instead of aborting the run
- legacy plot flags remain compatible
- the correction target remains controlled by `gss`
