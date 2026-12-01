"""Print the OpenAPI document: `python -m cse_lens.api.export_openapi > openapi.json`."""

import json
import sys

from cse_lens.api.main import create_app

if __name__ == "__main__":
    json.dump(create_app().openapi(), sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
