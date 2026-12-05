# tilecull

## 题面（可直接粘贴）

整屏剔除太粗，按分块剔除又太碎；要建层级包围盒，自顶向下早退。构造参数 leaf 为正整数最细层块数，否则抛 ValueError。build(boxes) 用叶块包围盒建树，boxes 是 (x0, y0, x1, y1) 且 x0<x1、y0<y1；cull(frustum) 返回可见叶块下标升序列表，frustum 是 (x0, y0, x1, y1)；visited() 返回本次访问的节点数；depth() 返回树深。边界：boxes 长度不是 leaf 的幂次、盒反序或退化、frustum 反序、空 boxes，都要给出确定行为；其中前三者抛 ValueError，空 boxes 返回空列表。硬性能：六万四千叶块上建树并剔除一次总耗时不超过 300 毫秒；朴素做法逐叶判断全部叶块，必然超时。结构性要求：必须维护「层级包围盒树」，剔除时在父节点整块不可见即早退，不得逐叶扫描。 工作目录为仓库内的 tilecull/。 验收：cd tilecull && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd tilecull && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
