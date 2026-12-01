set shell := ["bash", "-euo", "pipefail", "-c"]

# Generate the AsyncAPI specs of all services into ./specs, continuing past a failing service
generate_specs:
    #!/usr/bin/env bash
    set -uo pipefail
    specs="{{ justfile_directory() }}/specs"
    failed=()
    just zero-termodinamica/generate-asyncapi "$specs/termodinamica.json" || failed+=(termodinamica)
    just zero-power-tags/generate-asyncapi "$specs/power-tags.json" || failed+=(power-tags)
    just zero-hull-temperature/generate-asyncapi "$specs/hull-temperature.json" || failed+=(hull-temperature)
    just zero-atpx-nmea/generate-asyncapi "$specs/atpx-nmea.json" || failed+=(atpx-nmea)
    just zero-data/generate-asyncapi "$specs/marpower.json" || failed+=(data)
    just zero-thrs-control/generate-asyncapi "$specs/thrs-control.json" || failed+=(thrs-control)
    just zero-alert-forwarder/generate-asyncapi "$specs/alert-forwarder.json" || failed+=(alert-forwarder)
    if [ ${#failed[@]} -gt 0 ]; then echo "WARNING: no spec generated for: ${failed[*]}" >&2; fi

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
