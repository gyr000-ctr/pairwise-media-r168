"""按矩形取图元是常态：要在 Morton 序上把矩形拆成若干连续区间再做二分。构造参数 bits 取 1 到 16 的整数，否则抛 ValueError。encode(x, y) 返回交错编码，坐标须落在 [0, 2**bits)；box_query(items, x0, y0, x1, y1) 返回矩形内 tag 升序列表；intervals(x0, y0, x1, y1) 返回分解出的区间数；sort_keys(items) 返回按码升序的 (key, tag)。边界：坐标越界或为负、坐标为布尔、bits 越界、矩形反序、空序列，都要给出确定行为；其中前四类抛 ValueError，空序列返回空列表。硬性能：十万图元编码排序加一次矩形查询总耗时不超过 300 毫秒；朴素做法每次全表扫描，必然超时。结构性要求：必须维护「排序后的码数组 + 二分定位」，查询只在分解出的区间内二分取值。领域约束：box_query 结果必须与逐条坐标判断完全一致，且 intervals 不得超过 4 乘 bits。"""


class MortonBox:
    """按矩形取图元是常态：要在 Morton 序上把矩形拆成若干连续区间再做二分。构造参数 bits 取 1 到 16 的整数，否则抛 ValueError。encode(x, y) 返回交错编码，坐标须落在 [0, 2**bits)；box_query(items, x0, y0, x1, y1) 返回矩形内 tag 升序列表；intervals(x0, y0, x1, y1) 返回分解出的区间数；sort_keys(items) 返回按码升序的 (key, tag)。边界：坐标越界或为负、坐标为布尔、bits 越界、矩形反序、空序列，都要给出确定行为；其中前四类抛 ValueError，空序列返回空列表。硬性能：十万图元编码排序加一次矩形查询总耗时不超过 300 毫秒；朴素做法每次全表扫描，必然超时。结构性要求：必须维护「排序后的码数组 + 二分定位」，查询只在分解出的区间内二分取值。领域约束：box_query 结果必须与逐条坐标判断完全一致，且 intervals 不得超过 4 乘 bits。"""

    def __init__(self, bits):
        """构造"""
        raise NotImplementedError

    def encode(self, x, y):
        """编码"""
        raise NotImplementedError

    def box_query(self, items, x0, y0, x1, y1):
        """矩形查询"""
        raise NotImplementedError

    def intervals(self, x0, y0, x1, y1):
        """区间数"""
        raise NotImplementedError

    def sort_keys(self, items):
        """排序"""
        raise NotImplementedError
