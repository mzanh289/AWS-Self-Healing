---
title: "Blog 1"
date: 2026-12-12
weight: 1
chapter: false
pre: " <b> 3.1. </b> "
---

# Secretless CI/CD Pipeline on Amazon ECS Fargate — Blue-Green Deployment and Auto-Rollback

- **Community:** [AWS Study Group](https://www.facebook.com/groups/awsstudygroupfcj)
- **Author (Facebook Account):** Chau Vo Minh Danh (`Chau Võ Minh Danh`)
- **Facebook Post Link:** [View original post on AWS Study Group](https://www.facebook.com/share/p/1FQQ8hr95P/)

---

### Overview
Deploying containerized workloads to AWS requires far more than building a Docker image and pushing it to Amazon ECR. A production-ready pipeline must address secure authentication between GitHub and AWS, centralized secret protection, pre-traffic validation of new releases, and automated rollback when a deployment degrades. Combining **GitHub Actions**, **OpenID Connect (OIDC)**, **Amazon ECR**, **Amazon ECS Fargate**, **AWS CodeDeploy**, **AWS Secrets Manager**, and **Amazon CloudWatch** eliminates long-lived AWS Access Keys while minimizing release risk.

![CI/CD Blue-Green Deployment on Amazon ECS Fargate with Auto-Rollback](/images/3-blogs/blog1-cicd-ecs-bluegreen.jpg)

---

### Key Technical Highlights

1. **Passwordless AWS Authentication via GitHub OIDC**
   - Replaces long-lived AWS Access Keys stored in GitHub Secrets with short-lived STS credentials: `GitHub Actions → OIDC token → AWS STS → Temporary IAM Role → AWS API`.
   - Trust policies must restrict `sub` claims to specific repositories, branches, and environments alongside least-privilege permissions for ECR, ECS, and CodeDeploy.

2. **Traceable Delivery from GitHub to ECR and ECS Fargate**
   - Pipeline runs automated tests, builds the container image, tags it with the **commit SHA** (avoiding reliance on `latest`), pushes to ECR, renders a new ECS Task Definition, and triggers a CodeDeploy deployment.
   - ECS Fargate removes EC2 host management, while still requiring careful configuration of CPU/memory, health checks, logging, networking, and IAM roles.

3. **Centralized Secret Protection with AWS Secrets Manager**
   - Secrets never reside in `.env` files, source control, or Docker images; Task Definitions reference Secret ARNs only (`Secrets Manager → ECS Task Definition → Container Runtime`).
   - Clearly separates **Task Execution Role** (pulling images, shipping logs, fetching startup secrets) from **Task Role** (runtime AWS API calls made by the application).

4. **Blue-Green Deployment via AWS CodeDeploy**
   - Keeps the active **Blue** task set serving production while provisioning and health-checking the new **Green** task set behind an Application Load Balancer target group.
   - Supports immediate cutover, canary/linear percentage shifts, and bake-time observation windows before retiring Blue.

5. **CloudWatch Alarms and Automated Rollback**
   - Container health checks alone do not detect application-level 5xx errors or latency spikes.
   - Pairing CodeDeploy with CloudWatch Alarms (ALB 5xx rate, latency, failed requests, repeated task stops) enables automatic rollback back to the stable Blue task set when thresholds breach.

---

### End-to-End Pipeline Flow
1. Developer pushes code to the protected production branch.
2. GitHub Actions runs unit tests and builds the Docker image.
3. Workflow exchanges a GitHub OIDC token for temporary AWS STS credentials.
4. Tagged image (commit SHA) is pushed to Amazon ECR.
5. Pipeline registers an updated ECS Task Definition and triggers CodeDeploy.
6. CodeDeploy launches the Green task set on ECS Fargate and validates ALB health checks.
7. Traffic shifts according to the configured deployment strategy while CloudWatch monitors error and latency metrics.
8. If any configured alarm enters `ALARM`, CodeDeploy automatically rolls traffic back to Blue.

---

### Operational Notes
- Restrict OIDC trust policies strictly by repository, branch, and deployment environment.
- Use immutable commit SHA tags rather than `latest` to guarantee deterministic rollbacks.
- Configure meaningful application health-check endpoints and user-facing ALB 5xx/latency alarms.
- Account for temporary dual-capacity cost while Blue and Green task sets run concurrently during deployment.

---

### References
- [GitHub — Configuring OpenID Connect in Amazon Web Services](https://docs.github.com/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [GitHub — OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect)
- [AWS — Amazon ECS Blue/Green Deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html)
- [AWS — Deployments on an Amazon ECS Compute Platform (CodeDeploy)](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html)
- [AWS — How CloudWatch Alarms Detect Amazon ECS Deployment Failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html)
- [AWS — Specifying Sensitive Data Using Secrets Manager in Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data-tutorial.html)
- [AWS — Amazon ECS Task Execution IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
