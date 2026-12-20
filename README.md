# AKS DevOps Project

## Planned scope

- Provision Azure Kubernetes Service infrastructure.
- Build and publish container images.
- Deploy Kubernetes manifests through CI/CD.
- Validate rollouts and document rollback procedures.

## Starter workload (offline)

- [Kubernetes Deployment and ClusterIP Service](k8s/workload.json): example Nginx workload with health probes and resource bounds.
- [Contract checks](scripts/check_manifests.py): check selector, namespace, service port and health/resource declarations.

Run from the repository root with Python 3:

```sh
python scripts/check_manifests.py
```

The PR workflow runs the same offline check. This is not a complete Kubernetes schema validation or runtime test. It needs no cloud credentials, cluster or infrastructure. Azure infrastructure and deployment pipelines remain planned, not implemented.
