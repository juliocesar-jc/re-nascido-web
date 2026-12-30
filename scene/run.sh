#!/bin/bash
# Runs a file of the scenery with low priority:   SCRIPT=station.py scene/run.sh bake 2048 72
# PYTHON = the Python that has bpy, numpy, scipy and pillow. CORES = processor cores to use, 6 if it is not set.
cd "$(dirname "$0")" || exit 1
export CORES="${CORES:-6}"
exec nice -n 15 "${PYTHON:-python3}" "${SCRIPT:-station.py}" "$@"
