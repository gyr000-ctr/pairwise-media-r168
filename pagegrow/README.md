# pagegrow

## 题面（可直接粘贴）

缓冲扩容不能只追加：释放出来的空槽必须能复用，否则页数只涨不落。构造参数 page 为正整数每页槽数，否则抛 ValueError。alloc(n) 预留下 n 槽返回首槽号；free(slot) 释放该槽返回是否成功；pages() 返回当前页数；slot_page(i) 返回槽所在页；compact() 返回搬移的槽数。边界：n 非正、n 超过上限、槽号越界、重复 free、对空缓冲 compact，都要给出确定行为；其中前两类抛 ValueError，越界抛 IndexError，重复 free 返回 False。硬性能：一百万次 alloc 与 free 交替执行总耗时不超过 300 毫秒；朴素做法每次整块拷贝，必然超时。结构性要求：必须维护「页号→槽区间」页表 + 「空槽自由表」两张结构，分配先查自由表。领域约束：只要自由表里有足够连续槽，pages() 就不得增长。 工作目录为仓库内的 pagegrow/。 验收：cd pagegrow && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd pagegrow && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
