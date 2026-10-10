import json
import os

nb_path = 'analytics/notebooks/01_market_deals_eda.ipynb'
with open(nb_path, 'r', encoding='utf-8') as f:
    nb = json.load(f)

for i, cell in enumerate(nb.get('cells', [])):
    if cell.get('cell_type') == 'code':
        source = "".join(cell.get('source', []))
        print(f"--- Running cell {i} ---")
        try:
            exec(source, globals())
        except Exception as e:
            print(f"Error in cell {i}: {e}")
            exit(1)
print("Notebook executed successfully.")
