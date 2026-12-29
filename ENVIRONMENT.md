# Environment & Reproducibility (`ENVIRONMENT.md`) — Order #22597 / Bid #86437

- **Runtime**: Python `3.12` (verified on Ubuntu 24.04 host Python `3.12.16` and offline `python:3.12-slim` Docker container).
- **Dependencies**: Python 3.12 standard library only (`stdlib_only = true`, `network = false`, zero third-party packages).
- **Direct Linux Host Verification (Bid #86437 Entrypoint & Harbor Alias)**:
  ```bash
  python3 check.py --all --report-out evidence/report.json
  python3 verify.py --all
  ```
- **Offline Harbor Docker Verification**:
  ```bash
  docker build -t b6-22597:latest -f environment/Dockerfile .
  # Starter control (expected FAIL, reward=0)
  docker run --rm --network=none -v "$PWD:/bench:ro" b6-22597:latest \
    bash -c "mkdir -p /logs/verifier && bash /bench/tests/test.sh /workspace"
  # Reference solution control (expected PASS, reward=1)
  docker run --rm --network=none -v "$PWD:/bench:ro" b6-22597:latest \
    bash -c "mkdir -p /logs/verifier && bash /bench/answer/solve.sh && bash /bench/tests/test.sh /workspace && cat /logs/verifier/reward.txt"
  ```
- **Artifact Integrity Check**:
  ```bash
  sha256sum -c SHA256SUMS
  ```
