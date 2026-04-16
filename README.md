# helm-chart-reapply

An emergency script to reapply all installed Helm charts on a Kubernetes cluster.

This is handy if for example something deleted your CRDs from your cluster. It works by rolling back each release to its current revision, which triggers Helm to reapply all resources.

## Prerequisites

- `helm` installed and configured
- Access to a Kubernetes cluster via `kubectl`

## Usage

```bash
python3 reapply.py
```

### Options

| Flag | Description |
|------|-------------|
| `-c`, `--context` | Use a specific kubeconfig context instead of the current one |
| `-t`, `--try` | Dry run: show which releases would be rolled back without making any changes |
| `-h`, `--help` | Show help message |

### Examples

Reapply all charts on the current cluster:
```bash
python3 reapply.py
```

Dry run to see what would happen:
```bash
python3 reapply.py --try
```

Target a specific kubeconfig context:
```bash
python3 reapply.py --context my-production-cluster
```

Combine dry run with a specific context:
```bash
python3 reapply.py --context staging --try
```

## Running tests

Tests use a YAML fixture file to define mock releases. Before running tests, copy the template:

```bash
cp tests/fixtures/releases.yaml.template tests/fixtures/releases.yaml
```

Then run:

```bash
pip install pytest pyyaml
pytest tests/ -v
```

Edit `tests/fixtures/releases.yaml` to add or change the releases used in tests. This file is gitignored so you can customize it locally without affecting the repository.

## Running tests

Tests use a YAML fixture file to define mock releases. Before running tests, copy the template:

```bash
cp tests/fixtures/releases.yaml.template tests/fixtures/releases.yaml
```

Then run:

```bash
pip install pytest pyyaml
pytest tests/ -v
```

Edit `tests/fixtures/releases.yaml` to add or change the releases used in tests. This file is gitignored so you can customize it locally without affecting the repository.
