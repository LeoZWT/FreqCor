# FreqCor Plotting Generalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generalize FREQCOR plotting so each plot family can independently request multiple semantic spectral and cospectral variables from `.ini` configuration while keeping the existing correction target logic unchanged.

**Architecture:** Add a plotting configuration layer between config parsing and concrete plotting functions. The new layer consists of a variable registry, a plot config parser, a data resolver that matches requested variables to the current dataset, and a dispatcher that emits one figure per variable per plot family. Existing correction code remains keyed off `gss`; only plotting gains multi-variable flexibility in this phase.

**Tech Stack:** Python 3.10, `configparser`, `pandas`, `matplotlib`, standard-library `unittest`, existing FREQCOR modules.

---

## File Structure

### New files

- `D:\FreqCor\src\FREQCOR_plot_registry.py`
  - Semantic plotting variable registry. Maps public names like `u`, `w_ts`, `w_co2` to mode, EddyPro source column, supported plot families, and display metadata.
- `D:\FreqCor\src\FREQCOR_plot_config.py`
  - Reads `[PLOT_*]` sections, normalizes values, validates names against the registry, and applies legacy fallback rules.
- `D:\FreqCor\src\FREQCOR_plot_resolver.py`
  - Resolves configured variable requests against the variables actually present in the current run. Produces resolved requests plus structured warnings.
- `D:\FreqCor\src\FREQCOR_plot_dispatch.py`
  - Drives per-family, per-variable plot generation and handles consistent file naming plus end-of-run warning summaries.
- `D:\FreqCor\tests\__init__.py`
  - Marks the new test package.
- `D:\FreqCor\tests\test_plot_registry.py`
  - Unit tests for the registry and semantic variable coverage.
- `D:\FreqCor\tests\test_plot_config.py`
  - Unit tests for parsing `[PLOT_*]` sections and legacy fallback behavior.
- `D:\FreqCor\tests\test_plot_resolver.py`
  - Unit tests for availability checks, mode mismatches, and missing-variable summaries.
- `D:\FreqCor\tests\test_plot_dispatch.py`
  - Dispatcher tests using stub plotters and temporary output folders.
- `D:\FreqCor\tests\test_plot_integration.py`
  - High-level integration tests for the `FREQCOR_Read_EP` plot bundle and the `FREQCOR_Main` plotting path.

### Modified files

- `D:\FreqCor\src\FREQCOR_Read_EP.py`
  - Build a mode-aware `plot_bundle` with all available spectral and cospectral variables for EddyPro runs.
- `D:\FreqCor\src\FREQCOR_Main.py`
  - Parse new plot configuration, call the resolver/dispatcher, and preserve the existing `gss`-driven correction path.
- `D:\FreqCor\src\FREQCOR_plot.py`
  - Accept per-variable metadata from the dispatcher and keep existing plotting functions usable for one-variable-at-a-time rendering.
- `D:\FreqCor\src\FREQCOR_LUT_cof.py`
  - Route class-averaged `(co)spectra` and transfer-function plotting through the new dispatcher inputs where needed.
- `D:\FreqCor\src\FREQCOR_LUT_CF.py`
  - Route CF-related plotting through the new dispatcher-compatible interface and enforce variable compatibility warnings.
- `D:\FreqCor\examples\metadata\FREQCOR_config_example.ini`
  - Add commented examples for the new `[PLOT_*]` sections while preserving old flags.
- `D:\FreqCor\docs\source\user_guide\configuration.md`
  - Document the new plot sections, semantic variable names, and compatibility rules.
- `D:\FreqCor\docs\source\user_guide\outputs.md`
  - Document one-file-per-variable figure outputs and warning summary behavior.
- `D:\FreqCor\README.md`
  - Briefly mention configurable multi-variable plotting in the installation/usage overview.

## Task 1: Establish Test Scaffolding And Plot Registry

**Files:**
- Create: `D:\FreqCor\tests\__init__.py`
- Create: `D:\FreqCor\tests\test_plot_registry.py`
- Create: `D:\FreqCor\src\FREQCOR_plot_registry.py`
- Modify: `D:\FreqCor\setup.py`

- [ ] **Step 1: Create the test package marker**

```python
# D:\FreqCor\tests\__init__.py
"""Test package for FREQCOR plotting generalization."""
```

- [ ] **Step 2: Write the failing registry test**

```python
# D:\FreqCor\tests\test_plot_registry.py
import unittest

from FREQCOR_plot_registry import PLOT_VARIABLES, get_plot_variable


class PlotRegistryTests(unittest.TestCase):
    def test_registry_contains_core_spectral_and_cospectral_variables(self):
        self.assertIn("u", PLOT_VARIABLES)
        self.assertIn("w_ts", PLOT_VARIABLES)
        self.assertEqual(get_plot_variable("co2")["mode"], "spectral")
        self.assertEqual(get_plot_variable("w_co2")["mode"], "cospectral")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run the registry test to verify it fails**

Run:

```powershell
python -m unittest tests.test_plot_registry -v
```

Expected: FAIL with `ModuleNotFoundError` for `FREQCOR_plot_registry`.

- [ ] **Step 4: Implement the minimal registry module**

```python
# D:\FreqCor\src\FREQCOR_plot_registry.py
PLOT_VARIABLES = {
    "u": {"mode": "spectral", "source_column": "f_nat*spec(u)/var(u)", "families": {"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP"}},
    "w_ts": {"mode": "cospectral", "source_column": "f_nat*cospec(w_ts)/cov(w_ts)", "families": {"PLOT_HH", "PLOT_INDIVIDUAL", "PLOT_MEAN_COSP", "PLOT_TF"}},
}


def get_plot_variable(name):
    return PLOT_VARIABLES[name]
```

- [ ] **Step 5: Expand the registry to full first-phase coverage**

Add all variables defined by the spec:

- spectral: `u`, `v`, `w`, `ts`, `co2`, `h2o`, `o3`, `ch4`, `n2o`
- cospectral: `w_u`, `w_v`, `w_ts`, `w_co2`, `w_h2o`, `w_o3`, `w_ch4`, `w_n2o`

Also add display labels, filename-safe labels, and supported plot family sets.

- [ ] **Step 6: Make the new module installable**

Add the new module name to `py_modules` in `D:\FreqCor\setup.py`.

- [ ] **Step 7: Run the registry test to verify it passes**

Run:

```powershell
python -m unittest tests.test_plot_registry -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```powershell
git add tests/__init__.py tests/test_plot_registry.py src/FREQCOR_plot_registry.py setup.py
git commit -m "test: add plotting variable registry"
```

## Task 2: Add Plot Config Parsing And Legacy Compatibility

**Files:**
- Create: `D:\FreqCor\src\FREQCOR_plot_config.py`
- Create: `D:\FreqCor\tests\test_plot_config.py`
- Modify: `D:\FreqCor\examples\metadata\FREQCOR_config_example.ini`

- [ ] **Step 1: Write the failing config parser tests**

```python
# D:\FreqCor\tests\test_plot_config.py
import configparser
import unittest

from FREQCOR_plot_config import parse_plot_config


class PlotConfigTests(unittest.TestCase):
    def test_new_plot_sections_override_legacy_flags(self):
        cfg = configparser.ConfigParser()
        cfg.read_dict({
            "PROCEDURE_OPTIONS": {"plot_hh": "0", "plot_main": "0", "plot_aux": "0", "plot_save": "1"},
            "PLOT_HH": {"enabled": "1", "spectral_vars": "u,ts", "cospectral_vars": "w_ts"},
        })
        plan = parse_plot_config(cfg)
        self.assertTrue(plan["PLOT_HH"]["enabled"])
        self.assertEqual(plan["PLOT_HH"]["spectral_vars"], ["u", "ts"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the config parser tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_plot_config -v
```

Expected: FAIL with `ModuleNotFoundError` for `FREQCOR_plot_config`.

- [ ] **Step 3: Implement parsing helpers and normalization**

```python
# D:\FreqCor\src\FREQCOR_plot_config.py
def _split_list(value):
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_plot_config(config):
    return {
        "PLOT_HH": {
            "enabled": True,
            "spectral_vars": ["u", "ts"],
            "cospectral_vars": ["w_ts"],
        }
    }
```

- [ ] **Step 4: Replace the stub with full config parsing**

Implement:

- independent parsing for `[PLOT_HH]`, `[PLOT_INDIVIDUAL]`, `[PLOT_MEAN_COSP]`, `[PLOT_TF]`, `[PLOT_FILTERING]`, `[PLOT_CF]`, `[PLOT_LUT]`
- legacy fallback when new sections are absent
- semantic name validation using `FREQCOR_plot_registry`
- compatible warning objects for mode mismatches

- [ ] **Step 5: Add commented example sections to the sample `.ini`**

Document the new sections in `D:\FreqCor\examples\metadata\FREQCOR_config_example.ini` without breaking the current example run.

- [ ] **Step 6: Run the parser tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_plot_config -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```powershell
git add src/FREQCOR_plot_config.py tests/test_plot_config.py examples/metadata/FREQCOR_config_example.ini
git commit -m "feat: parse generalized plotting config"
```

## Task 3: Build EddyPro Plot Bundle And Availability Resolver

**Files:**
- Create: `D:\FreqCor\src\FREQCOR_plot_resolver.py`
- Create: `D:\FreqCor\tests\test_plot_resolver.py`
- Create: `D:\FreqCor\tests\test_plot_integration.py`
- Modify: `D:\FreqCor\src\FREQCOR_Read_EP.py`

- [ ] **Step 1: Write the failing resolver tests**

```python
# D:\FreqCor\tests\test_plot_resolver.py
import unittest

from FREQCOR_plot_resolver import resolve_plot_requests


class PlotResolverTests(unittest.TestCase):
    def test_missing_variables_are_reported_without_aborting(self):
        plot_bundle = {"spectral": {"u": object()}, "cospectral": {"w_ts": object()}, "meta": {}}
        request = {"PLOT_HH": {"enabled": True, "spectral_vars": ["u", "co2"], "cospectral_vars": ["w_ts"]}}
        resolved, warnings = resolve_plot_requests(request, plot_bundle)
        self.assertEqual(resolved["PLOT_HH"]["spectral_vars"], ["u"])
        self.assertIn("co2", warnings["missing_variables"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the resolver tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_plot_resolver -v
```

Expected: FAIL with `ModuleNotFoundError` for `FREQCOR_plot_resolver`.

- [ ] **Step 3: Implement the resolver skeleton**

```python
# D:\FreqCor\src\FREQCOR_plot_resolver.py
def resolve_plot_requests(request, plot_bundle):
    return request, {"missing_variables": []}
```

- [ ] **Step 4: Extend `FREQCOR_Read_EP.py` to build a plot bundle**

Add a helper that scans the first EddyPro binned file columns and fills:

- `plot_bundle["spectral"]`
- `plot_bundle["cospectral"]`
- `plot_bundle["meta"]`

for every supported variable that is actually present in the current EddyPro export.

- [ ] **Step 5: Replace the resolver stub with full availability logic**

Implement:

- mode-aware resolution
- missing variable collection
- unsupported family collection
- stable output format for dispatcher consumption

- [ ] **Step 6: Add an integration test for the EddyPro reader plot bundle**

Use `D:\FreqCor\examples\data` as the source fixture and assert that the example reader produces a plot bundle containing at least `ts`, `co2`, and `w_ts`.

- [ ] **Step 7: Run resolver and integration tests**

Run:

```powershell
python -m unittest tests.test_plot_resolver tests.test_plot_integration -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```powershell
git add src/FREQCOR_plot_resolver.py src/FREQCOR_Read_EP.py tests/test_plot_resolver.py tests/test_plot_integration.py
git commit -m "feat: resolve plotting requests against EddyPro inputs"
```

## Task 4: Add Plot Dispatcher And Update Plot Functions For Per-Variable Output

**Files:**
- Create: `D:\FreqCor\src\FREQCOR_plot_dispatch.py`
- Create: `D:\FreqCor\tests\test_plot_dispatch.py`
- Modify: `D:\FreqCor\src\FREQCOR_plot.py`
- Modify: `D:\FreqCor\src\FREQCOR_LUT_cof.py`
- Modify: `D:\FreqCor\src\FREQCOR_LUT_CF.py`

- [ ] **Step 1: Write the failing dispatcher tests**

```python
# D:\FreqCor\tests\test_plot_dispatch.py
import tempfile
import unittest

from FREQCOR_plot_dispatch import build_plot_filename


class PlotDispatchTests(unittest.TestCase):
    def test_filename_contains_family_variable_and_run_tag(self):
        name = build_plot_filename("PLOT_HH", "u", "demo_run", mode="spectral")
        self.assertIn("u", name)
        self.assertIn("demo_run", name)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the dispatcher tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_plot_dispatch -v
```

Expected: FAIL with `ModuleNotFoundError` for `FREQCOR_plot_dispatch`.

- [ ] **Step 3: Implement the dispatcher skeleton**

```python
# D:\FreqCor\src\FREQCOR_plot_dispatch.py
def build_plot_filename(family, variable, run_tag, mode):
    return f"{family.lower()}__{mode}__{variable}__{run_tag}.png"
```

- [ ] **Step 4: Update `FREQCOR_plot.py` so one function call renders one variable**

Refactor the relevant plotters to accept:

- semantic variable metadata
- display label
- pre-resolved data series
- output filename tag from the dispatcher

Keep backward-compatible wrappers where practical so legacy call sites continue to work during the transition.

- [ ] **Step 5: Update class-averaged and CF-related plotting call sites**

Modify `D:\FreqCor\src\FREQCOR_LUT_cof.py` and `D:\FreqCor\src\FREQCOR_LUT_CF.py` so the dispatcher can:

- issue one figure per requested variable
- skip unsupported variable/family pairs with warnings
- preserve existing single-target behavior when no new plot sections are configured

- [ ] **Step 6: Replace the dispatcher stub with full dispatch logic**

Implement:

- per-family iteration
- per-variable file naming
- one-file-per-variable rendering
- warning summary generation

- [ ] **Step 7: Run dispatcher tests**

Run:

```powershell
python -m unittest tests.test_plot_dispatch -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```powershell
git add src/FREQCOR_plot_dispatch.py src/FREQCOR_plot.py src/FREQCOR_LUT_cof.py src/FREQCOR_LUT_CF.py tests/test_plot_dispatch.py
git commit -m "feat: dispatch generalized plotting per variable"
```

## Task 5: Wire The New Plotting Layer Into The Main Workflow

**Files:**
- Modify: `D:\FreqCor\src\FREQCOR_Main.py`
- Modify: `D:\FreqCor\src\FREQCOR_write_outputs.py`
- Modify: `D:\FreqCor\tests\test_plot_integration.py`

- [ ] **Step 1: Write the failing main-workflow integration test**

```python
def test_main_uses_new_plot_sections_without_changing_gss_target():
    # Build a config with PLOT_HH enabled and gss still set to 1.
    # Assert that the plotting path resolves multiple variables but the
    # correction target metadata remains co2.
    ...
```

- [ ] **Step 2: Run the integration test to verify it fails**

Run:

```powershell
python -m unittest tests.test_plot_integration -v
```

Expected: FAIL because `FREQCOR_Main` does not yet parse or dispatch the new plotting plan.

- [ ] **Step 3: Parse new plotting configuration inside `FREQCOR_Main.py`**

Add wiring to:

- call `parse_plot_config`
- call `resolve_plot_requests`
- dispatch plots with the returned request
- preserve existing `gss`-based correction behavior

- [ ] **Step 4: Add end-of-run warning summary output**

Write or print a grouped summary such as:

```text
Missing plotting variables:
- PLOT_HH spectral: co2
- PLOT_CF cospectral: w_ch4 (unsupported in current phase)
```

If the summary is also written to disk, store it next to the existing run outputs.

- [ ] **Step 5: Run the full integration test suite**

Run:

```powershell
python -m unittest tests.test_plot_registry tests.test_plot_config tests.test_plot_resolver tests.test_plot_dispatch tests.test_plot_integration -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add src/FREQCOR_Main.py src/FREQCOR_write_outputs.py tests/test_plot_integration.py
git commit -m "feat: wire generalized plotting into main workflow"
```

## Task 6: Update Documentation And Verify Backward Compatibility

**Files:**
- Modify: `D:\FreqCor\docs\source\user_guide\configuration.md`
- Modify: `D:\FreqCor\docs\source\user_guide\outputs.md`
- Modify: `D:\FreqCor\README.md`
- Modify: `D:\FreqCor\examples\metadata\FREQCOR_config_example.ini`

- [ ] **Step 1: Add documentation for the new plot sections**

Document:

- one section per plot family
- semantic variable names
- multiple variables per run
- warning-and-skip behavior
- legacy compatibility rules

- [ ] **Step 2: Update the outputs documentation**

Document the one-file-per-variable naming scheme and the missing-variable summary.

- [ ] **Step 3: Add a backward-compatibility smoke check**

Run:

```powershell
conda run -n FreqCor python -c "import sys, configparser; sys.path.insert(0, r'D:\FreqCor\src'); from FREQCOR_Main import FREQCOR_Main; cfg=configparser.ConfigParser(); cfg.read(r'D:\FreqCor\examples\metadata\FREQCOR_config_example.ini', encoding='utf-8'); FREQCOR_Main(cfg)"
```

Expected: the example configuration still runs without requiring any new `[PLOT_*]` section.

- [ ] **Step 4: Run the documentation and test verification commands**

Run:

```powershell
python -m unittest tests.test_plot_registry tests.test_plot_config tests.test_plot_resolver tests.test_plot_dispatch tests.test_plot_integration -v
```

Run:

```powershell
conda run -n FreqCor python -c "import sys, configparser; sys.path.insert(0, r'D:\FreqCor\src'); from FREQCOR_Main import FREQCOR_Main; cfg=configparser.ConfigParser(); cfg.read(r'D:\FreqCor\examples\metadata\FREQCOR_config_example.ini', encoding='utf-8'); FREQCOR_Main(cfg)"
```

Expected: tests pass and the legacy example path still works.

- [ ] **Step 5: Commit**

```powershell
git add docs/source/user_guide/configuration.md docs/source/user_guide/outputs.md README.md examples/metadata/FREQCOR_config_example.ini
git commit -m "docs: document generalized plotting configuration"
```

## Final Verification

- [ ] **Step 1: Run the full test suite**

```powershell
python -m unittest discover -s tests -v
```

Expected: PASS.

- [ ] **Step 2: Run the legacy example workflow**

```powershell
conda run -n FreqCor python -c "import sys, configparser; sys.path.insert(0, r'D:\FreqCor\src'); from FREQCOR_Main import FREQCOR_Main; cfg=configparser.ConfigParser(); cfg.read(r'D:\FreqCor\examples\metadata\FREQCOR_config_example.ini', encoding='utf-8'); FREQCOR_Main(cfg)"
```

Expected: PASS with legacy plotting compatibility preserved.

- [ ] **Step 3: Run one generalized plotting smoke case**

Add a temporary local `.ini` that enables at least one `[PLOT_HH]` request with multiple variables, then run:

```powershell
conda run -n FreqCor python -c "import sys, configparser; sys.path.insert(0, r'D:\FreqCor\src'); from FREQCOR_Main import FREQCOR_Main; cfg=configparser.ConfigParser(); cfg.read(r'D:\FreqCor\local_runs\smoke_plot_generalization.ini', encoding='utf-8'); FREQCOR_Main(cfg)"
```

Expected: multiple per-variable plot files are emitted and unsupported or missing variables are summarized without aborting the run.

- [ ] **Step 4: Final commit**

```powershell
git status --short
git add -A
git commit -m "feat: generalize plotting configuration and dispatch"
```
