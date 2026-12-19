#!/usr/bin/env bash
set -eu
python V2/extension/gugfix/generate.py --published-control
python V2/nypl/generate.py --published-control
(cd V2/audit/civic && python -c 'import build; build.nypl()')
python V2/detail/studies.py
IFC_WASM_DIR="$PWD/qa/node_modules/@ifc-lite/wasm/pkg" node wasm.mjs GUGGENHEIM-Study.ifc NYPL-Study.ifc
