# QuantumAlgebraSolver 操作文档

## 概述

QuantumAlgebraSolver 是一个纯 Python 量子算符代数计算库，用于自动处理非对易算符的代数运算，包括：对易子展开、BCH 展开、指数共轭、张量积、以及 PBW 正规排序。提供 CLI 和 Streamlit GUI 两种接口。

## 快速开始

### 安装

```bash
pip install sympy lark streamlit
```

### 启动 GUI

```bash
cd d:/pythonpro/Agent_Learning
streamlit run quantum/streamlit_app.py
```

### 启动 CLI

```bash
python -m quantum.cli "[Sx, Sy]"
python -m quantum.cli --interactive   # 交互模式
python -m quantum.cli --file expressions.txt  # 批量处理
```

### Python API

```python
from quantum import QuantumAlgebraSolver

solver = QuantumAlgebraSolver()
result = solver.solve("[Sx, Sy]")
print(result["pbw_xyz"])      # PBW 正规形式 (xyz)
print(result["pbw_zyx"])      # PBW 正规形式 (zyx)
print(result["symmetrized"])  # 对称化形式
print(result["latex"])        # LaTeX 输出
```

---

## 支持的算符

### 自旋算符 (SU(2) 代数，子系统 1)

| 输入 | 含义 | 说明 |
|------|------|------|
| `Sx`, `Sy`, `Sz` | 自旋-1/2 算符 | [S_i, S_j] = iħ ε_ijk S_k |
| `S+`, `S-` (或 `Sp`, `Sm`) | 升降算符 | S± = Sx ± i·Sy |
| `S^2`, `S2` | Casimir 算符 | S² = Sx² + Sy² + Sz² |

### 角动量算符 (SU(2) 代数，子系统 2)

| 输入 | 含义 |
|------|------|
| `Jx`, `Jy`, `Jz` | 角动量算符 |
| `J+`, `J-` (或 `Jp`, `Jm`) | 升降算符 |
| `J^2`, `J2` | Casimir 算符 J² |

> **重要：** S 算符和 J 算符属于不同子系统，默认对易：[S_i, J_j] = 0.

### 谐振子算符 (子系统 3)

| 输入 | 含义 | 关系 |
|------|------|------|
| `a` | 湮灭算符 | [a, a†] = 1 |
| `adag`, `a†` | 产生算符 |  |

### 常数

| 输入 | 含义 |
|------|------|
| `hbar`, `ħ` | 约化普朗克常数 (可对易符号) |
| `i` | 虚数单位 |
| `pi`, `π` | 圆周率 |

### 自定义参数

任何未被识别为量子算符的名称都将自动成为**可对易参数**（commutative symbol），可用于表达式中：

```
g, tau, theta, lambda, chi, omega, alpha, beta, gamma, ...
```

这些参数可以与算符相乘，且与所有算符对易。

---

## 语法规则

### 1. 基本运算

| 语法 | 含义 | 示例 |
|------|------|------|
| `A + B` | 加法 | `Sx + Sy` |
| `A - B` | 减法 | `Sx - Sy` |
| `A * B` | 乘法 (显式) | `Sx * Sy` |
| `A B` | 乘法 (隐式) | `i theta Sz` ≡ `i*theta*Sz` |
| `A / n` | 除常数 | `pi / 2` |
| `A ^ n` | 幂 | `Sx^2` ≡ `Sx*Sx` |
| `A @ B` | 张量积 | `Sx @ a` |
| `-A` | 取负 | `-Sx` |

> **隐式乘法规则：** 两个相邻的标识符之间会自动插入 `*`。如 `2 Sx` → `2*Sx`，`theta Sz` → `theta*Sz`。
>
> **注意：** 当除法与隐式乘法混用时，`pi/2 Jx` 会解析为 `pi/(2*Jx)`。请使用 `pi/2 * Jx` 或 `(pi/2) Jx` 来明确运算顺序。

### 2. 对易子 `[A, B]`

```
[A, B]
```

直接输入对易子语法，系统会自动展开为 `A*B - B*A` 并进行正规排序化简。

**示例：**
```
[Sx, Sy]           →  i*hbar*Sz
[a, adag]           →  1
[Sz, S+]            →  hbar*(Sx + i*Sy) = hbar*S+
[S+, S-]            →  2*hbar*Sz
[Sx^2, Sy^2]        →  深度化简的 4 项 PBW 形式
```

### 3. BCH 展开 `BCH(X=..., Y=..., order=N)`

Baker-Campbell-Hausdorff 公式：
$$\log(e^X e^Y) = X + Y + \frac{1}{2}[X,Y] + \frac{1}{12}[X,[X,Y]] - \frac{1}{12}[Y,[X,Y]] + \ldots$$

**语法：**
```
BCH(X=expr1, Y=expr2, order=N)   # 命名参数
BCH(expr1, expr2, N)              # 位置参数 (N 可选，默认 2)
```

**示例：**
```
BCH(X=Sx, Y=Sy, order=2)          →  Sx + Sy + i*hbar*Sz/2
BCH(X=Sx, Y=Sy, order=3)          →  含三阶项
BCH(Sx, Sy, 2)                     →  同上 (位置语法)
BCH(X=Sx, Y=Sy)                    →  默认 order=2
```

### 4. 指数共轭 `exp(A) * B * exp(-A)`

$$e^A B e^{-A} = B + [A,B] + \frac{1}{2!}[A,[A,B]] + \frac{1}{3!}[A,[A,[A,B]]] + \ldots$$

**语法：** 直接写 `exp(A) * B * exp(-A)`，系统自动识别此模式并应用 Hadamard 引理。

**示例：**
```
exp(i theta Sz) Sx exp(-i theta Sz)  →  Sx·cos(ħθ) - Sy·sin(ħθ) (截断展开)
exp(i pi/2 Sx) Sz^2 exp(-i pi/2 Sx) →  Sz² 经 π/2 旋转的结果
```

> **注意：** 对易子 `[A, B]` 需要 B 是非指数的多项式形式。如果 B 本身含 `exp(...)`，展开可能不充分。

### 5. 指数乘积模式（v0.2 新增）

当使用 `mode='exponential'` 时，系统会尝试将指数乘积组合为单个指数：
```
exp(A) * exp(B) * exp(C) → exp(BCH(BCH(A,B), C))
```

**示例 (API)：**
```python
solver.solve('exp(i g Sz Jy tau) exp(i g Sz Jz tau)', mode='exponential')
```

> **限制：** 多个指数因子（≥4）的 BCH 组合会产生非常长的表达式。建议仅用于 2-3 个指数因子。

---

## 输出格式

### 结构化返回字典

每次 `solve()` 返回一个字典，包含以下键：

| 键 | 含义 |
|----|------|
| `input` | 原始输入字符串 |
| `raw` | 展开后、正规排序前的原始形式 |
| `pbw_xyz` | PBW 正规形式（Sx < Sy < Sz < Jx < Jy < Jz < a < adag） |
| `pbw_zyx` | PBW 正规形式（Sz < Sy < Sx < Jz < Jy < Jx < a < adag） |
| `intermediate` | 中间对易子形式（系数未完全合并） |
| `symmetrized` | 对称化展示形式（识别 AB+BA → {A,B} 等模式） |
| `latex` | LaTeX 输出（ħ 渲染为 `\hbar`，Sx 渲染为 `S_x`） |
| `error` | 如有解析错误则包含错误信息 |

### Streamlit 界面中的标签页

| 标签 | 对应键 |
|------|--------|
| PBW (xyz) | `pbw_xyz` |
| PBW (zyx) | `pbw_zyx` |
| Symmetrized | `symmetrized` |
| Intermediate | `intermediate` |
| Raw | `raw` |
| LaTeX | `latex` |

---

## 化简模式

### 多项式模式 (Polynomial，默认)

将所有表达式展开为 PBW 正规排序多项式。适合需要得到显式算符乘积形式的场景。

### 指数模式 (Exponential)

尝试保持 `exp(...)` 形式，对指数乘积使用 BCH 组合。适合处理含旋转算符 `exp(-iθJ)` 等问题。

**Streamlit:** 在侧边栏的 "化简模式" 中选择。
**API:** `solver.solve(expr, mode='exponential')`

---

## 完整测试案例

### 案例 1: U(4τ) 基础对易子

$$
[g S_z J_y, g S_z J_z] = i g^2 \hbar S_z^2 J_x
$$

**输入：** `[g Sz Jy, g Sz Jz]`
**输出 PBW (xyz)：** `I*g**2*hbar*Sz**2*Jx`

验证 S 和 J 分属不同子系统，Sz 与 J 对易：
**输入：** `Sz^2 [Jy, Jz]`
**输出：** `I*hbar*Sz**2*Jx`（相等 ✓）

### 案例 2: U(8τ) Sx 共轭

旋转算符：$e^{-i\frac{\pi}{2}S_x} (e^{i g^2 S_z^2 J_x \tau^2}) e^{i\frac{\pi}{2}S_x} = e^{i g^2 S_y^2 J_x \tau^2}$

**基础对易子：** `[Sx, Sz^2] = -ħ²Sx - 2iħ·Sy·Sz`

### 案例 3: U(3τ) χ 交叉项

**对易子：**
```
[Jz^2, Jy] = ħ²Jy - 2iħ·Jx·Jz
[Jz^2, Jx] = ħ²Jx + 2iħ·Jy·Jz
```

**扩展形式：**
```
exp(-i*chi*Jz^2*tau) * exp(-i*pi/2*Jy) * exp(-i*chi*Jz^2*tau) * exp(i*pi/2*Jy)
```

### 案例 4 & 5: 三体对易子

$$
[S_x S_y S_z, S_z S_y S_x] = -4ħ^4 S_x^2 + 4ħ^4 S_z^2 + 4ħ^2 S_x^2 S_y^2 - 4ħ^2 S_y^2 S_z^2
$$

---

## 已知限制

1. **指数模式复杂度：** 4 个以上指数因子的 BCH 组合会产生极大的中间表达式。建议将复杂推导分解为多步计算。

2. **隐式乘法与除法：** `pi/2 Jx` 解析为 `pi/(2*Jx)`，而非 `(pi/2)*Jx`。请使用显式 `*` 或括号：`pi/2 * Jx` 或 `(pi/2) Jx`。

3. **指数内的多项式共轭：** `exp(A) * (多项式 B) * exp(-A)` 可以正确处理。但如果 B 本身包含 `exp(...)`，Hadamard 展开不适用。

4. **高阶 BCH：** 系统内置 BCH 公式至 6 阶。对于更高阶项，可使用 `bch_expand` API 迭代计算。

5. **Symmetrized 视图：** 启发式对称化仅在展示层生效，不改变内部正规形式。目前支持 AB+BA → {A,B} 模式检测。

---

## Python API 参考

### QuantumAlgebraSolver

```python
solver = QuantumAlgebraSolver(hbar_symbol='hbar')

# 核心方法
solver.solve(input_str, target_order='xyz', mode='polynomial')  # 字符串求解
solver.parse(input_str)         # 仅解析
solver.normal_order(expr, order='xyz')  # 正规排序
solver.commutator(a, b)         # 计算 [A, B]
solver.bch_expand(x, y, order)  # BCH 展开
solver.exp_conjugate(a, b, order)  # 指数共轭
```

### 底层 API

```python
from quantum import normal_order, expand_commutator, bch_expand
from quantum.algebra import AlgebraRegistry, build_default_algebra

# 自定义代数
reg = AlgebraRegistry()
reg.add_rule('X', 'Y', expression)  # [X, Y] = expression
```

---

## 运行测试

```bash
# 使用 conda 环境
PYTHONNOUSERSITE=1 E:/mamba/envs/manimce/python -m pytest quantum/tests/ -v
```

当前状态：**56 个测试全部通过** ✓

- `test_commutator.py` — 22 个测试（基本对易子、Jacobi 恒等式、子系统对易、结构化输出）
- `test_normal_order.py` — 8 个测试（PBW 排序、幂等性、深度化简）
- `test_bch.py` — 8 个测试（BCH 各阶、指数共轭）
- `test_parser.py` — 16 个测试（预处理、解析、特殊算符）
- `test_tensor.py` — 6 个测试（张量积、自定义代数）
