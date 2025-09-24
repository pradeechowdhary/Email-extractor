import re
import pandas as pd

def normalize_company(name: str) -> str:
    if pd.isna(name):
        return ""
    name = str(name)
    name = re.sub(r"\s+", " ", name).strip()
    return name.upper()
