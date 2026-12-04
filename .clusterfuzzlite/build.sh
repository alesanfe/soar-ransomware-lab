#!/bin/bash -eu
# Build every fuzz target under fuzz/ into $OUT via the image helper.
cd "$SRC/soar-ransomware-lab"
pip3 install --no-cache-dir -e .
for f in fuzz/fuzz_*.py; do
    compile_python_fuzzer "$f"
done
