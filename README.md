# apps-gitops

All deployable workloads and services, consumed by Argo CD ApplicationSets in
`platform-gitops`. Everything lives under `apps/`:

- `apps/applications/` — user-facing apps. Each app has `base/` (shared
  kustomize manifests) and `overlays/<cluster>/` (per-cluster
  customization). Deployed by the `workloads` ApplicationSet — one
  Application per overlay, cluster derived from the overlay directory name.
- `apps/common-services/` — shared services (Vault, etc.) deployed to the
  platform cluster. Each service has `base/values.yaml` plus
  `overlays/<cluster>/{config.json,values.yaml}`; `config.json` declares the
  helm source and `values.yaml` layers cluster-specific helm values via the
  `common-services` ApplicationSet's multi-source `$values` reference.

## Layout

```
apps/
  applications/
    hello-world/
      base/                  # namespace, deployment, service, kustomization
      overlays/
        apps/                # -> k3d-apps cluster, namespace hello-world
  common-services/
    vault/
      base/values.yaml       # shared helm values
      overlays/
        platform/
          config.json        # helm repo/chart/version, namespace, releaseName
          values.yaml        # platform-cluster overrides
```
