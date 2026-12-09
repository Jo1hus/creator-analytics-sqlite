#!/bin/sh
set -eu
if [ "$#" -ne 1 ]; then
    printf 'Usage: sh quickstart.sh /path/to/new-demo.db\n' >&2
    exit 2
fi
if [ -e "$1" ]; then
    printf 'Choose a new demo database path.\n' >&2
    exit 2
fi
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python3 "$script_dir/tracker.py" --db "$1" import "$script_dir/example.csv"
python3 "$script_dir/tracker.py" --db "$1" report
