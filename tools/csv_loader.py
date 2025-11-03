import pandas as pd
import requests
from pathlib import Path
from langchain_core.tools import Tool
import json

def load_csv(path_or_url: str) -> str:
    try:
        if path_or_url.startswith(('http://', 'https://')):
            df = pd.read_csv(path_or_url)
        else:
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            
            file_path = data_dir / path_or_url if not Path(path_or_url).is_absolute() else Path(path_or_url)
            
            if not file_path.exists():
                return json.dumps({"error": f"File not found: {file_path}"})
            
            df = pd.read_csv(file_path)
        
        info = {
            "shape": df.shape,
            "columns": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "head": df.head(10).to_dict(orient='records'),
            "summary": df.describe().to_dict() if not df.empty else {}
        }
        
        return json.dumps(info, indent=2)
    
    except Exception as e:
        return json.dumps({"error": f"Failed to load CSV: {str(e)}"})

load_csv_tool = Tool(
    name="load_csv",
    description="Load a CSV file from local path or URL. Returns DataFrame info including shape, columns, data types, and first 10 rows.",
    func=load_csv
)
