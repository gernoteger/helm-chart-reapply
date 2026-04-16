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
| `-e`, `--exclude` | Regex pattern for namespaces to exclude (repeatable) |
| `-i`, `--include` | Regex pattern for namespaces to include (repeatable); if specified, only matching namespaces are processed |
| `-h`, `--help` | Show help message |

> **Note:** `--exclude` takes precedence over `--include`. If a namespace matches both an include and an exclude pattern, it will be excluded.

> **Note:** `--exclude` takes precedence over `--include`. If a namespace matches both an include and an exclude pattern, it will be excluded.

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

Exclude specific namespaces:
```bash
python3 reapply.py --exclude '^kube-system$'
```

Exclude multiple namespaces using regex patterns:
```bash
python3 reapply.py --exclude '^kube-system$' --exclude '^cert-manager$'
```

Use a regex alternation to exclude multiple patterns in one flag:
```bash
python3 reapply.py --exclude '^(kube-system|cert-manager|monitoring)$'
```

Combine dry run with exclusions:
```bash
python3 reapply.py --context staging --try --exclude '^kube-system$'
```

Include only specific namespaces:
```bash
python3 reapply.py --include '^app-' --include '^service-'
```

Combine include and exclude (exclude takes precedence):
```bash
python3 reapply.py --include '^kube-' --exclude '^kube-system$'
```

Include only specific namespaces:
```bash
python3 reapply.py --include '^app-' --include '^service-'
```

Combine include and exclude (exclude takes precedence):
```bash
python3 reapply.py --include '^kube-' --exclude '^kube-system$'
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
