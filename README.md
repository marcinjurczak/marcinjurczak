<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/terminal-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/terminal-light.svg" />
  <img alt="marcin@gdansk — GitHub profile terminal" src="./assets/terminal-dark.svg" width="100%" />
</picture>

<sub><b>LIVE K3S HOMELAB TELEMETRY</b> · served from <a href="https://github.com/marcinjurczak/homelab"><code>marcinjurczak/homelab</code></a> via Kromgo</sub>

[![Kubernetes](https://kromgo.jurczak.site/badges/kubernetes_version?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![Flux](https://kromgo.jurczak.site/badges/flux_version?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![Nodes](https://kromgo.jurczak.site/badges/cluster_node_count?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![Pods](https://kromgo.jurczak.site/badges/cluster_pod_count?v=1)](https://github.com/marcinjurczak/homelab)

[![Age](https://kromgo.jurczak.site/badges/cluster_birth_age?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![Uptime](https://kromgo.jurczak.site/badges/cluster_uptime_age?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![CPU](https://kromgo.jurczak.site/badges/cluster_cpu_usage?v=1)](https://github.com/marcinjurczak/homelab)&nbsp;
[![Memory](https://kromgo.jurczak.site/badges/cluster_memory_usage?v=1)](https://github.com/marcinjurczak/homelab)

</div>

---

### How Those Live Badges Work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/telemetry-flow-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/telemetry-flow-light.svg" />
  <img alt="Git Push → Cloudflare Tunnel → FluxCD → k3s · minipc + rpi → Prometheus → Kromgo → This README" src="./assets/telemetry-flow-dark.svg" width="100%" />
</picture>

---

### Interactive Cluster Explorer

<details>
<summary><code>❯ flux tree ks homelab</code> — GitOps reconciliation DAG</summary>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/flux-dag-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/flux-dag-light.svg" />
  <img alt="FluxCD parallel Kustomization reconciliation DAG" src="./assets/flux-dag-dark.svg" width="100%" />
</picture>

</details>

<details>
<summary><code>❯ ls ~/homelab/runbooks</code> — 16 incident-response runbooks</summary>

<br />

- [`alertmanager-watchdog-down.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/alertmanager-watchdog-down.md) — Alertmanager, Prometheus Watchdog & Gatus deadman switch
- [`authentik-sso-outage.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/authentik-sso-outage.md) — Authentik SSO, Traefik ForwardAuth & Jellyfin LDAP outpost
- [`cert-manager-expiry.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/cert-manager-expiry.md) — wildcard TLS issuance & Reflector sync
- [`cnpg-database-unhealthy.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/cnpg-database-unhealthy.md) — CloudNativePG availability, connections & deadlocks
- [`cnpg-major-upgrade-failed.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/cnpg-major-upgrade-failed.md) — in-place PostgreSQL major upgrade recovery
- [`dns-degraded.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/dns-degraded.md) — CoreDNS & Blocky HA VIP troubleshooting
- [`etcd-quorum-degraded.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/etcd-quorum-degraded.md) — 3-member k3s embedded `etcd` quorum, fsync latency & quota
- [`flux-reconciliation-failure.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/flux-reconciliation-failure.md) — `flux-system` controllers & Kustomization recovery
- [`logging-pipeline-degraded.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/logging-pipeline-degraded.md) — Loki, RustFS S3 & Grafana Alloy log pipeline
- [`longhorn-degraded-volume.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/longhorn-degraded-volume.md) — replicated block storage & node degradation
- [`metallb-kube-vip-outage.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/metallb-kube-vip-outage.md) — MetalLB L2 VIPs & `kube-vip-ds` control-plane API VIP
- [`node-temperature-high.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/node-temperature-high.md) — bare-metal thermal alerts on `minipc` & `rpi`
- [`observability-self-monitoring-degraded.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/observability-self-monitoring-degraded.md) — Alertmanager delivery, Prometheus scrape pools & Gatus
- [`remote-ingress-tailscale-cloudflare-down.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/remote-ingress-tailscale-cloudflare-down.md) — Tailscale connectors/API proxy & Cloudflare Tunnel
- [`traefik-5xx.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/traefik-5xx.md) — Traefik ingress, Authentik ForwardAuth & backend latency
- [`zot-registry-degraded.md`](https://github.com/marcinjurczak/homelab/blob/main/runbooks/zot-registry-degraded.md) — Zot OCI container registry & pull-through cache

</details>

<details>
<summary><code>❯ ls ~/homelab/apps</code> — 11 self-hosted workloads</summary>

<br />

[`gatus`](https://github.com/marcinjurczak/homelab/tree/main/apps/gatus) ·
[`gotify`](https://github.com/marcinjurczak/homelab/tree/main/apps/gotify) ·
[`home-assistant`](https://github.com/marcinjurczak/homelab/tree/main/apps/home-assistant) ·
[`immich`](https://github.com/marcinjurczak/homelab/tree/main/apps/immich) ·
[`mealie`](https://github.com/marcinjurczak/homelab/tree/main/apps/mealie) ·
[`media`](https://github.com/marcinjurczak/homelab/tree/main/apps/media) ·
[`minecraft`](https://github.com/marcinjurczak/homelab/tree/main/apps/minecraft) ·
[`n8n`](https://github.com/marcinjurczak/homelab/tree/main/apps/n8n) ·
[`nextcloud`](https://github.com/marcinjurczak/homelab/tree/main/apps/nextcloud) ·
[`stirling-pdf`](https://github.com/marcinjurczak/homelab/tree/main/apps/stirling-pdf) ·
[`vaultwarden`](https://github.com/marcinjurczak/homelab/tree/main/apps/vaultwarden)

</details>
