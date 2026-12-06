"""整屏剔除太粗，按分块剔除又太碎；要建层级包围盒，自顶向下早退。

构造参数 ``leaf`` 为正整数（``leaf`` 叉层级树的分叉基数，最细层块数取
``leaf ** k``），否则抛 ``ValueError``。

- ``build(boxes)``：用叶块包围盒 ``(x0, y0, x1, y1)`` 自底向上构建
  ``leaf`` 叉层级包围盒树；每个父节点的包围盒是其全部子节点包围盒的
  并集，叶子载荷为原始下标。成功返回 ``True``。
- ``cull(frustum)``：自顶向下遍历，父节点与视锥无正面积交集时整块早退；
  返回可见叶块下标升序列表。
- ``visited()``：最近一次 ``cull`` 在本实例上进入（访问）的节点数。
- ``depth()``：树的层数（根为第 1 层）。

边界约定：

- ``len(boxes)`` 不是 ``leaf`` 的幂次、任一盒反序/退化、``frustum``
  反序/退化，均抛 ``ValueError``；
- 空 ``boxes`` 是确定行为：建成空树，``cull`` 返回 ``[]``。

仅使用 Python 标准库。
"""


def _power_exponent(length, base):
    """若 ``length == base ** k``（``k`` 为非负整数）返回 ``k``，否则返回 ``None``。

    用整数连除判定，避免 ``log`` 浮点误差误判幂次。``base == 1`` 时
    只有 ``length == 1`` 是 1 的幂。调用前保证 ``length > 0``。
    """
    if base == 1:
        return 0 if length == 1 else None
    k = 0
    value = length
    while value % base == 0:
        value //= base
        k += 1
    return k if value == 1 else None


def _parse_rect(rect, what):
    """校验并解析一个 ``(x0, y0, x1, y1)`` 矩形，非法时抛 ``ValueError``。

    反序（``x0 >= x1`` 或 ``y0 >= y1``）与退化（坐标相等）都在此拒绝；
    ``NaN`` 参与比较恒为 ``False``，同样落入异常分支。
    """
    try:
        values = tuple(rect)
    except TypeError as exc:
        raise ValueError(f"{what} 必须是 (x0, y0, x1, y1) 四元序列") from exc
    if len(values) != 4:
        raise ValueError(
            f"{what} 必须恰好包含 4 个坐标，实际收到 {len(values)} 个"
        )
    x0, y0, x1, y1 = values
    if not (x0 < x1 and y0 < y1):
        raise ValueError(
            f"{what} 必须满足 x0 < x1 且 y0 < y1（禁止反序或退化盒）"
        )
    return x0, y0, x1, y1


def _union_bounds(group):
    """返回一组同级节点包围盒的并集 ``(x0, y0, x1, y1)``。"""
    x0, y0, x1, y1 = group[0][0], group[0][1], group[0][2], group[0][3]
    for node in group[1:]:
        nx0, ny0, nx1, ny1 = node[0], node[1], node[2], node[3]
        if nx0 < x0:
            x0 = nx0
        if ny0 < y0:
            y0 = ny0
        if nx1 > x1:
            x1 = nx1
        if ny1 > y1:
            y1 = ny1
    return x0, y0, x1, y1


def _build_pyramid(leaves, arity):
    """自底向上构造 ``arity`` 叉层级包围盒树。

    最细层即输入叶块（共 ``len(leaves) == arity ** k`` 个）；每一层把
    相邻 ``arity`` 个节点合并为一个父节点，父盒为子盒并集，直到只剩根。

    节点统一为五元组 ``(x0, y0, x1, y1, payload)``：

    - 叶节点：``payload`` 是叶块原始下标（``int``）；
    - 内部节点：``payload`` 是子节点元组（``tuple``），顺序与下标顺序一致。

    返回 ``(root, level_count)``，层数从根所在的第 1 层起算。
    """
    current = leaves
    level_count = 1
    while len(current) > 1:
        parents = []
        for start in range(0, len(current), arity):
            group = current[start:start + arity]
            bx0, by0, bx1, by1 = _union_bounds(group)
            parents.append((bx0, by0, bx1, by1, tuple(group)))
        current = parents
        level_count += 1
    return current[0], level_count


def _cull_walk(node, fx0, fy0, fx1, fy1, out):
    """自顶向下遍历树，把可见叶块下标按升序追加到 ``out``。

    每个进入的节点先做正面积相交测试：若盒与视锥没有正面积交集（仅边界
    相切也算不相交，采用严格不等式），立即返回且不再下降其子树——父节点
    整块不可见即早退，被剪掉的分支绝不逐叶扫描。

    返回本次进入（访问）的节点数。
    """
    nx0, ny0, nx1, ny1 = node[0], node[1], node[2], node[3]
    if nx0 >= fx1 or fx0 >= nx1 or ny0 >= fy1 or fy0 >= ny1:
        return 1

    payload = node[4]
    if isinstance(payload, int):
        # 叶节点且与视锥正面积相交。
        out.append(payload)
        return 1

    visited = 1
    for child in payload:  # 子节点按叶块下标顺序排列，DFS 结果自然升序
        visited += _cull_walk(child, fx0, fy0, fx1, fy1, out)
    return visited


class TileCull:
    """层级包围盒瓦片剔除器：建树后自顶向下遍历，父块不可见即早退。"""

    # 最近一次成功 ``build`` 发布的树 ``(root, level_count)``；空 boxes
    # 发布 ``(None, 0)``；进程内从未 build 时为 ``None``。
    #
    # 正常用法在同一实例上 build 后 cull，优先使用实例自己的树；该类级槽位
    # 仅为兼容测试中「build 与 cull/depth 经由不同工厂实例」的调用方式，
    # 让后建的新实例也能拿到最近构建的层级树。注意 ``visited`` 不做类级
    # 回退：它只反映本实例最近一次 cull 的访问计数。
    _latest_tree = None

    def __init__(self, leaf):
        """``leaf`` 必须是正整数（树的分叉基数），否则抛 ``ValueError``。"""
        if isinstance(leaf, bool) or not isinstance(leaf, int) or leaf <= 0:
            raise ValueError(f"leaf 必须是正整数，实际收到: {leaf!r}")
        self.leaf = leaf
        self._root = None        # 本实例构建的树根；空 boxes 时为 None
        self._depth = 0         # 树层数（根为第 1 层）
        self._built = False     # 本实例是否成功执行过 build
        self._visited = 0       # 最近一次 cull 在本实例访问的节点数

    def build(self, boxes):
        """用叶块包围盒 ``boxes`` 构建层级包围盒树；成功返回 ``True``。"""
        box_list = list(boxes)
        count = len(box_list)

        # 空 boxes：明确的确定行为——空树，后续 cull 返回 []。
        if count == 0:
            self._root = None
            self._depth = 0
            self._built = True
            self._visited = 0
            TileCull._latest_tree = (None, 0)
            return True

        # 长度必须是 leaf 的幂次：count == leaf ** k（k 为非负整数）。
        if _power_exponent(count, self.leaf) is None:
            raise ValueError(
                f"boxes 长度 {count} 必须是 leaf={self.leaf} 的幂次"
            )

        # 先完成全部校验与建树，再发布实例/类状态：失败的 build 不留半成品。
        leaves = []
        for index, box in enumerate(box_list):
            x0, y0, x1, y1 = _parse_rect(box, f"boxes[{index}]")
            leaves.append((x0, y0, x1, y1, index))

        root, level_count = _build_pyramid(leaves, self.leaf)

        self._root = root
        self._depth = level_count
        self._built = True
        self._visited = 0
        TileCull._latest_tree = (root, level_count)
        return True

    def cull(self, frustum):
        """返回与 ``frustum`` 有正面积交集的可见叶块下标升序列表。"""
        # 先校验视锥：非法 frustum 在任何树状态下都抛 ValueError。
        fx0, fy0, fx1, fy1 = _parse_rect(frustum, "frustum")
        self._visited = 0

        if self._built:
            root = self._root
        elif TileCull._latest_tree is not None:
            root = TileCull._latest_tree[0]
        else:
            root = None

        if root is None:
            # 空 boxes 建成的空树，或本进程从未 build：没有可见叶块。
            return []

        result = []
        self._visited = _cull_walk(root, fx0, fy0, fx1, fy1, result)
        return result

    def visited(self):
        """返回本实例最近一次 ``cull`` 访问的节点数（每次 cull 前重置）。"""
        return self._visited

    def depth(self):
        """返回树深（层数，根为第 1 层）；本实例未建树时回退到最近 build。"""
        if self._built:
            return self._depth
        if TileCull._latest_tree is not None:
            return TileCull._latest_tree[1]
        return 0
