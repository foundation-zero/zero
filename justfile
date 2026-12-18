set shell := ["bash", "-euo", "pipefail", "-c"]

# renovate: datasource=pypi depName=actionlint-py
actionlint_version := "1.7.12.25"
# renovate: datasource=pypi depName=zizmor
zizmor_version := "1.33.1"
# renovate: datasource=pypi depName=hadolint-py
hadolint_version := "2.16.1.0"
# renovate: datasource=pypi depName=shellcheck-py
shellcheck_version := "0.11.0.1"
# renovate: datasource=github-releases depName=helm/helm
helm_version := "v4.3.3"
# The Kubernetes version kubeconform validates the charts against, bumped by hand. The
# charts render only core objects (Deployment, Service, ConfigMap, Secret,
# PersistentVolumeClaim, PriorityClass), which are stable across versions.
kubernetes_version := "1.34.12"

# Generate the AsyncAPI specs of all services into ./specs, continuing past a failing service,
# and the GraphQL schema the MQTT GraphQL API prints for them
generate_specs:
    #!/usr/bin/env bash
    set -uo pipefail
    specs="{{ justfile_directory() }}/specs"
    failed=()
    just zero-termodinamica/generate-asyncapi "$specs/termodinamica.json" || failed+=(termodinamica)
    just zero-power-tags/generate-asyncapi "$specs/power-tags.json" || failed+=(power-tags)
    just zero-hull-temperature/generate-asyncapi "$specs/hull-temperature.json" || failed+=(hull-temperature)
    just zero-fiber-optics/generate-asyncapi "$specs/fiber-optics.json" || failed+=(fiber-optics)
    # TODO: atpx-nmea's spec stays out until the API lets two specs share the `atpx` root field
    just zero-data/generate-asyncapi "$specs" || failed+=(data)
    just zero-thrs-control/generate-asyncapi "$specs/thrs-control.json" || failed+=(thrs-control)
    just zero-alert-forwarder/generate-asyncapi "$specs/alert-forwarder.json" || failed+=(alert-forwarder)
    just zero-mqtt-graphql/generate_schema || failed+=(schema.graphql)
    if [ ${#failed[@]} -gt 0 ]; then echo "WARNING: not generated: ${failed[*]}" >&2; fi

# Generate HTML docs of each committed spec into specs/docs/<spec>/ (git-ignored).
# The AsyncAPI CLI and html-template versions match zero-atpx-nmea's docs recipe and CI.
generate_spec_docs:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf specs/docs
    for spec in specs/*.json; do
        name=$(basename "$spec" .json)
        SUPPRESS_NO_CONFIG_WARNING=true npx --yes -p @asyncapi/cli@6.0.2 \
            asyncapi generate fromTemplate "$spec" @asyncapi/html-template@3.5.6 -o "specs/docs/$name" --force-write
    done

# Run a recipe across all subprojects, continuing on errors and reporting failures
run-all recipe:
    #!/usr/bin/env bash
    set -euo pipefail

    failed=()

    # Find all apps and packages containing a Justfile/justfile
    for dir in $(find . packages/py packages/rust -mindepth 2 -maxdepth 2 \( -name "Justfile" -o -name "justfile" \) | xargs -n1 dirname | sort); do
        echo "========================================"
        echo "==> Running '{{ recipe }}' in $dir"
        echo "========================================"

        # Disable 'exit on error' so execution continues if 'just' fails
        set +e
        just "$dir/{{ recipe }}"
        status=$?
        set -e

        if [ $status -ne 0 ]; then
            failed+=("$dir")
        fi
        echo ""
    done

    # Print summary of results
    if [ ${#failed[@]} -gt 0 ]; then
        echo "❌ Command '{{ recipe }}' failed in the following project(s):"
        for f in "${failed[@]}"; do
            echo "   - $f"
        done
        exit 1
    else
        echo "✅ Command '{{ recipe }}' succeeded in all projects!"
    fi

lint:
    @just run-all lint

format:
    @just run-all format

test:
    @just run-all test

check:
    @just run-all check

# Run every repository-wide lint (those outside the services)
lint_repo: lint_workflows lint_dockerfiles lint_shell lint_helm

# Lint the GitHub workflows and actions: actionlint for errors, zizmor for security findings
lint_workflows:
    uvx --from actionlint-py=={{ actionlint_version }} actionlint
    uvx zizmor@{{ zizmor_version }} --min-severity medium .github

# Lint every Dockerfile with hadolint (configured in .hadolint.yaml)
lint_dockerfiles:
    git ls-files -z '*Dockerfile' | xargs -0 -r uvx --from hadolint-py=={{ hadolint_version }} hadolint

# Lint every shell script with shellcheck
lint_shell:
    git ls-files -z '*.sh' | xargs -0 -r uvx --from shellcheck-py=={{ shellcheck_version }} shellcheck

# Lint and render every Helm chart, then validate what it renders with kubeconform when
# that is installed. CI passes `out`, a folder for the rendered charts, and runs
# kubeconform on it in a step of its own; otherwise they go to a temporary folder.
# A chart whose required values come from edge-flux renders with its ci/values.yaml.
lint_helm out="":
    #!/usr/bin/env bash
    set -euo pipefail
    scratch=$(mktemp -d)
    trap 'rm -rf "$scratch"' EXIT
    out={{ quote(out) }}
    out=${out:-$scratch/rendered}
    mkdir -p "$out"
    # A repository list of its own, so the lint leaves the user's Helm setup alone.
    export HELM_REPOSITORY_CONFIG="$scratch/repositories.yaml"
    export HELM_REPOSITORY_CACHE="$scratch/cache"
    helm repo add hasura https://hasura.github.io/helm-charts --force-update >/dev/null
    git ls-files --cached --others --exclude-standard 'Chart.yaml' '*/Chart.yaml' |
        while IFS= read -r chart_file; do
            chart=$(dirname "$chart_file")
            values=()
            if [ -f "$chart/ci/values.yaml" ]; then values=(--values "$chart/ci/values.yaml"); fi
            helm dependency build "$chart" >/dev/null
            helm lint --strict --quiet "$chart" ${values[@]+"${values[@]}"}
            helm template ci "$chart" ${values[@]+"${values[@]}"} > "$out/${chart//\//_}.yaml"
        done
    if command -v kubeconform >/dev/null; then
        kubeconform -strict -summary -kubernetes-version {{ kubernetes_version }} "$out"
    else
        echo "kubeconform is not installed, so the rendered charts were not validated" >&2
    fi
