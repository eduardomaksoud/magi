import io
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from langchain_core.tools import Tool
import json

def execute_code(code: str) -> str:
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    
    svg_output = None
    error_msg = None
    
    try:
        # Create a restricted globals dict
        allowed_builtins = {
            'print', 'len', 'range', 'enumerate', 'zip', 'min', 'max', 
            'sum', 'abs', 'round', 'sorted', 'list', 'dict', 'tuple', 
            'set', 'str', 'int', 'float', 'bool', 'type'
        }
        
        restricted_builtins = {k: getattr(__builtins__, k) for k in allowed_builtins if hasattr(__builtins__, k)}
        
        exec_globals = {
            '__builtins__': restricted_builtins,
            'plt': plt,
            'matplotlib': matplotlib,
            'io': io,
        }
        
        exec(code, exec_globals)
        
        # Try to capture SVG from matplotlib
        svg_buffer = io.StringIO()
        plt.savefig(svg_buffer, format='svg', bbox_inches='tight', transparent=True)
        svg_output = svg_buffer.getvalue()
        svg_buffer.close()
        
        plt.close('all')
        
    except Exception as e:
        error_msg = f"Error executing code: {str(e)}"
    
    finally:
        output = sys.stdout.getvalue()
        sys.stdout = old_stdout
    
    result = {
        "stdout": output,
        "svg": svg_output,
        "error": error_msg
    }
    
    return json.dumps(result)

execute_code_tool = Tool(
    name="execute_matplotlib_code",
    description="Execute matplotlib code to generate charts. Returns SVG output if successful. Code should create a matplotlib figure and plot.",
    func=execute_code
)
