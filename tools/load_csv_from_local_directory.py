import pandas as pd
import json

from pathlib import Path
from langchain_core.tools import Tool
from tools.tool_wrapper import standardize_tool_response, with_retry


@standardize_tool_response
@with_retry(max_attempts=3, delay=0.5)
def load_csv_file_from_local_directory(file_path_or_url: str):
    if file_path_or_url.startswith(('http://', 'https://')):
        dataframe = pd.read_csv(file_path_or_url)
    else:
        data_directory = Path("data")
        data_directory.mkdir(exist_ok=True)
        
        if not Path(file_path_or_url).is_absolute():
            resolved_path = data_directory / file_path_or_url
        else:
            resolved_path = Path(file_path_or_url)
        
        if not resolved_path.exists():
            matching_files = list(data_directory.rglob(Path(file_path_or_url).name))
            
            if matching_files:
                resolved_path = matching_files[0]
            else:
                available_files = [
                    str(f.relative_to(data_directory))
                    for f in data_directory.rglob("*.csv")
                    if f.name != "README.md"
                ]
                raise FileNotFoundError(
                    f"CSV file not found: {file_path_or_url}. "
                    f"Available files: {available_files[:15]}. "
                    f"Hint: Use full relative path like 'renewable_energy/global_capacity.csv'"
                )
        
        dataframe = pd.read_csv(resolved_path)
    
    dataset_info = {
        "shape": {
            "rows": int(dataframe.shape[0]),
            "columns": int(dataframe.shape[1])
        },
        "column_names": dataframe.columns.tolist(),
        "column_types": dataframe.dtypes.astype(str).to_dict(),
        "preview_first_10_rows": dataframe.head(10).to_dict(orient='records'),
        "summary_statistics": dataframe.describe().to_dict() if not dataframe.empty else {},
        "null_counts": dataframe.isnull().sum().to_dict()
    }
    
    return dataset_info


load_csv_from_local_directory = Tool(
    name="load_csv_from_local_directory",
    description="Load CSV data file from local data/ directory (or remote URL) and return its structure, column info, data types, and preview of first 10 rows. Use relative path from data/ directory like 'category/filename.csv'.",
    func=load_csv_file_from_local_directory
)
