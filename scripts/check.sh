#!/usr/bin/env bash
# Run the local regression suite. CI starts with a clean checkout.
set -euo pipefail
cd "$(dirname "$0")/.."

bash -n tools/board
bash -n scripts/dev.sh

python=${PYTHON:-python}
if [[ ${GITHUB_ACTIONS:-} == true ]]; then
  "$python" -m pip install -r server/requirements.txt
  npm install --no-save --no-package-lock playwright
  if ! command -v google-chrome >/dev/null; then
    npx --no-install playwright install --with-deps chrome
  fi
fi

"$python" -m pytest -q server/tests tests/integration
node --test web/app.test.cjs testform/form.test.cjs
"$python" - <<'PY'
import json
from pathlib import Path

from jsonschema import Draft202012Validator

contracts = Path("contracts")

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

schemas = {path.stem: read(path) for path in (contracts / "schemas").glob("*.schema.json")}
for schema in schemas.values():
    Draft202012Validator.check_schema(schema)

facts = read(contracts / "facts.json")
Draft202012Validator(schemas["facts.schema"]).validate(facts)
form_fields = read(contracts / "form-fields.json")["fields"]
assert {fact["field"] for fact in facts["facts"]} == {
    field["name"] for field in form_fields if field["expect"] == "cv"
}
for tool in read(contracts / "tools.json")["tools"]:
    Draft202012Validator.check_schema(tool["input_schema"])
print("Contract schemas and CV fixture passed")
PY
