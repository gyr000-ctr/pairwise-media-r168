"""Morton（Z 序）矩形区间查询。

把二维整数网格上的闭矩形 ``[x0, x1] × [y0, y1]`` 分解为 Morton 交错
码序上的若干个**连续码区间**（区间数硬上界 ``4 * bits``），查询时维护
「按 Morton 码升序排列的码数组」，对每个分解区间只用 :func:`bisect`
定位出对应的数组切片，再对切片内图元做逐条坐标谓词过滤。因此：

* 查询只在分解出的区间内二分取值，不做全表扫描；
* 即使分解区间是矩形码集的超集（保底覆盖），最终逐坐标过滤也保证
  ``box_query`` 与朴素逐条坐标判断结果完全一致；
* 仅依赖 Python 标准库（:mod:`bisect`）。

编码约定（``bits`` 位坐标，取值 ``[0, 2**bits)``）：

* ``x`` 的第 ``i`` 位 -> 码的第 ``2i`` 位（偶数位）；
* ``y`` 的第 ``i`` 位 -> 码的第 ``2i + 1`` 位（奇数位）。

``bits`` 与所有坐标都必须是严格整数（``bool`` 是 ``int`` 子类，显式
拒绝），否则抛 :class:`ValueError`。
"""

from bisect import bisect_left

# 字节打散表：_SPREAD8[v] 把 8 位整数 v 的第 i 位搬到结果的第 2i 位，
# 预先算好 256 项，热路径上用两次查表代替逐位循环。
_SPREAD8 = [0] * 256
for _value in range(256):
    _spread = 0
    for _i in range(8):
        if _value & (1 << _i):
            _spread |= 1 << (2 * _i)
    _SPREAD8[_value] = _spread


def _spread16(value):
    """把至多 16 位的整数各位打散到偶数码位（坐标 bit i -> 码 bit 2i）。"""
    return _SPREAD8[value & 0xFF] | (_SPREAD8[value >> 8] << 16)


class MortonBox:
    """``bits`` 位 Morton 编码的矩形取图元器。

    参数
    ----
    bits: int
        坐标位数，必须是 ``1..16`` 的严格整数（布尔不算），否则
        抛 :class:`ValueError`。
    """

    def __init__(self, bits):
        if isinstance(bits, bool) or not isinstance(bits, int) or not (1 <= bits <= 16):
            raise ValueError(
                "bits 必须是 1 到 16 之间的整数，收到: %r" % (bits,)
            )
        self.bits = bits
        self._grid = 1 << bits          # 每一维坐标取值个数：2**bits
        self._interval_limit = 4 * bits  # 分解区间数的硬上界

    # ------------------------------------------------------------------
    # 参数校验
    # ------------------------------------------------------------------
    def _check_coord(self, value, name):
        """校验单个坐标：严格非布尔整数且落在 ``[0, 2**bits)``。"""
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                "%s 必须是整数坐标，收到 %s: %r"
                % (name, type(value).__name__, value)
            )
        if value < 0 or value >= self._grid:
            raise ValueError(
                "%s=%r 越界：坐标须落在 [0, %d)（bits=%d）内"
                % (name, value, self._grid, self.bits)
            )
        return value

    def _check_rect(self, x0, y0, x1, y1):
        """校验矩形四个坐标并拒绝反序；退化（相等）矩形合法。"""
        self._check_coord(x0, "x0")
        self._check_coord(y0, "y0")
        self._check_coord(x1, "x1")
        self._check_coord(y1, "y1")
        if x0 > x1 or y0 > y1:
            raise ValueError(
                "矩形反序：须满足 x0 <= x1 且 y0 <= y1，"
                "收到 (x0=%r, y0=%r, x1=%r, y1=%r)" % (x0, y0, x1, y1)
            )
        return x0, y0, x1, y1

    # ------------------------------------------------------------------
    # Morton 编码
    # ------------------------------------------------------------------
    def encode(self, x, y):
        """返回坐标 ``(x, y)`` 的交错 Morton 码（非负 int）。

        坐标须为 ``[0, 2**bits)`` 内的严格整数；布尔、非整数、越界或
        为负一律抛 :class:`ValueError`。``encode(0, 0) == 0``。
        """
        self._check_coord(x, "x")
        self._check_coord(y, "y")
        # x 占据偶数码位，y 打散后左移一位占据奇数码位，位域互不重叠。
        return _spread16(x) | (_spread16(y) << 1)

    # ------------------------------------------------------------------
    # 矩形 -> Morton 连续区间分解
    # ------------------------------------------------------------------
    def _collect_quadtree(self, rx0, ry0, rx1, ry1, k, ox, oy, base,
                          out, cap):
        """递归收集「完全包含在矩形内」的对齐 Morton 方块区间。

        当前节点是边长 ``2**k``、原点 ``(ox, oy)``（对 ``2**k`` 对齐）
        的正方形；其全部格点的 Morton 码恰好构成连续半开区间
        ``[base, base + 2**(2k))``，其中 ``base == encode(ox, oy)``
        （原点低 k 位为 0，交错码低 2k 位也为 0）。

        矩形以半开整数区间 ``[rx0, rx1) × [ry0, ry1)`` 表示（闭区间
        输入的上界已加一）。结果按 Morton 码升序追加到 ``out``，各
        区间互不相交。

        ``cap`` 为收集上限：每追加一个区间后若数量达到 ``cap`` 立即
        返回 ``False``（调用方改走有硬上界的保底覆盖）；完整遍历完
        返回 ``True``。
        """
        side = 1 << k
        nx1 = ox + side
        ny1 = oy + side

        # 节点正方形与矩形的交集（半开）；不相交则整枝剪掉。
        ix0 = ox if ox > rx0 else rx0
        ix1 = nx1 if nx1 < rx1 else rx1
        iy0 = oy if oy > ry0 else ry0
        iy1 = ny1 if ny1 < ry1 else ry1
        if ix0 >= ix1 or iy0 >= iy1:
            return True

        # 节点方块被矩形完全覆盖：整块对应一个精确的连续码区间。
        if rx0 <= ox and nx1 <= rx1 and ry0 <= oy and ny1 <= ry1:
            out.append((base, base + (1 << (2 * k))))
            return len(out) < cap

        if k == 0:
            # 边长 1 的点节点且与矩形相交时，必然已被上面的包含测试
            # 命中；此分支仅作确定性兜底。
            out.append((base, base + 1))
            return len(out) < cap

        half = side >> 1
        # x 的第 k-1 坐标位对应码位 2*(k-1)；y 对应 2*(k-1)+1。
        bit_x = 1 << (2 * k - 2)
        bit_y = 1 << (2 * k - 1)

        # 四个子节点按码值从小到大递归；任一子树触发上限即向上传播。
        return (
            self._collect_quadtree(
                rx0, ry0, rx1, ry1, k - 1, ox, oy, base, out, cap)
            and self._collect_quadtree(
                rx0, ry0, rx1, ry1, k - 1, ox + half, oy,
                base | bit_x, out, cap)
            and self._collect_quadtree(
                rx0, ry0, rx1, ry1, k - 1, ox, oy + half,
                base | bit_y, out, cap)
            and self._collect_quadtree(
                rx0, ry0, rx1, ry1, k - 1, ox + half, oy + half,
                base | bit_x | bit_y, out, cap)
        )

    def _fixed_grid_cover(self, rx0, ry0, rx1, ry1):
        """精确方块数超界时的保底覆盖：固定深度对齐网格区间。

        在四叉树深度 ``d``（块边长 ``s = 2**(bits-d)``）上，与矩形
        相交的对齐块数为 ``cx * cy``。从最细深度向粗扫描，取满足
        ``cx * cy <= 4*bits`` 的最细深度，为每个相交块发出其完整
        码区间。这些区间是矩形码集的**超集**（可能包含矩形外的
        码），调用方再做逐坐标过滤，故结果仍精确；区间数由选择
        条件硬保证不超过 ``4*bits``。
        """
        b = self.bits
        limit = self._interval_limit

        chosen_s = 1 << b  # d=0：整个网格一块，必然满足 cx*cy == 1
        chosen_k = b
        for d in range(b, -1, -1):
            s = 1 << (b - d)
            cx = (rx1 - 1) // s - rx0 // s + 1
            cy = (ry1 - 1) // s - ry0 // s + 1
            if cx * cy <= limit:
                chosen_s = s
                chosen_k = b - d
                break

        span = 1 << (2 * chosen_k)
        ix_first = rx0 // chosen_s
        ix_last = (rx1 - 1) // chosen_s
        iy_first = ry0 // chosen_s
        iy_last = (ry1 - 1) // chosen_s

        intervals = []
        for iy in range(iy_first, iy_last + 1):
            oy = iy * chosen_s
            y_base = _spread16(oy) << 1
            for ix in range(ix_first, ix_last + 1):
                ox = ix * chosen_s
                base = _spread16(ox) | y_base
                intervals.append((base, base + span))
        # 行优先发射不一定是 Morton 序（例如细块跨行），按下界排序，
        # 保证返回的区间序列有序、互不相交。
        intervals.sort()
        return intervals

    def _decompose(self, x0, y0, x1, y1):
        """返回覆盖矩形内全部格点之码的连续区间列表 ``[(lo, hi), ...]``。

        每个区间是半开整数码范围 ``[lo, hi)``；区间互不相交且按
        ``lo`` 升序；区间总数恒满足 ``len <= 4 * bits``。
        """
        # 闭区间输入 -> 半开整数区间。
        rx0, ry0 = x0, y0
        rx1, ry1 = x1 + 1, y1 + 1

        # 精确分解一旦收集到 limit+1 块就提前停止，改走有硬上界的
        # 固定深度覆盖，避免细长矩形产生过多方块。
        exact = []
        completed = self._collect_quadtree(
            rx0, ry0, rx1, ry1, self.bits, 0, 0, 0,
            exact, self._interval_limit + 1,
        )
        if completed:
            return exact
        return self._fixed_grid_cover(rx0, ry0, rx1, ry1)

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
        排序，且不比较 tag，避免异构 tag 触发 TypeError）。空序列
        返回 ``[]``。
        """
        pairs = [(self.encode(x, y), tag) for x, y, tag in items]
        pairs.sort(key=lambda pair: pair[0])
        return pairs

    def box_query(self, items, x0, y0, x1, y1):
        """返回矩形 ``[x0, x1] × [y0, y1]`` 内图元的 tag 升序列表。

        结构：先构造按 Morton 码升序的码数组（并行保留坐标与 tag）；
        把矩形分解为若干连续码区间后，**只在每个区间内用
        :func:`bisect` 二分定位切片**，再对切片图元做严格的逐条
        坐标判断。因此结果与朴素逐条坐标扫描完全一致，且不会全表
        扫描。空序列返回 ``[]``。矩形反序等非法参数抛
        :class:`ValueError`（先于遍历 items 校验）。
        """
        self._check_rect(x0, y0, x1, y1)

        # 排序后的码数组 + 并行坐标/tag 数组：本查询的索引结构核心。
        entries = []
        for item in items:
            x, y, tag = item
            entries.append((self.encode(x, y), x, y, tag))
        entries.sort(key=lambda entry: entry[0])
        codes = [entry[0] for entry in entries]

        matched_tags = []
        for lo, hi in self._decompose(x0, y0, x1, y1):
            # 仅在当前分解区间的码范围内二分定位，不扫全表。
            left = bisect_left(codes, lo)
            right = bisect_left(codes, hi)
            for index in range(left, right):
                _, x, y, tag = entries[index]
                # 精确坐标谓词：吸收超集区间带来的矩形外码。
                if x0 <= x <= x1 and y0 <= y <= y1:
                    matched_tags.append(tag)

        matched_tags.sort()
        return matched_tags
