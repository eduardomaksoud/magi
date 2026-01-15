import io
import sys
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import seaborn
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from tools.tool_wrapper import standardize_tool_response

@standardize_tool_response
def execute_code(code: str):
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    
    try:
        allowed_builtins = {
            'print', 'len', 'range', 'enumerate', 'zip', 'min', 'max', 
            'sum', 'abs', 'round', 'sorted', 'list', 'dict', 'tuple', 
            'set', 'str', 'int', 'float', 'bool', 'type', '__import__',
            'hasattr', 'getattr', 'setattr', 'isinstance', 'issubclass',
            'open', 'ord', 'chr', 'hex', 'oct', 'bin', 'pow', 'divmod'
        }
        
        if isinstance(__builtins__, dict):
            restricted_builtins = {k: __builtins__[k] for k in allowed_builtins if k in __builtins__}
        else:
            restricted_builtins = {k: getattr(__builtins__, k) for k in allowed_builtins if hasattr(__builtins__, k)}
        
        exec_globals = {
            '__builtins__': restricted_builtins,
            'plt': plt,
            'matplotlib': matplotlib,
            'io': io,
            'np': np,
            'numpy': np,
            'pd': pd,
            'pandas': pd,
            'scipy': scipy,
            'seaborn': seaborn
        }
        
        exec(code, exec_globals)
    
        from utils.config_loader import ConfigLoader
        config = ConfigLoader()
        
        svg_buffer = io.StringIO()
        plt.savefig(svg_buffer, format='svg', bbox_inches='tight')
        svg_buffer.seek(0)
        
        svg_output = svg_buffer.read()
        svg_buffer.close()
        
        plt.close('all')
        
        output = sys.stdout.getvalue()
        
        return {
            "svg_content": svg_output,
            "stdout": output,
            "metadata": {
                "format": "svg",
                "size_chars": len(svg_output)
            }
        }
        
    except SyntaxError as e:
        raise ValueError(f"Syntax error in code: {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Error executing code: {str(e)}")
    finally:
        sys.stdout = old_stdout


class CodeInput(BaseModel):
    code: str = Field(
        description="Python matplotlib code to execute. Do NOT call plt.show() or plt.savefig()."
    )

execute_matplotlib_code_tool = StructuredTool.from_function(
    func=execute_code,
    name="execute_matplotlib_code",
    description="Execute matplotlib code and returns SVG output that you can directly use or embed in your visualization. Do NOT call plt.show() or plt.savefig() - done automatically. The SVG is editable text that you can incorporate into your final output. Use it for basic charts and visualizations.",
    args_schema=CodeInput
)