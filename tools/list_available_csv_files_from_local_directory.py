from pathlib import Path
from langchain_core.tools import Tool
from tools.tool_wrapper import standardize_tool_response

@standardize_tool_response
def list_csv_files_in_local_data_directory(query: str = ""):
    data_directory = Path("data")
    
    if not data_directory.exists():
        raise FileNotFoundError(
            "Data directory not found at ./data/. "
            "Create a data/ directory and add CSV files organized in subdirectories"
        )
    
    dataset_catalog = {}
    
    for category_subdir in sorted(data_directory.iterdir()):
        if category_subdir.is_dir() and not category_subdir.name.startswith('.'):
            category_name = category_subdir.name
            csv_file_list = []
            
            for csv_file in sorted(category_subdir.glob("*.csv")):
                file_metadata = {
                    "relative_path": str(csv_file.relative_to(data_directory)),
                    "filename": csv_file.stem
                }
                csv_file_list.append(file_metadata)
            
            if csv_file_list:
                dataset_catalog[category_name] = csv_file_list
    
    return {
        "available_datasets": dataset_catalog,
        "total_categories": len(dataset_catalog),
        "usage_example": "To load a dataset, use: load_csv_from_local_directory('category/filename.csv')",
        "categories": list(dataset_catalog.keys())
    }

list_available_csv_files_from_local_directory = Tool(
    name="list_available_csv_files_from_local_directory",
    description="List all CSV data files available in the local data/ directory, organized by category subdirectories.",
    func=list_csv_files_in_local_data_directory
)
