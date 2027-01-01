# MTG Winget agent guide

This repository publishes the private WinGet REST feed for Midtown tools. Read [README.md](README.md), [source.json](source.json), and the relevant package metadata before changing identifiers, source routing, or release automation.

## Code and generated data

`packages/` contains package metadata; `scripts/update_package.py` generates versioned YAML manifests, JSON package manifests, and the index. `api/` serves REST endpoints; `staticwebapp.config.json` owns routing and authentication. Preserve package identifiers, installer architecture, SHA256, and MSI ProductCode relationships. Never invent release metadata or change hashes to bypass validation.

## Verification

For feed/API changes, run [`python scripts/check_site.py`](README.md#local-verification) and inspect the generated diff. This runs the deployment checks (`npm --prefix api test` with `WINGET_DATA_ROOT` set to the copy's root, then `./scripts/prepare_site.ps1` in PowerShell) and the [PR workflow's](.github/workflows/validate-site.yml) staged payload tests in a temporary directory. They do not prove the Azure site was deployed or a client can install the package.

Use [.github/workflows/update-package.yml](.github/workflows/update-package.yml) for the package-update PR path and [.github/workflows/deploy-feed.yml](.github/workflows/deploy-feed.yml) for feed deployment. Releases and MSI builds belong in each toy's source repository. Confirm the installer asset, version, hash, and ProductCode before updating the feed.

## Client and release boundaries

The source is `Microsoft.Rest`; retain that distinction from `Microsoft.PreIndexed.Package` sources. The feed is anonymous on purpose: `information` must not advertise authentication, because WinGet builds a source authenticator and acquires a token before it sends discovery, so an Entra-advertising source makes every WinGet command authenticate and fail (the WinGet client also cannot obtain an Azure Resource Manager token in this tenant: `AADSTS65002`). Keep `mtg-tools` registered implicitly (no `--explicit`) so discovery selects it per package. `ProductCode` filters stay exact-match only, because prefix matching on an anonymous endpoint is a value-recovery oracle. `--source` pins a client operation; `scripts/install-package.ps1` does that pinning when determinism matters. Do not remove or re-register a user's sources as a validation shortcut.

Publishing the feed or dispatching updates affects downstream installations. Name the exact package and environment, retain Azure authentication boundaries, and verify deployed feed/client behavior independently when authorized. Keep deployment and dispatch credentials out of committed files and logs.

## Secret protection

The local ggshield secret gate (`scripts/secret_gate.py`) was retired on
2026-12-02 by owner decision (see MTG-Thomas/bifrost-infra#2567); publication
no longer runs it. Secret protection relies on GitHub secret scanning with push
protection (enabled on this repository as of 2026-12-21), branch protection and
review. Never commit credentials.
