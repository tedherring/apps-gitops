# apps-gitops

Application workloads for the homelab GitOps platform (learning/portfolio —
see platform-gitops/docs/roadmap.md). Deployed by Argo CD ApplicationSets;
platform services (Vault, monitoring) live under `apps/common-services/`,
demo apps under `apps/applications/`.

## Conventions

- Kustomize base/overlays per app; overlays named for the target cluster
  (`apps`, `platform`).
- Secrets never live here — Vault injects them via vault-secrets-webhook
  (`vault:` env refs + pod annotations); Grafana/registry creds are
  hand-created Secrets referenced by `existingSecret` in chart values.
- Local access: services get `*.lab` Ingresses — see
  platform-gitops/docs/local-access.md for the port map and the
  HTTPS-backend ServersTransport pattern (annotations go on the Service,
  not the Ingress; `@kubernetescrd` refs are namespace-qualified).
- Argo CD has no webhook — after pushing, sync the affected Application
  (see platform-gitops AGENTS.md for the patch command).
- User prefers branches + PRs; discuss changes before committing.
