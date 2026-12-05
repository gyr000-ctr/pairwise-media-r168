"""深度桶满了要有溢出桶兜底，且同深度必须保持提交顺序。构造参数 buckets 为正整数深度桶数，cap 为正整数每桶容量，否则抛 ValueError。add(name, depth) 登记返回桶号，depth 必须有限；order() 返回由远及近且同桶按提交序；overflowed() 返回落入溢出桶的图元数；bucket_count(i) 返回第 i 桶"""


class DepthStable:
    """深度桶满了要有溢出桶兜底，且同深度必须保持提交顺序。构造参数 buckets 为正整数深度桶数，cap 为正整数每桶容量，否则抛 ValueError。add(name, depth) 登记返回桶号，depth 必须有限；order() 返回由远及近且同桶按提交序；overflowed() 返回落入溢出桶的图元数；bucket_count(i) 返回第 i 桶"""

    def __init__(self, buckets, cap):
        """构造"""
        raise NotImplementedError

    def add(self, name, depth):
        """登记"""
        raise NotImplementedError

    def order(self):
        """顺序"""
        raise NotImplementedError

    def overflowed(self):
        """溢出数"""
        raise NotImplementedError

    def bucket_count(self, i):
        """桶计数"""
        raise NotImplementedError

