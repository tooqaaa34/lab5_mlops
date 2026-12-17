# Cost Comparison: Azure Kubernetes Service vs Azure Container Apps

## 1. Overview

This document compares two Azure hosting options for the Churn Prediction API:
- Azure Kubernetes Service (AKS)
- Azure Container Apps (ACA)

The comparison focuses on infrastructure cost, operational effort, scalability, and suitability for this MLOps project.

## 2. Cost Components

### Azure Kubernetes Service (AKS)

Potential cost components include:
- Kubernetes control plane pricing, depending on the selected tier and region.
- Virtual machine nodes used by the cluster.
- Managed disks and persistent storage.
- Load balancer and networking resources.
- Container registry storage and image transfer.
- Monitoring, logging, and data ingestion.

The main cost driver is usually the worker-node compute capacity. Running a cluster continuously can create costs even when application traffic is low.

### Azure Container Apps (ACA)

Potential cost components include:
- vCPU and memory consumption while replicas are active.
- Request-based charges, depending on the selected workload profile and consumption configuration.
- Minimum replica settings and always-on workloads.
- Container registry storage.
- Log ingestion and monitoring.
- Networking and related Azure services.

Container Apps can reduce operational overhead and may reduce compute costs for applications with intermittent traffic, especially when scale-to-zero is suitable.

## 3. Comparison

| Category | AKS | Azure Container Apps |
|---|---|---|
| Kubernetes control | Full Kubernetes control | Managed application platform |
| Operational effort | Higher | Lower |
| Compute billing | Primarily node infrastructure | Based on selected consumption or workload profile |
| Scaling | Kubernetes HPA and cluster autoscaling | Built-in application scaling |
| Scale to zero | Requires additional configuration | Supported for suitable workloads |
| Networking | Flexible Kubernetes networking | Simplified managed ingress |
| GitOps | Supports Argo CD and Kubernetes tooling | Supports deployment integrations; less cluster control |
| Best suited for | Complex microservices and Kubernetes workloads | APIs and containerized applications with simpler operations |

## 4. Cost Optimization Recommendations

For AKS:
- Use appropriate CPU and memory requests and limits.
- Configure HPA with sensible minimum and maximum replicas.
- Use cluster autoscaling where appropriate.
- Avoid oversized virtual machine nodes.
- Monitor persistent storage, load balancers, and log ingestion.
- Stop or delete non-production environments when they are not needed.

For Azure Container Apps:
- Use scale-to-zero when application requirements allow it.
- Set suitable minimum and maximum replica counts.
- Select appropriate CPU and memory allocations.
- Monitor request volume, active replicas, and log ingestion.

## 5. Recommendation for This Project

AKS is the better fit for demonstrating this project's Kubernetes-focused MLOps requirements. The project uses Kubernetes Deployments, Services, HPA, Gateway API, ServiceMonitor, Prometheus, Grafana, and Argo CD GitOps.

Azure Container Apps would be a reasonable alternative for a simpler production API where reducing Kubernetes administration is more important than having direct control over Kubernetes resources.

## 6. Pricing Notes

Exact costs depend on Azure region, selected service tier, VM size, workload profile, uptime, traffic, storage, and monitoring usage.

No fixed price is assumed in this comparison. Before deployment, estimate costs using the official Azure Pricing Calculator:

https://azure.microsoft.com/pricing/calculator/

This comparison is architectural and qualitative; it is not a live Azure price quote.
