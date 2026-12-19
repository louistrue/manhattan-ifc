set -eu
mkdir -p views
export SKY_INPUT="$PWD/city.sqlite" SKY_OUTPUT="$PWD/study.sqlite"
export PYTHONPATH="$PWD:$PWD/V2:$PWD/V2/audit:$PWD/V2/fusion:$PWD/V2/skyline" OPENBLAS_NUM_THREADS=1
(cd V2 && python -u skyline/run.py "$@")
