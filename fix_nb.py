import json
import os

nb_path = 'analytics/notebooks/01_market_deals_eda.ipynb'
with open(nb_path, 'r', encoding='utf-8') as f:
    nb = json.load(f)

nb['cells'][1]['source'] = [
    'import os\n',
    'import sys\n',
    'from pathlib import Path\n',
    'import pandas as pd\n',
    'import numpy as np\n',
    '\n',
    '# Locate project root and add to path\n',
    'PROJECT_ROOT = Path.cwd().parents[0] if Path.cwd().name == \'notebooks\' else Path.cwd()\n',
    'if str(PROJECT_ROOT) not in sys.path:\n',
    '    sys.path.insert(0, str(PROJECT_ROOT))\n',
    '\n',
    'from analytics.pipeline.ingest import ingest_from_sample\n',
    '\n',
    'print(f\"Loading sample dataset...\")\n',
    'df, stats = ingest_from_sample()\n',
    'print(f\"Dataset Shape: {df.shape[0]} rows, {df.shape[1]} columns\")\n',
    'df.head()'
]

with open(nb_path, 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1)
