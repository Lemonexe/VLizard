# Flask HTTP examples

Start a disposable backend from `appPy`. Give it a new directory so startup seeds the water vapor-pressure correlation.

On Linux or macOS

```sh
VLIZARD_APP_DIR="$(mktemp -d)/VLizard" uv run task dev
```

On Windows PowerShell

```powershell
$env:VLIZARD_APP_DIR = Join-Path ([System.IO.Path]::GetTempPath()) "VLizard-$([guid]::NewGuid())"
uv run task dev
```

1. Run **Setup 1** and **Setup 2** in [_index.http](_index.http). They load the tracked methanol [vapor-pressure coefficients](../appPy/data/ps/AntoineExt.tsv) and [Kurihara dataset](../appPy/data/VLE/MeOH-H2O/Kurihara1993.tsv).
2. Run **Fit NRTL to Kurihara and save the fit** in [fit.http](fit.http) before either tabulation or the van Ness request in [td.http](td.http).
3. Use the cleanup requests after the corresponding examples. In particular, keep the NRTL fit until the tabulation and van Ness requests have run.

**Open the backend data directory** is a manual request. It opens the backend storage folder in the desktop file manager.
