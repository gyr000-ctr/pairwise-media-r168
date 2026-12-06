"""Morton（Z 序）矩形区间查询。

核心思路：把二维整数网格上的矩形 ``[x0, x1] × [y0, y1]`` 在 Morton
交错码序上分解成若干个**连续码区间**（区间数不超过 ``4 * bits``）；
查询时维护「按 Morton 码升序排列的码数组」，对每个分解区间用
``bisect`` 定位到排序数组中的切片，只在这些切片内取值，再用逐条
坐标谓词过滤，因此结果与直接逐条坐标判断完全一致。

编码约定：``bits`` 位坐标中，``x`` 的第 ``i`` 位落在码的第 ``2i`` 位
（偶数位），``y`` 的第 ``i`` 位落在码的第 ``2i+1`` 位（奇数位）。
仅使用 Python 标准库（``bisect``）。
"""

from bisect import bisect_left

# 字节打散表：_SPREAD8[v] 把 8 位整数 v 的第 i 位搬到结果的第 2i 位，
# 得到一个 16 位的「交错半成品」。建表只做一次，避免热路径上逐位循环。
_SPREAD8 = [0] * 256
for _value in range(256):
    _spread = 0
    for _i in range(8):
        if _value & (1 << _i):
            _spread |= 1 << (2 * _i)
    _SPREAD8[_value] = _spread


def _spread16(value):
    """把不超过 16 位的整数各位打散到偶数码位（bit i -> bit 2i）。"""
    return _SPREAD8[value & 0xFF] | (_SPREAD8[value >> 8] << 16)


class MortonBox:
    """bits 位 Morton 编码的矩形取图元器。

    参数 ``bits`` 必须是 ``1..16`` 的严格整数（布尔不算整数），否则
    抛 ``ValueError``。坐标为 ``[0, 2**bits)`` 内的严格整数（布尔、
    浮点、越界、负数均抛 ``ValueError``）；矩形允许退化（``x0 == x1``
    或 ``y0 == y1``），但不允许反序（``x0 > x1`` 或 ``y0 > y1``）。
    """

    def __init__(self, bits):
        if isinstance(bits, bool) or not isinstance(bits, int) or not (1 <= bits <= 16):
            raise ValueError(
                f"bits 必须是 1 到 16 之间的整数，收到: {bits!r}"
            )
        self.bits = bits
        self._grid = 1 << bits          # 每一维的坐标取值数：2**bits
        self._bound = 4 * bits          # 分解区间数的硬上界

    # ------------------------------------------------------------------
    # 校验
    # ------------------------------------------------------------------
    def _check_coord(self, value, name):
        """校验单个坐标：严格非布尔整数且落在 ``[0, 2**bits)``。"""
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"{name} 必须是整数坐标，收到类型 {type(value).__name__}: {value!r}"
            )
        if value < 0 or value >= self._grid:
            raise ValueError(
                f"{name}={value!r} 越界：坐标须落在 [0, {self._grid}) "
                f"（即 [0, 2**{self.bits})）内"
            )
        return value

    def _check_rect(self, x0, y0, x1, y1):
        """校验矩形四坐标并拒绝反序；退化（相等）合法。"""
        self._check_coord(x0, "x0")
        self._check_coord(y0, "y0")
        self._check_coord(x1, "x1")
        self._check_coord(y1, "y1")
        if x0 > x1 or y0 > y1:
            raise ValueError(
                "矩形反序：必须满足 x0 <= x1 且 y0 <= y1，"
                f"收到 (x0={x0!r}, y0={y0!r}, x1={x1!r}, y1={y1!r})"
            )
        return x0, y0, x1, y1

    # ------------------------------------------------------------------
    # 编码
    # ------------------------------------------------------------------
    def encode(self, x, y):
        """返回 ``(x, y)`` 的交错 Morton 码（非负 int）。

        坐标须为 ``[0, 2**bits)`` 内的严格整数；布尔、非整数、越界或
        为负一律抛 ``ValueError``。``(0, 0)`` 的码为 ``0``。
        """
        self._check_coord(x, "x")
        self._check_coord(y, "y")
        # x 打散到偶数位，y 打散后左移一位到奇数位；两者位域互不重叠。
        return _spread16(x) | (_spread16(y) << 1)

    # ------------------------------------------------------------------
    # 矩形 -> Morton 连续区间分解
    # ------------------------------------------------------------------
    def _quadtree_blocks(self, rx0, ry0, rx1, ry1, k, ox, oy, base, out, cap):
        """递归收集「完全包含在矩形内」的对齐 Morton 方块区间。

        当前节点是边长 ``2**k``、原点 ``(ox, oy)``（对 ``2**k`` 对齐）
        的正方形，其全部点的 Morton 码恰好构成连续区间
        ``[base, base + 2**(2k))``，其中 ``base == encode(ox, oy)``
        （原点低 k 位为 0，交错码低 2k 位也为 0）。

        矩形 here 用半开整数区间 ``[rx0, rx1) × [ry0, ry1)`` 表示
        （闭区间输入的 ``x1`` 已加一）。结果按 Morton 码升序追加，
        各区间互不相交。

        ``cap`` 是收集上限：一旦 ``len(out) >= cap`` 立即停止并返回
        ``False``（调用方据此改走保底覆盖）；正常遍历完返回 ``True``。
        """
        side = 1 << k
        nx1 = ox + side
        ny1 = oy + side

        # 节点正方形与矩形的交集（半开）。
        ix0 = ox if ox > rx0 else rx0
        ix1 = nx1 if nx1 < rx1 else rx1
        iy0 = oy if oy > ry0 else ry0
        iy1 = ny1 if ny1 < ry1 else ry1
        if ix0 >= ix1 or iy0 >= iy1:
            return True  # 不相交，整枝剪掉

        # 节点方块被矩形完全覆盖：整块对应一个精确的连续码区间。
        if rx0 <= ox and nx1 <= rx1 and ry0 <= oy and ny1 <= ry1:
            out.append((base, base + (1 << (2 * k))))
            return len(out) < cap

        if k == 0:
            # 边长 1 的点节点且相交，必然已被上面的包含测试命中；
            # 保留此分支作为确定性兜底。
            out.append((base, base + 1))
            return len(out) < cap

        half = side >> 1
        # x 的第 k-1 坐标位对应码位 2*(k-1)；y 对应码位 2*(k-1)+1。
        bit_x = 1 << (2 * k - 2)
        bit_y = 1 << (2 * k - 1)

        # 四个子节点按码值从小到大递归（先 x 低位半、再 y 低位半）；
        # 任一子树触发上限即向上传播停止信号。
        if not self._quadtree_blocks(
            rx0, ry0, rx1, ry1, k - 1, ox, oy, base, out, cap
        ):
            return False
        if not self._quadtree_blocks(
            rx0, ry0, rx1, ry1, k - 1, ox + half, oy, base | bit_x, out, cap
        ):
            return False
        if not self._quadtree_blocks(
            rx0, ry0, rx1, ry1, k - 1, ox, oy + half, base | bit_y, out, cap
        ):
            return False
        return self._quadtree_blocks(
            rx0, ry0, rx1, ry1, k - 1,
            ox + half, oy + half, base | bit_x | bit_y, out, cap
        )

    def _bounded_cover(self, rx0, ry0, rx1, ry1):
        """精确方块数超界时的保底覆盖：固定深度对齐网格区间。

        在第 ``d`` 层四叉树（块边长 ``s = 2**(bits-d)``）上，与矩形
        相交的网格块数为 ``cx * cy``（两个方向的相交块数之积）。
        选择满足 ``cx*cy <= 4*bits`` 的最深层 ``d``，为每个相交块
        发出其完整码区间。这些区间是矩形码集的**超集**（可能包含
        矩形外的码），调用方会再做逐坐标过滤，因此结果仍然精确；
        区间数由选择条件硬保证不超过 ``4*bits``。
        """
        b = self.bits
        limit = self._bound
        chosen_d = 0
        chosen_s = 1 << b
        for d in range(b, -1, -1):
            s = 1 << (b - d)
            cx = (rx1 - 1) // s - rx0 // s + 1
            cy = (ry1 - 1) // s - ry0 // s + 1
            if cx * cy <= limit:
                chosen_d, chosen_s = d, s
                break

        k = b - chosen_d
        span = 1 << (2 * k)
        ix_first = rx0 // chosen_s
        ix_last = (rx1 - 1) // chosen_s
        iy_first = ry0 // chosen_s
        iy_last = (ry1 - 1) // chosen_s

        intervals = []
        for iy in range(iy_first, iy_last + 1):
            oy = iy * chosen_s
            base_y = _spread16(oy) << 1
            for ix in range(ix_first, ix_last + 1):
                ox = ix * chosen_s
                base = _spread16(ox) | base_y
                intervals.append((base, base + span))
        intervals.sort()  # 按码下界排序，保证区间序列有序
        return intervals

    def _decompose(self, x0, y0, x1, y1):
        """返回覆盖矩形内全部坐标点之码的连续区间列表 ``[(lo, hi), ...]``。

        每个区间都是 ``[lo, hi)`` 的整数码范围，区间互不相交且按
        ``lo`` 升序；区间总数恒满足 ``len <= 4 * bits``。
        """
        # 闭区间坐标 -> 半开整数区间。
        rx0, ry0 = x0, y0
        rx1, ry1 = x1 + 1, y1 + 1

        # 精确方块数一旦可能超过上界（收集到 bound+1 即停），就改走
        # 有硬上界的固定深度覆盖，避免窄长条产生指数级区间。
        exact = []
        completed = self._quadtree_blocks(
            rx0, ry0, rx1, ry1, self.bits, 0, 0, 0, exact, self._bound + 1
        )
        if completed and len(exact) <= self._bound:
            return exact
        return self._bounded_cover(rx0, ry0, rx1, ry1)

    def intervals(self, x0, y0, x1, y1):
        """返回矩形分解出的 Morton 连续区间数（int，且 ``<= 4*bits``）。"""
        self._check_rect(x0, y0, x1, y1)
        return len(self._decompose(x0, y0, x1, y1))

    # ------------------------------------------------------------------
    # 排序与查询
    # ------------------------------------------------------------------
    def sort_keys(self, items):
        """把 ``(x, y, tag)`` 图元序列编码并按 Morton 码升序排列。

        返回 ``[(key, tag), ...]``；码相同时保持输入相对顺序（稳定
        排序）。空序列返回 ``[]``。
        """
        pairs = [(self.encode(x, y), tag) for x, y, tag in items]
        pairs.sort(key=lambda pair: pair[0])
        return pairs

    def box_query(self, items, x0, y0, x1, y1):
        """返回矩形 ``[x0, x1] × [y0, y1]`` 内图元的 tag 升序列表。

        实现结构：先构造按 Morton 码升序的码数组（并行保留坐标与
        tag）；把矩形分解为若干连续码区间后，**只在每个区间内用
        ``bisect`` 二分定位切片**，再对切片中的图元做严格的逐条坐标
        判断。因此结果与朴素的逐条坐标扫描完全一致，且不会全表扫描。
        空序列返回 ``[]``。
        """
        self._check_rect(x0, y0, x1, y1)

        # 排序后的码数组 + 并行坐标/tag 数组（结构核心）。
        entries = []
        for item in items:
            x, y, tag = item
            entries.append((self.encode(x, y), x, y, tag))
        entries.sort(key=lambda entry: entry[0])
        codes = [entry[0] for entry in entries]

        matched_tags = []
        for lo, hi in self._decompose(x0, y0, x1, y1):
            left = bisect_left(codes, lo)
            right = bisect_left(codes, hi)
            # 仅遍历二分定位出的区间切片，而非整个码数组。
            for index in range(left, right):
                _, x, y, tag = entries[index]
                if x0 <= x <= x1 and y0 <= y <= y1:
                    matched_tags.append(tag)

        matched_tags.sort()
        return matched_tags
