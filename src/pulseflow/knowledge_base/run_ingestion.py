"""Run the knowledge base ingestion pipeline from the command line.

    python -m pulseflow.knowledge_base.run_ingestion
"""

import json

from pulseflow.knowledge_base.ingestion import run_ingestion_pipeline


def main() -> None:
    result = run_ingestion_pipeline()
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()