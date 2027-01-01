# CI/CD architecture

```text
Developer push to main
        |
        v
GitHub Actions: Checkout -> Install -> pytest
                                  |
                           tests must pass
                                  v
                       Docker build (Git SHA)
                                  |
                                  v
                            Push to ECR
                                  |
                                  v
                     SSH deploy command to EC2
                                  |
                     EC2 pulls image using its
                       attached IAM instance role
                                  |
                 replace old container / run new one
                                  |
                    GET http://localhost:5000/health
                         /                \
                      healthy           unhealthy
                         |                  |
                  Success email       Fail pipeline
                                            |
                                      Failure email
```

GitHub Actions assumes an AWS IAM role through OIDC for ECR push. EC2 uses its instance profile for ECR pull. The SSH private key, MongoDB URI and SMTP values are GitHub Actions secrets. Do not store credentials in source control.
