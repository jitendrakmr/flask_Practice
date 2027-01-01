# Screenshot guide

The PNG files in `docs/demo-screenshots/` are mockups with a visible DEMO ONLY watermark. They are not valid grading evidence.

Capture genuine evidence after configuring AWS, GitHub Actions and SMTP:

1. GitHub Actions success: open `https://github.com/jitendrakmr/flask_Practice/actions` and capture the completed green run with deploy/health-check steps expanded.
2. ECR: AWS Console → ECR → `student-registration`; capture the image whose tag equals the deployed commit SHA.
3. EC2: SSH to the instance and capture `sudo docker ps` plus `curl -i http://127.0.0.1:5000/health`.
4. Live application: open `http://EC2_PUBLIC_IP:5000/` and capture the page.
5. Success email: capture the actual received `[SUCCESS]` email including SHA, branch, image, EC2 target and Actions run URL.
6. Failure run: temporarily add a failing pytest assertion, push it, and capture the run showing pytest failed and build/deploy were skipped.
7. Failure email: capture the actual received `[FAILURE]` email showing failed stage, SHA, branch and run URL.
8. Remove the temporary failing test, push the correction, and verify the final main branch is green.

Do not edit, recreate, or use the demo screenshots as proof.
