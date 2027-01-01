# Student Registration System — AWS CI/CD

A Flask + MongoDB student registration application prepared for Jitendra packaged with Docker and delivered to Amazon EC2 through **GitHub Actions**. This repository uses GitHub Actions only (no Jenkinsfile), as required by the assignment.

## Architecture

`git push to main → checkout → install → pytest → Docker build (commit SHA) → ECR push → EC2 deploy → /health verification → outcome-specific email`

The workflow is `.github/workflows/ci-cd.yml`. Tests gate the image build and deployment. The EC2 instance pulls the immutable commit-tagged image, replaces the previous container, starts it with `--restart unless-stopped`, and polls `/health`. The endpoint returns HTTP 200 only when MongoDB responds to a ping; otherwise it returns HTTP 503 and the workflow fails.

## Project structure

```text
.
├── app.py
├── requirements.txt
├── test_app.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add_student.html
│   └── update_student.html
├── Dockerfile
├── .dockerignore
├── .env.example
├── .gitignore
├── .github/workflows/ci-cd.yml
└── README.md
```

## 1. Local setup

Requirements: Python 3.12+, pip, Docker (optional for container run), and a reachable MongoDB instance.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env       # Windows: copy .env.example .env
# Edit .env with your MongoDB URI and a strong SECRET_KEY
python app.py
```

Open `http://localhost:5000`. Check `http://localhost:5000/health`. Run tests with `pytest -v`.

The tests mock MongoDB calls, so a live database is not needed to run the unit test suite.

## 2. AWS resources to create manually

1. Create an ECR repository, for example `student-registration`.
2. Launch an Amazon Linux 2023 or Ubuntu EC2 instance.
3. Install and start Docker and install AWS CLI v2 on EC2. Ensure the SSH login user can run Docker (for example, add `ec2-user`/`ubuntu` to the `docker` group, then reconnect).
4. Attach an EC2 instance profile with `AmazonEC2ContainerRegistryReadOnly` (or an equivalent least-privilege policy scoped to the ECR repository). This lets the instance pull images without storing AWS keys on EC2.
5. Configure the EC2 security group: TCP 5000 from the intended client IP/CIDR; TCP 22 only from the GitHub-hosted runner's reachable IP range or, preferably, use a controlled self-hosted runner/VPN/bastion. Do not leave SSH open to the world. GitHub-hosted runner IP allowlisting can be operationally difficult because ranges change; for a production deployment prefer SSM or a self-hosted runner.
6. Ensure EC2 can reach ECR and MongoDB. If MongoDB Atlas is used, allow the EC2 egress IP/network in its network access list.
7. Use an EC2 IAM instance role for ECR pulls. Separately create a GitHub OIDC IAM role trusted by your GitHub repository for `sts:AssumeRoleWithWebIdentity`, with permissions to authenticate and push to the one ECR repository (ECR authorization token plus the required upload/layer/image actions).

### GitHub OIDC trust policy guidance

Restrict the role trust to your own repository and `ref:refs/heads/main`; do not use a wildcard subject for all GitHub repositories. The workflow has `id-token: write` and uses `aws-actions/configure-aws-credentials` to assume `AWS_ROLE_ARN`. No long-lived AWS access key is stored in GitHub.

## 3. Configure GitHub Actions secrets

In your repository open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret | Value |
|---|---|
| `AWS_ROLE_ARN` | GitHub OIDC role ARN permitted to push to ECR |
| `AWS_REGION` | AWS region, e.g. `ap-south-1` |
| `AWS_ACCOUNT_ID` | 12-digit AWS account ID |
| `ECR_REPOSITORY` | ECR repository name |
| `EC2_HOST` | EC2 public DNS name or reachable IP |
| `EC2_USER` | `ec2-user` for AL2023 or `ubuntu` for Ubuntu (as configured) |
| `EC2_SSH_KEY` | Private SSH key content matching EC2 authorized key |
| `MONGO_URI` | Production MongoDB connection URI, including database name |
| `SMTP_SERVER` | SMTP hostname, e.g. `smtp.gmail.com` |
| `SMTP_PORT` | SMTP port, commonly `587` with STARTTLS |
| `SMTP_USERNAME` | SMTP account username |
| `SMTP_PASSWORD` | SMTP app password or SMTP credential (not your normal mailbox password) |
| `SMTP_FROM` | Sender address accepted by SMTP provider |
| `NOTIFY_EMAIL` | Recipient address for pipeline alerts |

Never commit `.env`, SSH private keys, AWS keys, MongoDB credentials, or SMTP credentials. `.gitignore` excludes local secret files. The example file contains placeholders only.

## 4. Push and run the pipeline

Create your own fork of the assignment starter repository, then put these project changes into that fork. If you use a fresh repository, preserve the required student registration app and templates. Commit the workflow on the `main` branch:

```bash
git add .
git commit -m "Add Docker and GitHub Actions CI/CD to AWS"
git push origin main
```

Open **GitHub → Actions → Flask Student Registration CI/CD**. The workflow also supports manual execution through `workflow_dispatch`.

### Pipeline stages

1. Checkout source.
2. Install dependencies from `requirements.txt`.
3. Run `pytest -v`; a test failure prevents build/push/deploy.
4. Build Docker image tagged with `${GITHUB_SHA}`.
5. Authenticate and push the image to ECR.
6. SSH to EC2, pull the image, replace the existing container, and start the new container.
7. Poll `http://127.0.0.1:5000/health` on EC2 (up to 30 attempts, 5 seconds apart). A non-healthy deployment fails.
8. Send different success/failure emails containing commit, branch, image/target details where applicable, failed stage, and workflow URL.

## 5. Email notification behavior

The workflow sends `[SUCCESS]` only when all steps, including the EC2 health check, succeed. If a preceding step fails it sends `[FAILURE]` and includes the current stage label and direct Actions run URL. Configure SMTP secrets before relying on notifications; SMTP provider policies may require an app password or verified sender.

## 6. Prove both pipeline paths for grading

**Successful run:** push a valid change, verify all stages are green, confirm the new SHA-tagged image exists in ECR, check the EC2 container (`docker ps`), open `http://EC2_PUBLIC_DNS:5000`, and save the success email screenshot.

**Intentional failure:** temporarily add a deliberately failing assertion to a test, commit and push it to `main`, and confirm the Test stage fails and no image is built/pushed/deployed. Save the failed Actions run and failure email screenshot. Then revert the failing test and push again so the final `main` branch is green. Do not leave the intentionally broken test in your submitted final commit.

Capture screenshots yourself from your actual GitHub Actions run, AWS ECR/EC2, and received mailbox. Do not fabricate evidence.

## 7. Manual recovery deployment

If the workflow is unavailable, connect to EC2 and run the following (replace placeholders):

```bash
aws ecr get-login-password --region <AWS_REGION> | docker login --username AWS --password-stdin <AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com
docker pull <AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/<ECR_REPOSITORY>:<COMMIT_SHA>
docker rm -f student-registration || true
docker run -d --name student-registration --restart unless-stopped -p 5000:5000 \
  -e MONGO_URI='<MONGO_URI>' \
  <AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/<ECR_REPOSITORY>:<COMMIT_SHA>
curl --fail http://127.0.0.1:5000/health
```

Use a secure shell environment or secret manager for the Mongo URI; avoid placing real credentials in shell history.

## 8. Submission checklist

- [ ] Forked/owned GitHub repository contains the Flask app, templates, tests, Dockerfile, workflow, and README.
- [ ] All required GitHub secrets are configured.
- [ ] At least one complete successful deployment to EC2 is recorded.
- [ ] Success email screenshot is captured.
- [ ] An intentionally failed test run and its failure email screenshot are captured.
- [ ] The failing test is reverted and final `main` branch is green.
- [ ] Repository URL is placed in a TXT, Word, or PDF file and submitted through Vlearn.

**Assignment note:** the course slide deck names the starter `mohanDevOps-arch/flask_Practice` and requires either Jenkins or GitHub Actions, not both. This deliverable selects GitHub Actions. Confirm your own fork is based on the prescribed starter before submission. The original upstream repository could not be cloned from this execution environment, so the included Flask CRUD implementation follows the starter's published app structure and routes; compare it with your fork and retain its original app/template logic if it differs.


## Repository identity and evidence note

Suggested GitHub repository: `https://github.com/jitendrakmr/flask_Practice`

This URL is the intended repository name based on the supplied GitHub username. It is not proof that the repository has already been created or that these files have been pushed.

The folder `docs/demo-screenshots/` contains clearly labelled illustrative mockups only. They are not captured from a real AWS account, GitHub Actions run, EC2 instance, ECR repository, or email inbox. Replace them with genuine screenshots after completing deployment and both notification tests.
