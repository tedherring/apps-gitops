# apps-gitops

Application workload manifests deployed by Argo CD onto the `apps` k3d
cluster. Workloads use [kustomize](https://kustomize.io): each app has a
`base/` with shared manifests and `overlays/<cluster>/` for per-cluster
customization.

## Layout

```
applications/
  hello-world/
    base/            # namespace, deployment, service
    overlays/
      apps/          # target: apps cluster (namespace, replica count)
```

Argo CD applications in `platform-gitops/argocd/` point at the overlay path
(e.g. `applications/hello-world/overlays/apps`).
