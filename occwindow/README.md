# occwindow

## 题面（可直接粘贴）

回读延迟会抖动，结果可能落在比预期更晚的帧上，池子必须按窗口而不是固定帧收结果。构造参数 slots 为正整数槽数，ttl 为正整数存活帧，jitter 为非负整数抖动帧，否则抛 ValueError。issue(frame) 排入返回槽号，满返回 -1；collect(frame, slot, visible) 回填返回是否成功；read(slot) 返回 (frame, visible) 或 None；expire(frame) 返回丢弃数；late() 返回超出窗口被丢的结果数。边界：frame 倒退、槽号越界、visible 非布尔、ttl 为 0、jitter 为负、读未回填槽，都要给出确定行为；其中前四类抛 ValueError，未回填返回 None。硬性能：十万次 issue 与 expire 交替执行总耗时不超过 200 毫秒；朴素做法每次扫描全部槽，必然超时。结构性要求：必须维护「按帧环形队列 + 窗口边界」两张结构，expire 只推进队头。领域约束：只有当 frame 落在 [issue_frame, issue_frame+ttl+jitter] 内才允许回填，超窗计入 late()。 工作目录为仓库内的 occwindow/。 验收：cd occwindow && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd occwindow && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
