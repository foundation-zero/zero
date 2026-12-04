set shell := ["bash", "-euo", "pipefail", "-c"]

# renovate: datasource=pypi depName=actionlint-py
actionlint_version := "1.7.12.25"
# renovate: datasource=pypi depName=zizmor
zizmor_version := "1.33.1"
# renovate: datasource=pypi depName=hadolint-py
hadolint_version := "2.15.1.3"
# renovate: datasource=pypi depName=shellcheck-py
shellcheck_version := "0.11.0.1"

# Generate the AsyncAPI specs of all services into ./specs, continuing past a failing service
generate_specs:
    #!/usr/bin/env bash
    set -uo pipefail
    specs="{{ justfile_directory() }}/specs"
    failed=()
    just zero-termodinamica/generate-asyncapi "$specs/termodinamica.json" || failed+=(termodinamica)
    just zero-power-tags/generate-asyncapi "$specs/power-tags.json" || failed+=(power-tags)
    just zero-hull-temperature/generate-asyncapi "$specs/hull-temperature.json" || failed+=(hull-temperature)
    # TODO: atpx-nmea's spec stays out until the API lets two specs share the `atpx` root field
    just zero-data/generate-asyncapi "$specs" || failed+=(data)
    just zero-thrs-control/generate-asyncapi "$specs/thrs-control.json" || failed+=(thrs-control)
    just zero-alert-forwarder/generate-asyncapi "$specs/alert-forwarder.json" || failed+=(alert-forwarder)
    if [ ${#failed[@]} -gt 0 ]; then echo "WARNING: no spec generated for: ${failed[*]}" >&2; fi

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
lint_repo: lint_workflows lint_dockerfiles lint_shell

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
