# mortonbox

## 题面（可直接粘贴）

按矩形取图元是常态：要在 Morton 序上把矩形拆成若干连续区间再做二分。构造参数 bits 取 1 到 16 的整数，否则抛 ValueError。encode(x, y) 返回交错编码，坐标须落在 [0, 2**bits)；box_query(items, x0, y0, x1, y1) 返回矩形内 tag 升序列表；intervals(x0, y0, x1, y1) 返回分解出的区间数；sort_keys(items) 返回按码升序的 (key, tag)。边界：坐标越界或为负、坐标为布尔、bits 越界、矩形反序、空序列，都要给出确定行为；其中前四类抛 ValueError，空序列返回空列表。硬性能：十万图元编码排序加一次矩形查询总耗时不超过 300 毫秒；朴素做法每次全表扫描，必然超时。结构性要求：必须维护「排序后的码数组 + 二分定位」，查询只在分解出的区间内二分取值。领域约束：box_query 结果必须与逐条坐标判断完全一致，且 intervals 不得超过 4 乘 bits。 工作目录为仓库内的 mortonbox/。 验收：cd mortonbox && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd mortonbox && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
