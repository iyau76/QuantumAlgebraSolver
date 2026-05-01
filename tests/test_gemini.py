"""基准测试脚本：暴露当前系统的化简与展开短板"""

import sys
import os

# 确保能导入 quantum 模块 (假设脚本在项目根目录运行)
sys.path.insert(0, os.path.abspath('.'))

from quantum.core import QuantumAlgebraSolver

def run_tests():
    solver = QuantumAlgebraSolver()
    
    test_cases = [
        {
            "name": "1. 痛点：高阶同子系统对易子 (丢失了自然的对称和)",
            "expr": "[Sx^2, Sy^2]",
            "expected_intermediate": "包含类似 Sx*Sy*Sz 的对称组合形式",
        },
        {
            "name": "2. 简单莱布尼茨展开测试",
            "expr": "[Sx, Sy*Sz]",
            "expected_intermediate": "i*hbar*(Sz^2 - Sy^2) 或 i*hbar*Sz*Sz - i*hbar*Sy*Sy",
        },
        {
            "name": "3. 跨子系统对易子 (必须严格等于0)",
            "expr": "[Sx^2, Jx^2]",
            "expected_intermediate": "0",
        },
        {
            "name": "4. 多体对易子展开",
            "expr": "[Sx*Sy*Sz, Sz*Sy*Sx]",
            "expected_intermediate": "尚未完全化简为PBW，但保留块结构的表达式",
        },
        {
            "name": "5. 现有的 Symmetrized 是否能识别反交换子",
            "expr": "Sx*Sy*Sz + Sz*Sy*Sx",
            "expected_intermediate": "{Sx*Sy, Sz} 或者类似形式 (当前取决于化简算法)",
        }
    ]

    print("="*60)
    print(" 量子代数系统：结构化简基准测试 ".center(60))
    print("="*60 + "\n")

    for case in test_cases:
        print(f"▶ 测试用例: {case['name']}")
        print(f"  输入表达式 : {case['expr']}")
        print(f"  期望中间态 : {case['expected_intermediate']}")
        
        result = solver.solve(case['expr'])
        
        if 'error' in result:
            print(f"  [!] 解析出错: {result['error']}\n")
            continue
            
        print(f"  [Raw]          : {result.get('raw')}")
        print(f"  [Intermediate] : {result.get('intermediate')}")
        print(f"  [Symmetrized]  : {result.get('symmetrized')}")
        print(f"  [PBW (xyz)]    : {result.get('pbw_xyz')}")
        print("-" * 60)

if __name__ == "__main__":
    run_tests()