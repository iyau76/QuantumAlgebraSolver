"""LaTeX-to-project-syntax converter.

Two modes:
1. Local: regex-based conversion of common quantum LaTeX patterns.
2. AI: sends LaTeX + documentation to a configurable LLM API.
"""

import re
import json
import os


def latex_to_syntax_local(latex_str):
    """Convert common LaTeX quantum expressions to project syntax using regex.

    Handles:
        \\hbar, \\theta, \\tau, \\lambda, \\chi, \\pi, \\Omega, \\Pi, \\g -> hbar, theta, ...
        ^{...} -> ^(...)
        _{...} -> _(...) or just concatenated
        \\frac{a}{b} -> (a)/(b)
        \\left( ... \\right) -> ( ... )
        S_x, S_y, S_z -> Sx, Sy, Sz
        J_x, J_y, J_z -> Jx, Jy, Jz
        e^{...} or \\exp(...) -> exp(...)
        [A, B] (LaTeX bracket) -> [A, B] (same)
        \\cdot -> *
    """
    s = latex_str.strip()

    # Greek letters and special symbols
    greek_map = {
        '\\hbar': 'hbar', '\\theta': 'theta', '\\tau': 'tau',
        '\\lambda': 'lambda', '\\chi': 'chi', '\\pi': 'pi',
        '\\alpha': 'alpha', '\\beta': 'beta', '\\gamma': 'gamma',
        '\\delta': 'delta', '\\omega': 'omega', '\\omega': 'omega',
        '\\Omega': 'Omega', '\\Pi': 'Pi', '\\Sigma': 'Sigma',
        '\\Delta': 'Delta', '\\Gamma': 'Gamma',
    }
    for latex, name in greek_map.items():
        s = s.replace(latex, name)

    # Fraction: \\frac{a}{b} -> (a)/(b)
    s = re.sub(r'\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}',
               r'(\1)/(\2)', s)

    # Subscripts with operators: S_{x} -> Sx, J_{y} -> Jy
    for base in ['S', 'J']:
        for sub, letter in [('x', 'x'), ('y', 'y'), ('z', 'z'), ('+', '+'), ('-', '-')]:
            s = s.replace(f'{base}_{{{letter}}}', f'{base}{letter}')
            s = s.replace(f'{base}_{letter}', f'{base}{letter}')

    # Generic subscript: g_{xy} -> g_xy (keep underscore)
    s = re.sub(r'_\{([a-zA-Z0-9]+)\}', r'_\1', s)

    # Superscripts: ^{...} -> ^(...)
    s = re.sub(r'\^\{([^}]+)\}', r'^(\1)', s)

    # Exponential: e^{...} or \\exp(...) -> exp(...)
    s = re.sub(r'e\^\{([^}]+)\}', r'exp(\1)', s)
    s = re.sub(r'\\exp\\left\(([^)]+)\\right\)', r'exp(\1)', s)

    # Remove \\left and \\right
    s = s.replace('\\left', '').replace('\\right', '')

    # \\cdot -> *
    s = s.replace('\\cdot', '*')

    # \\, (thin space) -> space
    s = s.replace('\\,', ' ')

    # Clean up whitespace
    s = re.sub(r'\s+', ' ', s).strip()

    return s


def latex_to_syntax_ai(latex_str, doc_path=None):
    """Use an AI API to convert LaTeX to project syntax.

    Requires api_config.json with keys: base_url, api_key, model.

    Args:
        latex_str: LaTeX code or image description.
        doc_path: Path to DOCUMENTATION.md for context.

    Returns:
        Converted project syntax string, or error message.
    """
    config_path = os.path.join(os.path.dirname(__file__), 'api_config.json')
    if not os.path.exists(config_path):
        return ("[AI 模式未配置] 请在 quantum/api_config.json 中设置 base_url, api_key, model。\n"
                "示例: {\"base_url\": \"https://api.openai.com/v1\", "
                "\"api_key\": \"sk-...\", \"model\": \"gpt-4o\"}")

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception as e:
        return f"[配置读取失败] {e}"

    base_url = config.get('base_url', '')
    api_key = config.get('api_key', '')
    model = config.get('model', 'gpt-4o')

    if not base_url or not api_key:
        return "[AI 模式未配置] base_url 或 api_key 为空"

    # Load documentation
    doc_text = ""
    if doc_path and os.path.exists(doc_path):
        with open(doc_path, 'r', encoding='utf-8') as f:
            doc_text = f.read()

    system_prompt = f"""You are a quantum algebra syntax converter. Convert LaTeX expressions
to the project's input syntax. Here is the syntax reference:

{doc_text[:4000]}

Output ONLY the converted expression, nothing else."""

    user_prompt = f"Convert this LaTeX to the project syntax:\n{latex_str}"

    try:
        import urllib.request
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.0,
                "max_tokens": 2000,
            }).encode('utf-8'),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data['choices'][0]['message']['content'].strip()
    except Exception as e:
        return f"[AI 请求失败] {e}"
