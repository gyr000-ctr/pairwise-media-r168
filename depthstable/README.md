# depthstable

## 题面（可直接粘贴）

深度桶满了要有溢出桶兜底，且同深度必须保持提交顺序。构造参数 buckets 为正整数深度桶数，cap 为正整数每桶容量，否则抛 ValueError。add(name, depth) 登记返回桶号，depth 必须有限；order() 返回由远及近且同桶按提交序；overflowed() 返回落入溢出桶的图元数；bucket_count(i) 返回第 i 桶（含溢出）图元数。边界：name 重复、depth 为 NaN 或无穷、桶号越界、空登记后调 order，都要给出确定行为；其中前两类抛 ValueError，空登记返回空列表。硬性能：十万图元登记后取一次 order 总耗时不超过 250 毫秒；朴素做法全量比较排序，必然超时。结构性要求：必须维护「深度桶数组 + 溢出桶链表」两张结构，order 只做桶级拼接。领域约束：单桶容量 cap 满后新图元进溢出桶，溢出桶仍按深度插入到对应位置。 工作目录为仓库内的 depthstable/。 验收：cd depthstable && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd depthstable && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
