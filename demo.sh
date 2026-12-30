#!/usr/bin/env bash
# ============================================================
#  Zabān (زبان) — run every example in one go.
#  Interactive examples receive scripted answers.
#  Usage:  bash demo.sh
# ============================================================
set -u
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"

header() {
    echo
    echo "============================================================"
    echo "▶ $1"
    echo "============================================================"
}

for f in \
    examples/01_hello.zb \
    examples/02_variables.zb \
    examples/03_control_flow.zb \
    examples/04_functions.zb \
    examples/05_lists_strings.zb \
    examples/06_fizzbuzz.zb
do
    header "$f"
    "$PY" -m zaban "$f" || echo "!! example failed: $f"
done

header "examples/07_quiz.zb  (scripted answers: 1 2 2 2 3)"
printf '1\n2\n2\n2\n3\n' | "$PY" -m zaban examples/07_quiz.zb

header "examples/08_number_game.zb  (guesses 1..100, last lines)"
seq 1 100 | "$PY" -m zaban examples/08_number_game.zb | tail -n 4

header "examples/09_roman_urdu.zb"
"$PY" -m zaban examples/09_roman_urdu.zb

for f in \
    examples/10_dictionaries.zb \
    examples/11_error_handling.zb \
    examples/12_modules.zb \
    examples/13_translation.zb
do
    header "$f"
    "$PY" -m zaban "$f" || echo "!! example failed: $f"
done

echo
echo "تمام مثالیں چل گئیں!  All examples finished."
