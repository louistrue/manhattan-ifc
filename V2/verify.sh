set -e
for f in "$@"; do
 node verify.mjs "$f"
 node wasm.mjs "$f"
done
