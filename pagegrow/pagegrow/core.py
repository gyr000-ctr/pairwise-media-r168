"""缓冲扩容不能只追加：释放出来的空槽必须能复用，否则页数只涨不落。构造参数 page 为正整数每页槽数，否则抛 ValueError。alloc(n) 预留下 n 槽返回首槽号；free(slot) 释放该槽返回是否成功；pages() 返回当前页数；slot_page(i) 返回槽所在页；compact() 返回搬移的槽数。边界：n 非正、n 超过上限、槽号越界、重复 free、对空缓冲 compact，都要给出确定行为；其中前两类抛 ValueError，越界抛 IndexError，重复 free 返回 False。硬性能：一百万次 alloc 与 free 交替执行总耗时不超过 300 毫秒；朴素做法每次整块拷贝，必然超时。结构性要求：必须维护「页号→槽区间」页表 + 「空槽自由表」两张结构，分配先查自由表。领域约束：只要自由表里有足够连续槽，pages() 就不得增长。"""


class PageGrow:
    """缓冲扩容不能只追加：释放出来的空槽必须能复用，否则页数只涨不落。构造参数 page 为正整数每页槽数，否则抛 ValueError。alloc(n) 预留下 n 槽返回首槽号；free(slot) 释放该槽返回是否成功；pages() 返回当前页数；slot_page(i) 返回槽所在页；compact() 返回搬移的槽数。边界：n 非正、n 超过上限、槽号越界、重复 free、对空缓冲 compact，都要给出确定行为；其中前两类抛 ValueError，越界抛 IndexError，重复 free 返回 False。硬性能：一百万次 alloc 与 free 交替执行总耗时不超过 300 毫秒；朴素做法每次整块拷贝，必然超时。结构性要求：必须维护「页号→槽区间」页表 + 「空槽自由表」两张结构，分配先查自由表。领域约束：只要自由表里有足够连续槽，pages() 就不得增长。"""

    def __init__(self, page):
        """构造"""
        raise NotImplementedError

    def alloc(self, n):
        """分配"""
        raise NotImplementedError

    def free(self, slot):
        """释放"""
        raise NotImplementedError

    def pages(self):
        """页数"""
        raise NotImplementedError

    def slot_page(self, i):
        """槽所在页"""
        raise NotImplementedError

    def compact(self):
        """整理"""
        raise NotImplementedError

