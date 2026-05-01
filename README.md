# ⚛️ QuantumAlgebraSolver

纯 Python 量子算符代数计算库 — 自动处理非对易算符的对易子展开、BCH 展开、指数共轭、张量积化简与 PBW 正规排序。

## 目录

- [特性](#特性)
- [快速开始](#快速开始)
- [支持的算符与语法](#支持的算符与语法)
- [化简模式](#化简模式)
- [输出视图](#输出视图)
- [架构](#架构)
- [模块说明](#模块说明)
- [CLI 使用](#cli-使用)
- [Python API](#python-api)
- [Streamlit GUI](#streamlit-gui)
- [高级功能](#高级功能)
- [测试](#测试)
- [配置](#配置)
- [已知限制](#已知限制)
- [开发计划](#开发计划)

## 特性

| 特性 | 说明 |
|------|------|
| **对易子展开** | `[A, B]` 自动展开为 `A*B - B*A` 并通过 PBW 正规排序化简 |
| **BCH 展开** | Baker–Campbell–Hausdorff 公式，支持指定截断阶数 |
| **指数共轭** | `exp(A)*B*exp(-A)` 自动检测并展开（精确旋转 / Hadamard 引理） |
| **精确 SU(2) 旋转** | 宏观角度（π/2 脉冲等）使用精确三角函数，避免 Taylor 截断误差 |
| **PBW 正规排序** | 基于 Poincaré–Birkhoff–Witt 定理的规范形式化简 |
| **张量积** | `A @ B` 多子系统算符，不同子系统默认对易 |
| **隐式乘法** | `i theta Sz` 自动识别为 `i*theta*Sz` |
| **自定义参数** | `g, tau, theta, lambda, chi, ...` 自动创建为可对易符号 |
| **变量替换** | 支持 `theta_xy = (gx*Omega+gy*Pi)/(Omega^2-Pi^2)` 形式的中间变量定义 |
| **多项式/指数双模式** | 多项式展开 PBW 与保留 exp 形式的指数模式一键切换 |
| **多视图输出** | pbw_xyz / pbw_zyx / 对称化 / 中间形式 / 原始 / LaTeX / 可复制输入 |
| **项排序** | 按算符次数升序/降序排列 |
| **LaTeX 转换器** | 本地正则 + AI 双模式，将 LaTeX 转为项目语法 |
| **中英文界面** | Streamlit GUI 支持一键切换 |
| **可扩展代数** | 允许注册自定义对易关系 |

## 快速开始

### 安装依赖

```bash
pip install sympy lark streamlit
```

### Python API

```python
from quantum import QuantumAlgebraSolver

solver = QuantumAlgebraSolver()

# 基本对易子
result = solver.solve("[Sx, Sy]")
print(result["pbw_xyz"])       # I*hbar*Sz
print(result["latex"])         # i \hbar S_{z}

# BCH 展开
result = solver.solve("BCH(X=Sx, Y=Sy, order=3)")

# 指数共轭
result = solver.solve("exp(i theta Sz) Sx exp(-i theta Sz)")
# -> -sin(hbar*theta)*Sy + cos(hbar*theta)*Sx

# 指数乘积
result = solver.solve("exp(i Sx) * exp(i Sy) * exp(-i Sx) * exp(-i Sy)")

# 变量替换
defs = {"theta_xy": "(gx*Omega + gy*Pi)/(Omega^2 - Pi^2)"}
result = solver.solve("[Omega Jz + Pi Sz + gx Sx Jx, -i*theta_xy Sx Jy]", definitions=defs)
```

### CLI

```bash
# 单次计算
python -m quantum.cli "[Sx, Sy]"

# 交互模式
python -m quantum.cli --interactive

# 指定输出格式
python -m quantum.cli "[Sx, Sy]" --format latex
python -m quantum.cli "[Sx, Sy]" --format pbw_zyx

# 批量处理
python -m quantum.cli --file expressions.txt
```

### Streamlit GUI

```bash
streamlit run quantum/streamlit_app.py
```

## 支持的算符与语法

### 算符

| 分组 | 算符 | 对易关系 |
|------|------|----------|
| S 系统（子系统 1） | `Sx, Sy, Sz, S+, S-, S^2` | `[S_i, S_j] = iħ ε_ijk S_k` |
| J 系统（子系统 2） | `Jx, Jy, Jz, J+, J-, J^2` | `[J_i, J_j] = iħ ε_ijk J_k` |
| 谐振子（子系统 3） | `a, adag, a†` | `[a, adag] = 1` |

> **S 和 J 属不同子系统，默认对易**：`[S_i, J_j] = 0`。可通过 `AlgebraRegistry` 自定义。

### 语法速查

| 语法 | 含义 | 示例 |
|------|------|------|
| `A + B` | 加法 | `Sx + Sy` |
| `A - B` | 减法 | `Sx - Sy` |
| `A * B` | 显式乘法 | `Sx * Sy` |
| `A B` | 隐式乘法 | `i theta Sz` ≡ `i*theta*Sz` |
| `A / n` | 除常数 | `pi / 2` |
| `A ^ n` | 幂 | `Sx^2` ≡ `Sx*Sx` |
| `A @ B` | 张量积 | `Sx @ a` |
| `[A, B]` | 对易子 | `[Sx, Sy]` |
| `exp(X)` | 指数 | `exp(i theta Sz)` |
| `BCH(X=, Y=, order=N)` | BCH 展开 | `BCH(X=Sx, Y=Sy, order=3)` |

### 自定义参数

任何未被识别为量子算符的名称自动成为可对易参数（commutative symbol）：

```
g, tau, theta, lambda, chi, Omega, Pi, gx, gy, gz, theta_xy, theta_yx, ...
```

## 化简模式

| 模式 | 说明 | 适用场景 |
|------|------|----------|
| **多项式 (Polynomial)** | PBW 展开所有对易子，返回多项式形式 | 对易子计算、BCH 展开的结果 |
| **指数 (Exponential)** | 保留 `exp()` 形式，对指数乘积使用 BCH 组合 | 旋转算符推导、toggling frame 分析 |

## 输出视图

每次 `solve()` 返回一个结构化字典：

| 键 | 说明 |
|----|------|
| `input` | 原始输入字符串 |
| `raw` | 展开后、正规排序前的原始形式 |
| `pbw_xyz` | PBW 正规形式（Sx<Sy<Sz<Jx<Jy<Jz<a<adag） |
| `pbw_zyx` | PBW 正规形式（Sz<Sy<Sx<Jz<Jy<Jx<a<adag） |
| `intermediate` | 中间对易子形式（系数未完全合并） |
| `symmetrized` | 对称化展示（识别 AB+BA→{A,B} 模式） |
| `latex` | LaTeX 格式输出 |
| `input_format` | 可直接复制粘贴回输入框的格式 |

## 架构

```
┌──────────────────────────────────────────────────────┐
│                    User Interface                     │
│  ┌──────────┐  ┌────────────────┐  ┌─────────────┐  │
│  │   CLI    │  │   Streamlit    │  │  Python API  │  │
│  │ cli.py   │  │ streamlit_app  │  │   core.py    │  │
│  └────┬─────┘  └───────┬────────┘  └──────┬──────┘  │
│       └────────────────┼──────────────────┘          │
│                ┌───────▼────────┐                     │
│                │    Parser      │                     │
│                │  parser.py     │  Lark + SymPy       │
│                │  op_exp.py     │  OpExp 自定义指数   │
│                └───────┬────────┘                     │
│       ┌────────────────┼──────────────────┐          │
│  ┌────▼─────┐  ┌───────▼───────┐  ┌──────▼──────┐   │
│  │  Normal  │  │  Commutator   │  │     BCH     │   │
│  │  Order   │  │  Expansion    │  │  Expansion  │   │
│  │norm_order│  │ commutator.py │  │   bch.py    │   │
│  └────┬─────┘  └───────┬───────┘  └──────┬──────┘   │
│       └────────────────┼──────────────────┘          │
│                ┌───────▼────────┐                     │
│                │    Rotation    │                     │
│                │  rotation.py   │  精确 SU(2) 旋转    │
│                └───────┬────────┘                     │
│       ┌────────────────┼──────────────────┐          │
│  ┌────▼─────┐  ┌───────▼───────┐  ┌──────▼──────┐   │
│  │ Simplify │  │   Display     │  │  Substitutions│  │
│  │simplify  │  │  display.py   │  │ substitutions │  │
│  └──────────┘  └───────────────┘  └──────────────┘   │
└──────────────────────────────────────────────────────┘
```

## 模块说明

| 模块 | 文件 | 职责 |
|------|------|------|
| **core** | `core.py` | `QuantumAlgebraSolver` 主类，表达式解析-求解-输出流水线 |
| **algebra** | `algebra.py` | `AlgebraRegistry` 对易关系注册表，内置 SU(2) + 谐振子代数 |
| **parser** | `parser.py` | Lark 语法解析器，预处理（`S+`→`Sp` 等），隐式乘法，符号解析 |
| **op_exp** | `op_exp.py` | `OpExp` 自定义非对易指数类，防止 SymPy 自动约化 `exp(A)*exp(-A)` |
| **normal_order** | `normal_order.py` | PBW 正规排序引擎：worklist 冒泡算法 + 已知对易子替换 |
| **commutator** | `commutator.py` | 对易子展开 + Hadamard 引理（指数共轭 Taylor 展开） |
| **bch** | `bch.py` | BCH 公式展开至 6 阶 |
| **rotation** | `rotation.py` | 精确 SU(2) 有限角度旋转公式（替代 Taylor 截断） |
| **tensor_product** | `tensor_product.py` | `TensorProduct` 类，多子系统算符处理 |
| **simplify** | `simplify.py` | 启发式对称化（`AB+BA → {A,B}`），仅用于展示层 |
| **display** | `display.py` | 多视图输出格式化（LaTeX, pretty string） |
| **utils** | `utils.py` | 表达式分解 `decompose_expression`、安全化简 `safe_simplify` |
| **substitutions** | `substitutions.py` | 变量定义解析与替换引擎 |
| **term_order** | `term_order.py` | 按算符次数排序 |
| **latex_converter** | `latex_converter.py` | LaTeX → 项目语法转换器（本地 + AI 双模式） |
| **cli** | `cli.py` | 命令行接口 |
| **streamlit_app** | `streamlit_app.py` | Streamlit 图形界面（中英文、按键面板、LaTeX 预览） |

### 数据流

```
用户输入字符串
  │
  ▼
parser.py ──预处理 (S+→Sp, π→pi, …)──► Lark 解析 ──► QuantumTransformer
  │                                                    │
  │                                              OpExp / SymPy AST
  ▼
core.py._resolve()
  ├── handle_tensor_products()
  ├── _detect_exp_conjugation()  ──► rotation.py (精确旋转)
  │     └── 或 Hadamard 引理         或 Hadamard 引理
  └── _resolve_exp_product()     ──► bch.py (BCH 组合)
  │
  ▼
normal_order.py ──► PBW 正规排序 ──► collect like terms
  │
  ▼
display.py ──► 多视图输出 (pbw_xyz, pbw_zyx, symmetrized, latex, input_format)
simplify.py ──► 启发式对称化 (仅展示用)
term_order.py ─► 项排序 (可选)
```

## CLI 使用

```bash
# 直接计算
python -m quantum.cli "[Sx, Sy]"

# 交互模式
python -m quantum.cli --interactive

# 输出 LaTeX
python -m quantum.cli "[Sx, Sy]" --format latex

# 指定排序方向
python -m quantum.cli "Sy * Sx" --order zyx

# 从文件批量处理（每行一个表达式）
python -m quantum.cli --file input.txt

# 指数模式
python -m quantum.cli "exp(i Sx) * exp(i Sy)" --mode exponential
```

## Python API

### QuantumAlgebraSolver

```python
from quantum import QuantumAlgebraSolver

solver = QuantumAlgebraSolver(hbar_symbol='hbar')
```

#### 核心方法

```python
# 字符串求解（最常用）
result = solver.solve(
    input_str,                    # 表达式字符串
    target_order='xyz',           # 'xyz' | 'zyx'
    mode='polynomial',            # 'polynomial' | 'exponential'
    definitions=None,             # {name: defn_str} 变量替换
    sort_ascending=None,          # True/False/None 项排序
)

# 仅解析
expr = solver.parse(input_str, definitions=None)

# 正规排序
expr = solver.normal_order(expr, order='xyz')

# 对易子
comm = solver.commutator(a, b)

# BCH 展开
bch = solver.bch_expand(x, y, order=3)

# 指数共轭
conj = solver.exp_conjugate(a, b, order=4)
```

#### 底层 API

```python
from quantum import (
    normal_order,         # PBW 正规排序
    expand_commutator,    # 对易子展开
    bch_expand,           # BCH 展开
    exact_rotate_expression,  # 精确 SU(2) 旋转
)
from quantum.algebra import AlgebraRegistry, build_default_algebra
```

### 自定义代数

```python
from quantum.algebra import AlgebraRegistry
from quantum import QuantumAlgebraSolver
import sympy as sp

reg = AlgebraRegistry(hbar=sp.Symbol('hbar', commutative=True))

# 注册对易规则
X = sp.Symbol('X', commutative=False)
Y = sp.Symbol('Y', commutative=False)
reg.add_rule('X', 'Y', sp.Integer(42))
reg.set_subsystem('X', 1)
reg.set_subsystem('Y', 1)

solver = QuantumAlgebraSolver(algebras=reg)
solver._symbol_table['X'] = X
solver._symbol_table['Y'] = Y
result = solver.commutator(X, Y)  # -> 42
```

## Streamlit GUI

```bash
streamlit run quantum/streamlit_app.py
```

### 界面布局

```
┌─ 侧边栏 ─────────────────────┐  ┌─ 主区域 ──────────────────────────┐
│  语言: [中文 | English]       │  │  ⚛️ Quantum Algebra Solver       │
│  设置                         │  │                                   │
│    主排序方向: [xyz | zyx]    │  │  🔣 算符面板 (可展开)              │
│    化简模式: [多项式 | 指数]   │  │    Sx Sy Sz S+ S- S²             │
│    BCH 阶数: [1-6]            │  │    Jx Jy Jz J+ J- J²             │
│    Hadamard 阶数: [1-6]       │  │    a adag | i hbar pi ^ * @ ...  │
│    项排序: [默认|升序|降序]   │  │    [ , ]  exp()  BCH()  ⌫  清空  │
│                                │  │                                   │
│  速查手册                      │  │  🔤 LaTeX 转换器 (可展开)         │
│                                │  │  📐 变量定义 (可展开)             │
│  历史记录                      │  │                                   │
│                                │  │  输入框: [___________________] [计算]
│                                │  │  LaTeX 实时预览                   │
│                                │  │                                   │
│                                │  │  结果 (7 个标签页)                │
└────────────────────────────────┘  └───────────────────────────────────┘
```

## 高级功能

### 变量替换

在 Streamlit GUI 的 "📐 变量定义" 区域或通过 API 的 `definitions` 参数：

```
theta_xy = (gx*Omega + gy*Pi)/(Omega^2 - Pi^2)
theta_yx = -(gx*Pi + gy*Omega)/(Omega^2 - Pi^2)
```

API 用法：
```python
from quantum.substitutions import parse_definitions
defs = parse_definitions("theta_xy = (gx*Omega + gy*Pi)/(Omega^2 - Pi^2)")
result = solver.solve("[..., theta_xy * Sx Jy]", definitions=defs)
```

### LaTeX 转换器

**本地模式**（默认）：正则替换常见 LaTeX 模式：

| LaTeX | 项目语法 |
|-------|----------|
| `\hbar` | `hbar` |
| `\theta_{xy}` | `theta_xy` |
| `\frac{a}{b}` | `(a)/(b)` |
| `S_{x}` | `Sx` |
| `e^{i\theta S_z}` | `exp(i theta Sz)` |

**AI 模式**：需在 `quantum/api_config.json` 中配置：
```json
{
    "base_url": "https://api.openai.com/v1",
    "api_key": "sk-...",
    "model": "gpt-4o"
}
```

### 精确旋转

对于 `exp(-iθ X) * B * exp(iθ X)` 且 X 是单个自旋算符的模式，使用精确三角函数公式而非 Taylor 截断：

| 生成元 | 算符 | 精确结果 |
|--------|------|----------|
| Jx | Jy | Jy·cos(ħθ) + Jz·sin(ħθ) |
| Jx | Jz | Jz·cos(ħθ) − Jy·sin(ħθ) |

此时若 B 为 `exp(H)`，则旋转 H 内部各个算符后重建 `exp(H_rotated)`。

### OpExp — 自定义非对易指数

SymPy 原生的 `sp.exp` 的 `is_commutative = True`，导致 `exp(A)*exp(-A)` 被 Mul 核心当作标量约化为 1。`OpExp` 类设 `is_commutative = False`，确保每个指数因子作为独立的非对易对象保留在乘积中。

## 测试

```bash
# 运行全部测试
PYTHONNOUSERSITE=1 E:/mamba/envs/manimce/python -m pytest quantum/tests/ -v

# 仅运行特定文件
PYTHONNOUSERSITE=1 E:/mamba/envs/manimce/python -m pytest quantum/tests/test_commutator.py -v
```

**测试文件**：

| 文件 | 测试数 | 覆盖内容 |
|------|--------|----------|
| `test_commutator.py` | 22 | 基本对易子、升降算符、Jacobi 恒等式、子系统对易、结构化输出 |
| `test_normal_order.py` | 8 | PBW 排序、幂等性、深度化简 |
| `test_bch.py` | 8 | BCH 各阶、指数共轭 |
| `test_parser.py` | 16 | 预处理、解析、特殊算符、隐式乘法 |
| `test_tensor.py` | 6 | 张量积、自定义代数 |

**当前状态：56 个测试全部通过** ✓

## 配置

### api_config.json（AI LaTeX 转换）

```json
{
    "base_url": "https://api.openai.com/v1",
    "api_key": "sk-your-key-here",
    "model": "gpt-4o"
}
```

文件位置：`quantum/api_config.json`

### 环境要求

- Python ≥ 3.10
- sympy ≥ 1.12
- lark ≥ 1.1
- streamlit ≥ 1.28 （仅 GUI 需要）
- pytest （仅测试需要）

使用 conda 环境 `manimce` 时，所有依赖均已预装。

## 已知限制

1. **指数模式复杂度**：4 个以上指数因子的 BCH 组合会产生极大的表达式。建议拆分为多步计算。

2. **隐式乘法与除法优先级**：`pi/2 Jx` 解析为 `pi/(2*Jx)`。请使用 `pi/2 * Jx` 或 `(pi/2) Jx`。

3. **高阶 BCH**：内置至 6 阶。更高阶可迭代调用 `bch_expand`。

4. **OpExp 不可交换**：`OpExp(A)*OpExp(B) ≠ OpExp(B)*OpExp(A)` 除非 `[A,B]=0`。

5. **ħ 符号处理**：`sin(pi*hbar/2)` 等三角形式保留符号 ħ。若需数值结果，设置 `hbar=1`。

## 开发计划

- [ ] 多项式模式：`exp(A)*exp(B)*...` 自动 BCH 展开为多项式（而非仅返回指数乘积）
- [ ] 多指数 BCH 组合的截断优化（避免指数级项数增长）
- [ ] 光标位置插入（Streamlit 自定义组件）
- [ ] 图片上传 LaTeX 识别（AI 模式扩展）
- [x] 精确 SU(2) 旋转公式
- [x] 自定义非对易指数 OpExp
- [x] 变量替换引擎
- [x] 项排序（升序/降序）
- [x] LaTeX 转换器（本地 + AI）
- [x] 中英文界面切换
- [x] 一键复制输入格式
