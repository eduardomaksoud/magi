"""CSV file management tool for subagents to access real data."""

import os
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional


class CSVManager:
    def __init__(self, data_directory: str = "data"):
        self.data_dir = Path(data_directory)
        self.csv_metadata = {
            "ai_adoption_by_industry.csv": {
                "description": "AI adoption rates across different industries from 2020-2023",
                "keywords": ["ai", "artificial intelligence", "adoption", "industry", "technology"]
            },
            "covid_vaccination_rates.csv": {
                "description": "COVID-19 vaccination rates by country and date",
                "keywords": ["covid", "vaccination", "pandemic", "health", "countries"]
            },
            "global_temperature_anomaly.csv": {
                "description": "Global temperature anomalies from 1880 to 2023",
                "keywords": ["climate", "temperature", "global warming", "environment"]
            },
            "renewable_energy_growth.csv": {
                "description": "Growth of renewable energy capacity worldwide from 2010-2023",
                "keywords": ["renewable", "energy", "solar", "wind", "sustainable"]
            },
            "startup_funding_stages.csv": {
                "description": "Startup funding data by stage and year",
                "keywords": ["startup", "funding", "venture capital", "investment", "business"]
            }
        }
    
    def list_available_csvs(self) -> List[Dict[str, Any]]:
        """List all available CSV files with metadata."""
        available = []
        for csv_file in self.data_dir.glob("*.csv"):
            filename = csv_file.name
            metadata = self.csv_metadata.get(filename, {})
            available.append({
                "filename": filename,
                "path": str(csv_file),
                "description": metadata.get("description", "Data file"),
                "keywords": metadata.get("keywords", [])
            })
        return available
    
    def find_relevant_csvs(self, query: str) -> List[Dict[str, Any]]:
        """Find CSV files relevant to a query based on keywords."""
        query_lower = query.lower()
        relevant = []
        
        for csv_info in self.list_available_csvs():
            relevance_score = 0
            
            # Check filename
            if any(keyword in csv_info["filename"].lower() for keyword in query_lower.split()):
                relevance_score += 2
            
            # Check description
            if any(keyword in csv_info["description"].lower() for keyword in query_lower.split()):
                relevance_score += 2
            
            # Check keywords
            for keyword in csv_info["keywords"]:
                if keyword in query_lower:
                    relevance_score += 1
            
            if relevance_score > 0:
                csv_info["relevance_score"] = relevance_score
                relevant.append(csv_info)
        
        # Sort by relevance score
        relevant.sort(key=lambda x: x["relevance_score"], reverse=True)
        return relevant
    
    def load_csv(self, filename: str, sample_size: Optional[int] = 5) -> Dict[str, Any]:
        """Load a CSV file and return its data with metadata."""
        filepath = self.data_dir / filename
        
        if not filepath.exists():
            raise ValueError(f"CSV file not found: {filename}")
        
        df = pd.read_csv(filepath)
        
        result = {
            "filename": filename,
            "description": self.csv_metadata.get(filename, {}).get("description", ""),
            "shape": df.shape,
            "columns": df.columns.tolist(),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "sample": df.head(sample_size).to_dict(orient="records") if sample_size else None,
            "full_data": df.to_dict(orient="records")
        }
        
        # Add basic statistics for numeric columns
        numeric_cols = df.select_dtypes(include=['number']).columns
        if len(numeric_cols) > 0:
            result["statistics"] = {}
            for col in numeric_cols:
                result["statistics"][col] = {
                    "min": float(df[col].min()),
                    "max": float(df[col].max()),
                    "mean": float(df[col].mean()),
                    "count": int(df[col].count())
                }
        
        return result
    
    def get_csv_summary(self, filename: str) -> Dict[str, Any]:
        """Get a summary of a CSV file without loading all data."""
        data = self.load_csv(filename, sample_size=3)
        # Remove full_data for summary
        data.pop("full_data", None)
        return data


def get_csv_manager() -> CSVManager:
    """Get a singleton instance of CSVManager."""
    return CSVManager()


def list_csvs_for_task(task_description: str) -> List[Dict[str, Any]]:
    """Find and return CSV files relevant to a task."""
    manager = get_csv_manager()
    relevant_csvs = manager.find_relevant_csvs(task_description)
    
    # Get summaries for top 3 most relevant
    summaries = []
    for csv_info in relevant_csvs[:3]:
        try:
            summary = manager.get_csv_summary(csv_info["filename"])
            summaries.append(summary)
        except Exception as e:
            print(f"Error loading {csv_info['filename']}: {e}")
    
    return summaries


def load_csv_data(filename: str) -> Dict[str, Any]:
    """Load full data from a specific CSV file."""
    manager = get_csv_manager()
    return manager.load_csv(filename)


# LangGraph tool function
def csv_manager_tool(action: str, **kwargs) -> Dict[str, Any]:
    """
    CSV management tool for LangGraph.
    
    Actions:
    - list: List all available CSV files
    - search: Find CSVs relevant to a query (requires 'query' param)
    - load: Load a specific CSV file (requires 'filename' param)
    - summary: Get summary of a CSV file (requires 'filename' param)
    """
    manager = get_csv_manager()
    
    if action == "list":
        return {"csvs": manager.list_available_csvs()}
    
    elif action == "search":
        query = kwargs.get("query", "")
        if not query:
            raise ValueError("Search action requires 'query' parameter")
        return {"relevant_csvs": manager.find_relevant_csvs(query)}
    
    elif action == "load":
        filename = kwargs.get("filename", "")
        if not filename:
            raise ValueError("Load action requires 'filename' parameter")
        return manager.load_csv(filename)
    
    elif action == "summary":
        filename = kwargs.get("filename", "")
        if not filename:
            raise ValueError("Summary action requires 'filename' parameter")
        return manager.get_csv_summary(filename)
    
    else:
        raise ValueError(f"Unknown action: {action}")
