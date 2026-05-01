#!/usr/bin/env python3
"""Streamlit GUI for QuantumAlgebraSolver — virtual keypad, LaTeX preview, i18n, dual modes.

Run with:  streamlit run quantum/streamlit_app.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import streamlit as st
except ImportError:
    print("Streamlit is required. Install with: pip install streamlit")
    sys.exit(1)

from quantum.core import QuantumAlgebraSolver

# ---------------------------------------------------------------------------
# i18n
# ---------------------------------------------------------------------------
T = {
    'zh': {
        'title': "⚛️ 量子代数求解器",
        'subtitle': "计算对易子、BCH展开、指数共轭与正规排序。",
        'settings': "设置",
        'primary_order': "主排序方向",
        'mode_label': "化简模式",
        'mode_poly': "多项式 (PBW 展开)",
        'mode_exp': "指数型 (保持 exp 形式)",
        'bch_order': "BCH 展开阶数",
        'hadamard_order': "Hadamard 展开阶数",
        'quick_ref': "速查手册",
        'operators': "算符",
        'spin_s': "S 系统",
        'spin_j': "J 系统",
        'ho_ops': "谐振子",
        'math_symbols': "数学符号",
        'expr_label': "输入量子代数表达式：",
        'placeholder': "例如：[Sx, Sy] 或 BCH(X=Sx, Y=Sy, order=3)",
        'compute_btn': "计算",
        'results': "计算结果",
        'tab_pbw_xyz': "PBW (xyz)",
        'tab_pbw_zyx': "PBW (zyx)",
        'tab_sym': "对称化",
        'tab_inter': "中间形式",
        'tab_raw': "原始",
        'tab_latex': "LaTeX",
        'tab_input_fmt': "📋 可复制输入",
        'caption_xyz': "Sx 在 Sy 前，Sy 在 Sz 前",
        'caption_zyx': "Sz 在 Sy 前，Sy 在 Sx 前",
        'caption_sym': "启发式人类友好形式",
        'caption_inter': "完全化简前的中间对易子形式",
        'caption_raw': "展开后、正规排序前",
        'caption_input_fmt': "可直接复制粘贴回输入框进行下一步计算",
        'history': "历史记录",
        'footer': "QuantumAlgebraSolver v0.2.0 — SymPy + Lark + Streamlit",
        'lang_label': "语言 / Language",
        'error_prefix': "错误",
        'computing': "计算中...",
        'latex_preview': "LaTeX 实时预览",
        'keypad_clear': "清空",
        'keypad_back': "退格",
    },
    'en': {
        'title': "⚛️ Quantum Algebra Solver",
        'subtitle': "Compute commutators, BCH expansions, exponential conjugation & normal ordering.",
        'settings': "Settings",
        'primary_order': "Primary order",
        'mode_label': "Simplification mode",
        'mode_poly': "Polynomial (PBW expand)",
        'mode_exp': "Exponential (keep exp form)",
        'bch_order': "BCH expansion order",
        'hadamard_order': "Hadamard expansion order",
        'quick_ref': "Quick Reference",
        'operators': "Operators",
        'spin_s': "S System",
        'spin_j': "J System",
        'ho_ops': "Harmonic Oscillator",
        'math_symbols': "Math Symbols",
        'expr_label': "Enter quantum algebra expression:",
        'placeholder': "e.g., [Sx, Sy] or BCH(X=Sx, Y=Sy, order=3)",
        'compute_btn': "Compute",
        'results': "Results",
        'tab_pbw_xyz': "PBW (xyz)",
        'tab_pbw_zyx': "PBW (zyx)",
        'tab_sym': "Symmetrized",
        'tab_inter': "Intermediate",
        'tab_raw': "Raw",
        'tab_latex': "LaTeX",
        'tab_input_fmt': "📋 Copyable Input",
        'caption_xyz': "Sx before Sy before Sz",
        'caption_zyx': "Sz before Sy before Sx",
        'caption_sym': "Heuristic human-friendly form",
        'caption_inter': "Intermediate commutator before full simplification",
        'caption_raw': "After expansion, before normal ordering",
        'caption_input_fmt': "Can be copy-pasted back into the input for chained computation",
        'history': "History",
        'footer': "QuantumAlgebraSolver v0.2.0 — SymPy + Lark + Streamlit",
        'lang_label': "Language",
        'error_prefix': "Error",
        'computing': "Computing...",
        'latex_preview': "LaTeX Live Preview",
        'keypad_clear': "Clear",
        'keypad_back': "⌫",
    }
}

# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Quantum Algebra Solver", page_icon="⚛️", layout="wide")

@st.cache_resource
def get_solver():
    return QuantumAlgebraSolver()

solver = get_solver()

if 'lang' not in st.session_state:
    st.session_state.lang = 'zh'
if 'input_value' not in st.session_state:
    st.session_state.input_value = ''
if 'defn_text' not in st.session_state:
    st.session_state.defn_text = ''
if 'history' not in st.session_state:
    st.session_state.history = []


def t(key):
    return T[st.session_state.lang].get(key, key)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    lang = st.selectbox(t('lang_label'), ['中文', 'English'],
                        index=0 if st.session_state.lang == 'zh' else 1)
    st.session_state.lang = 'zh' if lang == '中文' else 'en'

    st.header(t('settings'))
    target_order = st.selectbox(t('primary_order'), ['xyz', 'zyx'], index=0)

    mode = st.radio(t('mode_label'),
                    [t('mode_poly'), t('mode_exp')],
                    index=0)
    internal_mode = 'polynomial' if t('mode_poly') in mode else 'exponential'

    bch_order = st.slider(t('bch_order'), 1, 6, 3,
                          help="BCH 公式的截断阶数 / BCH formula truncation order")
    hadamard_order = st.slider(t('hadamard_order'), 1, 6, 4,
                               help="指数共轭 Hadamard 展开阶数 / Hadamard lemma expansion order")

    sort_opt = st.radio("项排序 / Term order",
                         ["默认 / Default", "低次→高次 / Ascending", "高次→低次 / Descending"],
                         index=0, key='sort_radio')
    sort_map = {"默认 / Default": None, "低次→高次 / Ascending": True, "高次→低次 / Descending": False}
    sort_ascending = sort_map.get(sort_opt)

    st.divider()

    with st.expander(t('quick_ref'), expanded=False):
        st.markdown(f"""
        **{t('spin_s')}:** `Sx, Sy, Sz, S+, S-, S^2`
        **{t('spin_j')}:** `Jx, Jy, Jz, J+, J-, J^2`
        **{t('ho_ops')}:** `a, adag, a†`
        **常数:** `hbar, ħ, i, pi`
        **自定义参数:** `g, tau, theta, lambda, chi, ...`

        **语法:**
        `[A, B]` — 对易子
        `A @ B` — 张量积
        `exp(X)` — 指数
        `BCH(X=..., Y=..., order=N)` — BCH 展开
        `A B` — 隐式乘法 (如 `i theta Sz`)
        """)

    if st.session_state.history:
        st.divider()
        st.header(t('history'))
        for i, entry in enumerate(reversed(st.session_state.history[-10:])):
            with st.expander(f"{entry['expr'][:45]}...", expanded=False):
                st.code(str(entry.get('pbw_xyz', '')), language="text")

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
st.title(t('title'))
st.markdown(t('subtitle'))

# ===========================================================================
# Virtual Keypad — all buttons use on_click to avoid widget-session_state conflict
# ===========================================================================
def _kp_append(text):
    st.session_state.input_value += text

def _kp_back():
    if st.session_state.input_value:
        st.session_state.input_value = st.session_state.input_value[:-1]

def _kp_clear():
    st.session_state.input_value = ''

with st.expander("🔣 算符面板 / Operator Keypad", expanded=False):
    # Row 1: S system
    st.caption(f"**{t('spin_s')}**")
    s_keys = ['Sx', 'Sy', 'Sz', 'S+', 'S-', 'S^2']
    s_cols = st.columns(len(s_keys))
    for col, key in zip(s_cols, s_keys):
        with col:
            st.button(key, key=f"s_{key}", use_container_width=True,
                      on_click=_kp_append, args=(key + ' ',))

    # Row 2: J system
    st.caption(f"**{t('spin_j')}**")
    j_keys = ['Jx', 'Jy', 'Jz', 'J+', 'J-', 'J^2']
    j_cols = st.columns(len(j_keys))
    for col, key in zip(j_cols, j_keys):
        with col:
            st.button(key, key=f"j_{key}", use_container_width=True,
                      on_click=_kp_append, args=(key + ' ',))

    # Row 3: HO + Math symbols
    r3_left, r3_right = st.columns([1, 2])
    with r3_left:
        st.caption(f"**{t('ho_ops')}**")
        for col, key in zip(st.columns(2), ['a', 'adag']):
            with col:
                st.button(key, key=f"ho_{key}", use_container_width=True,
                          on_click=_kp_append, args=(key + ' ',))

    with r3_right:
        st.caption(f"**{t('math_symbols')}**")
        math_keys = ['i', 'hbar', 'pi', '^', '*', '@',
                     '(', ')', '[', ']', ',']
        math_cols = st.columns(len(math_keys))
        for col, key in zip(math_cols, math_keys):
            with col:
                st.button(key, key=f"math_{key}", use_container_width=True,
                          on_click=_kp_append, args=(key,))

    # Row 4: Templates + Controls
    st.caption("**模板 / Templates**")
    tpl_cols = st.columns(5)
    with tpl_cols[0]:
        st.button('[ , ]', key='tpl_comm', use_container_width=True,
                  on_click=_kp_append, args=('[ , ]',))
    with tpl_cols[1]:
        st.button('exp()', key='tpl_exp', use_container_width=True,
                  on_click=_kp_append, args=('exp()',))
    with tpl_cols[2]:
        st.button('BCH()', key='tpl_bch', use_container_width=True,
                  on_click=_kp_append, args=(f'BCH(X=, Y=, order={bch_order})',))
    with tpl_cols[3]:
        st.button(t('keypad_back'), key='kp_back', use_container_width=True,
                  on_click=_kp_back)
    with tpl_cols[4]:
        st.button(t('keypad_clear'), key='kp_clear', use_container_width=True,
                  on_click=_kp_clear)

# ===========================================================================
# Expression input
# ===========================================================================
st.subheader(t('expr_label'))
col1, col2 = st.columns([5, 1])
with col1:
    expr_input = st.text_input(
        t('expr_label'),
        placeholder=t('placeholder'),
        key='input_value',
        label_visibility='collapsed',
    )

with col2:
    compute_btn = st.button(t('compute_btn'), type='primary', use_container_width=True)

# LaTeX Converter
with st.expander("🔤 LaTeX → 项目语法 / LaTeX Converter", expanded=False):
    latex_mode = st.radio("转换模式 / Mode", ["本地 / Local", "AI (需配置API)"],
                          index=0, horizontal=True, key='latex_mode')
    latex_input = st.text_area("输入 LaTeX 代码:", key='latex_input',
                                placeholder="\\theta_{xy} = \\frac{g_{x} \\Omega + g_{y} \\Pi}{\\Omega^{2} - \\Pi^{2}}",
                                height=80)
    if st.button("转换 / Convert", key='latex_convert_btn'):
        from quantum.latex_converter import latex_to_syntax_local, latex_to_syntax_ai
        if 'AI' in latex_mode:
            doc_path = os.path.join(os.path.dirname(__file__), 'DOCUMENTATION.md')
            result_syntax = latex_to_syntax_ai(latex_input, doc_path=doc_path)
        else:
            result_syntax = latex_to_syntax_local(latex_input)
        st.session_state.latex_result = result_syntax
    if 'latex_result' in st.session_state and st.session_state.latex_result:
        st.code(st.session_state.latex_result, language='text')
        if st.button("📋 复制到输入框 / Copy to Input",
                     key='latex_copy_btn'):
            st.session_state.input_value = st.session_state.latex_result

# Variable definitions
with st.expander("📐 变量定义 / Variable Definitions", expanded=False):
    if 'defn_text' not in st.session_state:
        st.session_state.defn_text = ''
    defn_text = st.text_area(
        "每行一个定义:  name = expression  (如 theta_xy = (gx*Omega + gy*Pi)/(Omega^2 - Pi^2))",
        value=st.session_state.defn_text,
        key='defn_area',
        height=120,
        placeholder="theta_xy = (gx*Omega + gy*Pi)/(Omega^2 - Pi^2)\ntheta_yx = -(gx*Pi + gy*Omega)/(Omega^2 - Pi^2)",
    )
    st.session_state.defn_text = defn_text

# ===========================================================================
# LaTeX Live Preview
# ===========================================================================
if st.session_state.input_value.strip():
    try:
        parsed = solver.parse(st.session_state.input_value.strip())
        latex_str = solver._to_latex(parsed)
        st.caption(f"**{t('latex_preview')}:**")
        st.latex(latex_str)
    except Exception:
        # Silently ignore parse errors during preview
        pass

# ===========================================================================
# Example chips
# ===========================================================================
st.caption("或点击示例 / Try an example:")
examples = [
    "[Sx, Sy]", "[a, adag]", "[Sx^2, Sy^2]",
    "BCH(X=Sx, Y=Sy, order=3)",
    "exp(i theta Sz) Sx exp(-i theta Sz)",
    "[g*Sz*Jy, g*Sz*Jz]",
]
def _set_example(val):
    st.session_state.input_value = val

example_cols = st.columns(len(examples))
for i, (col, ex) in enumerate(zip(example_cols, examples)):
    with col:
        st.button(ex, key=f"ex_{i}", use_container_width=True,
                  on_click=_set_example, args=(ex,))

# ===========================================================================
# Compute & display results
# ===========================================================================
if compute_btn and st.session_state.input_value.strip():
    expr_input_val = st.session_state.input_value.strip()

    solver._hadamard_order = hadamard_order
    solver._bch_order = bch_order

    # Parse variable definitions
    from quantum.substitutions import parse_definitions
    defs = parse_definitions(st.session_state.get('defn_text', ''))

    with st.spinner(t('computing')):
        result = solver.solve(expr_input_val, target_order=target_order, mode=internal_mode,
                              definitions=defs, sort_ascending=sort_ascending)

    if result.get('error'):
        st.error(f"{t('error_prefix')}: {result['error']}")
    else:
        st.divider()
        st.header(t('results'))

        tab_labels = [
            t('tab_pbw_xyz'), t('tab_pbw_zyx'), t('tab_sym'),
            t('tab_inter'), t('tab_raw'), t('tab_latex'),
            t('tab_input_fmt'),
        ]
        tabs = st.tabs(tab_labels)

        with tabs[0]:
            st.code(str(result.get('pbw_xyz', 'N/A')), language='text')
            st.caption(t('caption_xyz'))

        with tabs[1]:
            st.code(str(result.get('pbw_zyx', 'N/A')), language='text')
            st.caption(t('caption_zyx'))

        with tabs[2]:
            st.code(str(result.get('symmetrized', 'N/A')), language='text')
            st.caption(t('caption_sym'))

        with tabs[3]:
            st.code(str(result.get('intermediate', 'N/A')), language='text')
            st.caption(t('caption_inter'))

        with tabs[4]:
            st.code(str(result.get('raw', 'N/A')), language='text')
            st.caption(t('caption_raw'))

        with tabs[5]:
            latex = result.get('latex', '')
            if latex:
                st.latex(latex)
            st.code(latex, language='latex')

        with tabs[6]:
            input_fmt = result.get('input_format', '')
            st.code(input_fmt, language='text')
            st.caption(t('caption_input_fmt'))

        # History
        entry = {'expr': expr_input_val, 'pbw_xyz': str(result.get('pbw_xyz', ''))}
        if not st.session_state.history or st.session_state.history[-1]['expr'] != entry['expr']:
            st.session_state.history.append(entry)

st.divider()
st.caption(t('footer'))
