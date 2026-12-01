# ComfyUI-LiteNodes

轻量、实用、零额外依赖的 ComfyUI 自定义节点合集（持续更新）。  
A collection of lightweight, practical, zero-dependency custom nodes for ComfyUI.

---

## 安装 / Installation

进入 ComfyUI 的 `custom_nodes` 目录并克隆本仓库，然后重启 ComfyUI：

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Boccp/ComfyUI-LiteNodes.git
```

无需安装任何额外 Python 依赖。

---

## 节点列表 / Nodes

### 1. `K采样器 (双阶段)` (`DualStageKSampler`)
* **分类 / Category**: `model/sampling`
* **简介**：基于 ComfyUI 原生 `KSampler` 扩展的轻量双阶段采样器，保留原生采样体验与实时预览，支持在指定步数无缝切换模型与正/负提示词。
* **典型用法（例如 LoRA 分段控制）**：
  * 设总步数 `steps = 6`，`stage2_start_step = 4`
  * 第一阶段 `model` 接入加载了 LoRA 的模型（执行第 `0 → 4` 步，保留对应步数剩余噪声）
  * 第二阶段 `model_stage2` 接入未加载 LoRA 或降低了 LoRA 权重的模型（无缝衔接执行第 `4 → 6` 步，不再重复加噪）
  * `model_stage2`、`positive_stage2`、`negative_stage2` 均为可选输入，未连接时自动沿用第一阶段对应输入。

---

## 目录结构（便于扩展新节点）

```text
ComfyUI-LiteNodes/
├── __init__.py                 # 汇总并注册所有节点
├── nodes/
│   ├── __init__.py
│   └── dual_stage_ksampler.py  # 双阶段 K采样器
├── LICENSE
└── README.md
```

后续新增节点只需在 `nodes/` 目录下新建 `.py` 文件，并在根目录 `__init__.py` 中导入合并 `NODE_CLASS_MAPPINGS` 与 `NODE_DISPLAY_NAME_MAPPINGS` 即可。

---

## License

[MIT](LICENSE)
