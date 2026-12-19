# IFC-Lite public QA corpus

[Run the workflow](https://github.com/louistrue/manhattan-ifc/actions/workflows/ifc-qa.yml) · [Fixture manifest](fixtures.json) · [Manhattan release](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0) · [Eiffel release](https://github.com/louistrue/eiffel-tower-ifc/releases/tag/v1.0.0)

| Project | Master | Disjoint parts | Overlapping selections | Total |
| --- | ---: | ---: | ---: | ---: |
| Manhattan v2.0.0 | 1 | 74 | 7 | 82 |
| Eiffel v1.0.0 | 1 | 11 | 5 | 17 |

The manifest pins 99 distinct file hashes, totaling 3,524,227,542 bytes. The same products can occur in a master, its parts and a study. Never add these inventories together as a city total.

## Run on Linux or macOS

From the repository root with Python 3.11+, curl and Node 22 or later, allow about 5 GB free for the full set including the ZIP.

```sh
npm ci --prefix qa --ignore-scripts
export IFC_WASM_DIR="$PWD/qa/node_modules/@ifc-lite/wasm/pkg"
python3 qa/corpus.py --suite smoke
python3 qa/corpus.py --suite all
```

Use `--suite eiffel` or `--suite manhattan` to isolate a project. For a candidate IFC-Lite build, point IFC_WASM_DIR at that build's pkg directory. The reference release is @ifc-lite/wasm 1.16.4. The five-file smoke suite uses anchor nuts, the full Eiffel Tower, the Guggenheim, the Empire State Building and West 42nd Street utilities.

**What fails the run** · A changed byte count or SHA-256, duplicate product ID, different product or mesh count, missing or overlapping partition, or study outside its master. The geometry readback also checks triangle and color totals. Only the Manhattan master exceeds this runner's JavaScript string limit. It receives a streaming STEP inventory check and all its parts receive WASM checks. The line reader is specific to the published writers' single-line products and face sets.

Changes to QA, the readback script or bundled city writer run smoke coverage on pull requests and full coverage on main. Manual runs can select any suite. This checks the published files against a chosen decoder. It does not rebuild the two cities, launch a viewer or establish frame-rate performance.

## Input for performance owners

```sh
python3 qa/corpus.py --suite all --fetch-only --cache "$HOME/ifc-public"
```

The resulting `all.txt` contains one absolute path per verified file. Pass this list to a separate harness. Use it as additional coverage alongside the existing authoring-tool corpus. Both releases are dominated by tessellated geometry and say little about Boolean-heavy or parametric authoring models.

| Question | Suggested input |
| --- | --- |
| Does navigation hitch at full extent? | Manhattan master, fit-all orbit and pan after loading settles |
| Does product count matter? | Manhattan blocks, 45,130 products |
| Do dense meshes behave differently? | Manhattan people, 2,052,539 triangles in 3,680 products |
| Does federation change selection or appearance? | Compare each master against its parts loaded together |
| Can a tiny detail reproduce the problem? | Eiffel anchor nuts, 16 products and 640 triangles |

Keep load time separate from steady-state interaction. Record the fixture hash, IFC-Lite commit, loader route, browser, GPU, viewport, cache state, camera path and geometry parity with any result. Follow the performance team's admission and comparison rules.

[Manhattan rights and attribution](../NOTICE.md) · [Eiffel rights and attribution](https://github.com/louistrue/eiffel-tower-ifc/blob/main/NOTICE.md)

## Skyline edition

[Run the independent release check](https://github.com/louistrue/manhattan-ifc/actions/workflows/skyline-qa.yml) or use `python3 qa/skyline.py` with the same IFC_WASM_DIR as above. Allow 3 GB of temporary space. This suite downloads a new full city, 21 overlapping selections of that city and a separate copy of the museum. It verifies the release hashes, checks product IDs against the master, rejects overlap between the 21 selections, reopens them with IFC-Lite and compares the two museum files byte for byte. It leaves the original 99 benchmark inputs untouched.

The same check also downloads the 42nd Street ZIP and standalone Grand Central IFC. It decodes the terminal with IFC-Lite and checks that replacing the Skyline terminal IDs with the new set gives exactly the 42nd Street inventory. Stable IDs alone cannot detect a shape change. The city files are streamed for IDs, while the terminal and the other individual landmarks get geometry checks.
