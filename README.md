# 张北一中 · 盛夏校园实景重建

当前轮次为 [v3.0 西门至钟楼](rounds/v3.0/README.md)。已完成的实景重建基线是 [v2.3](rounds/v2.3/)。原始影像、训练输出和大模型保存在项目云盘，仓库只收录可公开的工程代码及说明。

## 按轮次查找

| 目录 | 来源提交 | 内容 |
| --- | --- | --- |
| [legacy](legacy/README.md) | afa1646 | 旧版几何建模、Blender 脚本、材质、贴图、效果图和网页原型。旧说明里的根目录按 legacy/ 理解 |
| [rounds/v2.0](rounds/v2.0/) | afa1646 | v2 原始重建脚本、笔记本及[旧交接约定](rounds/v2.0/COLLAB_GPT_HANDOFF.md) |
| [rounds/v2.1](rounds/v2.1/) | ed9f3b8 | 遮罩、深度过滤与质量评估 |
| [rounds/v2.2](rounds/v2.2/) | 10dd2ac | 分航段匹配和覆盖率检查 |
| [rounds/v2.3](rounds/v2.3/) | 3948ce8 | 分批断点、运行日志、Python 3.13 的 Poisson 路线 |
| [rounds/v3.0](rounds/v3.0/) | 本轮 | 离线校正与中轴线样板区，尚未完成精修 |

## 工作方式

每轮建立新的 rounds/v主版本.次版本/ 目录。先写 README.md，说明来源、输入、变更、输出与验收情况。需要复用的脚本复制到新轮次再改，历史轮次保留。旧工程的构建命令从 legacy/ 执行。旧 Release 和模型分支保持独立。

从仓库根目录验证 v2.3，需安装 Python、NumPy 和 PyTorch。

```bash
cd rounds/v2.3
python scripts/build_colab_notebook.py
python -m unittest discover -s tests
```

[固定提交的 v2.3 笔记本](https://colab.research.google.com/github/hysquib/3dschool/blob/3948ce8e03aade967961218490252bcef1d94bfd/notebooks/zhangbei_3dgs_colab.ipynb) 用于复现。现有结果可直接用于下一轮，不必重新训练。
