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
When deploying containerized applications on AWS, building a Docker image and pushing it to Amazon ECR is only the first step. A production-grade pipeline must solve several critical operational requirements: how GitHub authenticates to AWS, how runtime secrets are protected, whether a new release can be verified before serving live traffic, and how the platform responds if a new release starts returning errors.

A widely adopted AWS architecture combines **GitHub Actions**, **OpenID Connect (OIDC)**, **Amazon ECR**, **Amazon ECS Fargate**, **AWS CodeDeploy**, **AWS Secrets Manager**, and **Amazon CloudWatch**. Together, they form an automated GitHub-to-ECS CI/CD pipeline with zero long-lived AWS Access Keys and automated rollback when deployment health degrades.

![CI/CD Blue-Green Deployment on Amazon ECS Fargate with Auto-Rollback](/images/3-blogs/blog1-cicd-ecs-bluegreen.jpg?width=100pc)

---

### What Makes This Architecture Stand Out?

#### 1. GitHub Actions Authenticates via OIDC — No Long-Lived Access Keys
- The traditional pattern creates static AWS Access Keys and stores them in GitHub Secrets. Long-lived keys become a security liability if leaked, over-scoped, or not rotated promptly.
- With OIDC, GitHub Actions issues a short-lived identity token per workflow run. AWS IAM validates this token against an OIDC Identity Provider and allows only declared repositories, branches, or environments to assume the target IAM Role.
- **Authentication flow:** `GitHub Actions → OIDC token → AWS STS → Temporary IAM Role → AWS API`
- Credentials expire automatically and no static Access Key ever lives in the repository.
- OIDC is not automatically safe if the trust policy is overly permissive: always scope conditions to exact repositories, branches, and environments while granting least-privilege permissions (pushing to ECR, updating ECS task definitions, and starting CodeDeploy deployments).

#### 2. Traceable Delivery from GitHub to Amazon ECR and ECS Fargate
When a developer pushes to the production branch, GitHub Actions executes:
1. Check out source code.
2. Run unit tests and code quality checks.
3. Build the Docker image.
4. Tag the image with the **commit SHA** or release version.
5. Authenticate to Amazon ECR.
6. Push the tagged image to ECR.
7. Render the updated ECS Task Definition with the new image digest/tag.
8. Create a new ECS deployment.

- Tagging with **commit SHA** instead of relying solely on `latest` gives deterministic traceability: during an incident, operators immediately know which commit is running and can roll back cleanly.
- **ECS Fargate** eliminates EC2 server management, but still requires careful configuration of CPU, memory, ports, health checks, log drivers, networking, and IAM roles.

#### 3. Keeping Secrets Out of Source Code and Docker Images
- Embedding database passwords, API keys, or tokens inside `.env` files baked into Docker images risks leaking credentials whenever images are pushed to ECR or shared across pipelines.
- **AWS Secrets Manager** centralizes secret storage and injects secrets into ECS tasks via IAM; Task Definitions reference Secret ARNs rather than plaintext values.
- **Runtime flow:** `Secrets Manager → ECS Task Definition → Container Runtime`
- Distinguish the two ECS IAM roles clearly:
  - **Task Execution Role:** allows the ECS/Fargate agent to pull images from ECR, ship logs, and fetch startup secrets.
  - **Task Role:** grants permissions to the running application container itself if it needs to invoke AWS APIs.
- Apply least privilege, enable secret rotation where appropriate, never log secrets, and plan task restarts when rotated secrets need to be reloaded.

#### 4. Blue-Green Deployment Validates Releases Before Shifting Traffic
- Replacing live tasks in place exposes 100% of users immediately if a release is faulty. Blue-Green Deployment maintains two parallel task sets:
  - **Blue:** current stable production version.
  - **Green:** newly launched candidate version under validation.
- Initially, production traffic stays on Blue while CodeDeploy creates the Green task set, registers it in a secondary target group, and validates health checks through an Application Load Balancer.
- Supported traffic-shifting strategies include:
  - Immediate cutover once Green is healthy.
  - Linear or canary percentage shifting.
  - Bake-time observation before retiring Blue.

#### 5. CloudWatch Alarms and Automated Rollback
- Container health checks only verify that a process responds—an application can appear "healthy" while returning HTTP 5xx errors due to application bugs, database connectivity issues, or bad runtime configuration.
- Pair CodeDeploy with **CloudWatch Alarms** tracking user-facing signals:
  - HTTP 5xx counts and ALB error rates.
  - Abnormal latency spikes.
  - Failed request counts.
  - Elevated CPU or memory utilization.
  - Repeated task stops.
- If any configured alarm transitions to `ALARM` during deployment, CodeDeploy marks the deployment failed and automatically rolls traffic back to the stable Blue task set. Tuning evaluation periods and thresholds carefully prevents both noisy false rollbacks and slow detection of genuine regressions.

---

### End-to-End Pipeline Flow
1. Developer pushes code to the protected repository branch.
2. GitHub Actions runs tests and builds the Docker image.
3. Workflow exchanges its OIDC token for temporary AWS STS credentials.
4. Tagged image is pushed to Amazon ECR.
5. Pipeline updates the ECS Task Definition with the new image.
6. CodeDeploy provisions the Green task set on ECS Fargate.
7. Application Load Balancer and health checks validate Green.
8. CodeDeploy shifts traffic according to the configured strategy.
9. CloudWatch monitors error and latency metrics during and after traffic shift.
10. If an alarm breaches threshold, CodeDeploy automatically rolls back to Blue.

---

### Implementation Considerations
- **Tighten OIDC trust policies:** Never allow an entire GitHub organization or arbitrary branches to assume deployment roles.
- **Avoid `latest` as the sole identifier:** Use immutable commit SHAs or version tags for deterministic rollbacks.
- **Separate secrets from configuration:** Store sensitive values in Secrets Manager and non-sensitive config in environment variables or SSM Parameter Store.
- **Design meaningful health checks:** Verify actual application readiness rather than merely checking whether the container process is alive.
- **Alarm on user impact:** ALB 5xx rates and latency reflect user experience far better than CPU/memory alone.
- **Rollback restores service, not root cause:** Teams must still investigate logs and metrics after auto-rollback completes.
- **Account for dual-capacity cost:** Running Blue and Green task sets concurrently adds temporary Fargate, ALB, and logging costs.
- **Protect the pipeline:** Require pull request reviews on production branches, restrict GitHub Actions permissions, and isolate dev/staging/prod environments.

---

### Conclusion
A production AWS CI/CD pipeline delivers its real value by combining secretless authentication, centralized secret management, low-downtime releases, and automated recovery. GitHub OIDC provides short-lived AWS credentials, ECR stores immutable images, ECS Fargate runs serverless containers, Secrets Manager guards credentials, CodeDeploy orchestrates Blue-Green shifting, and CloudWatch alarms drive automated rollback—all reinforced by least-privilege IAM and cohesive observability.

---

### References
- [GitHub — Configuring OpenID Connect in Amazon Web Services](https://docs.github.com/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [GitHub — OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect)
- [AWS — Amazon ECS Blue/Green Deployments](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html)
- [AWS — CodeDeploy Blue/Green Deployments for Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-bluegreen.html)
- [AWS — Deployments on an Amazon ECS Compute Platform](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html)
- [AWS — How CloudWatch Alarms Detect Amazon ECS Deployment Failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html)
- [AWS — Specifying Sensitive Data Using Secrets Manager Secrets in Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data-tutorial.html)
- [AWS — Amazon ECS Task Execution IAM Role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
