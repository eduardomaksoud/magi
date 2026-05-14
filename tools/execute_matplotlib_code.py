import hashlib
import io
import os
import re
import threading
from pathlib import Path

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

_matplotlib_lock = threading.Lock()


class CodeInput(BaseModel):
    code: str = Field(description="Python matplotlib code to execute. Do NOT call plt.show() or plt.savefig().")


@standardize_tool_response
def _execute_code(code: str):
    output_buffer = io.StringIO()

    allowed_builtins = {
        'print', 'len', 'range', 'enumerate', 'zip', 'min', 'max',
        'sum', 'abs', 'round', 'sorted', 'list', 'dict', 'tuple',
        'set', 'str', 'int', 'float', 'bool', 'type', '__import__',
        'hasattr', 'getattr', 'setattr', 'isinstance', 'issubclass',
        'open', 'ord', 'chr', 'hex', 'oct', 'bin', 'pow', 'divmod',
    }

    if isinstance(__builtins__, dict):
        restricted_builtins = {k: __builtins__[k] for k in allowed_builtins if k in __builtins__}
    else:
        restricted_builtins = {k: getattr(__builtins__, k) for k in allowed_builtins if hasattr(__builtins__, k)}

    _real_print = restricted_builtins.get('print', print)
    def _captured_print(*args, **kwargs):
        kwargs.setdefault('file', output_buffer)
        _real_print(*args, **kwargs)
    restricted_builtins = {**restricted_builtins, 'print': _captured_print}

    exec_globals = {
        '__builtins__': restricted_builtins,
        'plt': plt, 'matplotlib': matplotlib, 'io': io,
        'np': np, 'numpy': np,
        'pd': pd, 'pandas': pd,
        'scipy': scipy, 'seaborn': seaborn,
    }

    try:
        with _matplotlib_lock:
            plt.rcParams.update({
                'figure.figsize': (16, 10),
                'font.size': 12,
                'axes.titlesize': 16,
                'axes.labelsize': 13,
                'xtick.labelsize': 11,
                'ytick.labelsize': 11,
                'legend.fontsize': 11,
                'figure.dpi': 100,
            })
            exec(code, exec_globals)
            try:
                plt.tight_layout()
            except Exception:
                pass
            svg_buffer = io.StringIO()
            plt.savefig(svg_buffer, format='svg', bbox_inches='tight')
            svg_buffer.seek(0)
            svg_output = svg_buffer.read()
            svg_buffer.close()
            plt.close('all')

        output_dir = os.environ.get('INFOGRAPHIC_OUTPUT_DIR', 'outputs/current')
        tmp_dir = Path(output_dir) / "elements" / "matplotlib_tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        name = hashlib.md5(svg_output[:500].encode()).hexdigest()[:8]
        saved_path = str(tmp_dir / f"{name}.svg")
        Path(saved_path).write_text(svg_output)

        match = re.search(r'viewBox="([^"]*)"', svg_output)
        viewbox = match.group(1) if match else "unknown"

        return {
            "full_svg_path": saved_path,
            "viewBox": viewbox,
            "size_chars": len(svg_output),
            "stdout": output_buffer.getvalue(),
        }
    except SyntaxError as e:
        raise ValueError(f"Syntax error in code: {e}")
    except Exception as e:
        raise RuntimeError(f"Error executing code: {e}")


execute_matplotlib_code = StructuredTool.from_function(
    func=_execute_code,
    name="execute_matplotlib_code",
    description=(
        "Execute matplotlib code and return the file path to the generated SVG. Do NOT call plt.show() or plt.savefig() — done automatically. "
        "The full SVG is saved to disk at full_svg_path. "
        "In your final SVG output, use <!--MATPLOTLIB:full_svg_path--> to reference the chart and the system will embed the full SVG. "
        "You can load remote datasets directly with pd.read_csv(url) or pd.read_excel(url)."
    ),
    args_schema=CodeInput,
)
