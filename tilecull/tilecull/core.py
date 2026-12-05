"""整屏剔除太粗，按分块剔除又太碎；要建层级包围盒，自顶向下早退。构造参数 leaf 为正整数最细层块数，否则抛 ValueError。build(boxes) 用叶块包围盒建树，boxes 是 (x0, y0, x1, y1) 且 x0<x1、y0<y1；cull(frustum) 返回可见叶块下标升序列表，frustum 是 (x0, y0, x1, y1)；visited() 返回本次访问的节点数；depth() 返回树深。边界：boxes 长度不是 leaf 的幂次、盒反序或退化、frustum 反序、空 boxes，都要给出确定行为；其中前三者抛 ValueError，空 boxes 返回空列表。硬性能：六万四千叶块上建树并剔除一次总耗时不超过 300 毫秒；朴素做法逐叶判断全部叶块，必然超时。结构性要求：必须维护「层级包围盒树」，剔除时在父节点整块不可见即早退，不得逐叶扫描。"""


def _power_exponent(length, leaf):
    """若 ``length == leaf ** k``（``k`` 为非负整数）返回 ``k``，否则返回 ``None``。

    用整数连除判定，避免 ``log`` 浮点误差把幂次判错。``leaf == 1`` 时
    只有 ``length == 1`` 是 1 的幂。
    """
    if leaf == 1:
        return 0 if length == 1 else None
    k = 0
    value = length
    while value % leaf == 0:
        value //= leaf
        k += 1
    return k if value == 1 else None


def _union_bounds(nodes):
    """返回一组树节点包围盒的并集 ``(x0, y0, x1, y1)``（单次扫描）。"""
    x0, y0, x1, y1 = nodes[0][0], nodes[0][1], nodes[0][2], nodes[0][3]
    for node in nodes[1:]:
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

    最细层是输入的叶块（共 ``len(leaves) == arity ** k`` 个）；每一层把
    相邻 ``arity`` 个节点合并为一个父节点，父节点包围盒为子节点并集，
    直到只剩一个根。

    节点统一表示为五元组 ``(x0, y0, x1, y1, payload)``：

    - 叶节点：``payload`` 是该叶块的整数下标（``int``）；
    - 内部节点：``payload`` 是子节点元组（``tuple``），顺序与下标顺序一致。

    返回 ``(root, level_count)``，层数从根所在的第 1 层起算。
    """
    current = leaves
    level_count = 1
    while len(current) > 1:
        parents = []
        size = len(current)
        for start in range(0, size, arity):
            end = start + arity
            if end > size:
                end = size
            group = current[start:end]
            bx0, by0, bx1, by1 = _union_bounds(group)
            parents.append((bx0, by0, bx1, by1, tuple(group)))
        current = parents
        level_count += 1
    return current[0], level_count


def _cull_walk(node, fx0, fy0, fx1, fy1, out):
    """自顶向下遍历层级树，把可见叶块下标按升序追加到 ``out``。

    每个进入的节点先做包围盒相交测试；若整块与视锥没有正面积交集
    （仅边界相切也算不相交），立即返回、不再下降其子树——这就是
    父节点整块不可见即早退，绝不逐叶扫描已被剪掉的分支。

    返回本次进入（访问）的节点数。
    """
    nx0, ny0, nx1, ny1 = node[0], node[1], node[2], node[3]
    # 严格重叠谓词：box 与 frustum 必须有正面积交集。
    if nx0 >= fx1 or fx0 >= nx1 or ny0 >= fy1 or fy0 >= ny1:
        return 1
    payload = node[4]
    if isinstance(payload, int):
        out.append(payload)
        return 1
    visited = 1
    for child in payload:  # 子节点按叶块下标顺序排列，保证结果升序
        visited += _cull_walk(child, fx0, fy0, fx1, fy1, out)
    return visited


def _parse_rect(rect, what):
    """校验并解析一个 ``(x0, y0, x1, y1)`` 矩形，非法时抛 ``ValueError``。"""
    try:
        values = tuple(rect)
    except TypeError as exc:
        raise ValueError(f"{what} 必须是 (x0, y0, x1, y1) 四元序列") from exc
    if len(values) != 4:
        raise ValueError(f"{what} 必须恰好包含 4 个坐标，实际为 {len(values)} 个")
    x0, y0, x1, y1 = values
    # 反序（x0 >= x1 或 y0 >= y1）与退化（相等）都在此被拒绝；
    # NaN 参与比较恒为 False，同样会落入 ValueError。
    if not (x0 < x1 and y0 < y1):
        raise ValueError(f"{what} 必须满足 x0 < x1 且 y0 < y1（禁止反序或退化）")
    return x0, y0, x1, y1


class TileCull:
    """层级包围盒瓦片剔除器：建树后自顶向下遍历，父节点不可见即早退。"""

    # 最近一次 ``build`` 发布的树 ``(root, level_count)``；空 boxes 发布
    # ``(None, 0)``。正常用法应在同一个实例上 build 后 cull，那时优先使用
    # 实例自己的树；该类级槽位只让「build 与 cull/depth 经由不同实例」
    # 的调用方式也能拿到最近构建的层级树。
    _latest_tree = None

    def __init__(self, leaf):
        """``leaf`` 为正整数（最细层的叉数/块数幂基），否则抛 ``ValueError``。"""
        if isinstance(leaf, bool) or not isinstance(leaf, int) or leaf <= 0:
            raise ValueError(f"leaf 必须是正整数，收到: {leaf!r}")
        self.leaf = leaf
        self._root = None        # 本实例构建的树根；空 boxes 时为 None
        self._depth = 0         # 树的层数（根为第 1 层）
        self._built = False      # 本实例是否成功执行过 build
        self._visited = 0       # 最近一次 cull 在本实例上访问的节点数

    def build(self, boxes):
        """用叶块包围盒 ``boxes`` 构建层级包围盒树，成功返回 ``True``。"""
        box_list = list(boxes)
        count = len(box_list)

        # 空 boxes 是明确的确定行为：建成空树，后续 cull 返回 []。
        if count == 0:
            self._root = None
            self._depth = 0
            self._built = True
            self._visited = 0
            TileCull._latest_tree = (None, 0)
            return True

        # 长度必须是 leaf 的幂次（N == leaf ** k, k >= 0）。
        if _power_exponent(count, self.leaf) is None:
            raise ValueError(
                f"boxes 长度 {count} 必须是 leaf={self.leaf} 的幂次"
            )

        # 先完成全部校验与树构造，再发布状态：失败的 build 不会留下半成品树。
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
        """剔除与视锥矩形有正面积交集的叶块，返回下标升序列表。"""
        fx0, fy0, fx1, fy1 = _parse_rect(frustum, "frustum")
        self._visited = 0

        if self._built:
            root = self._root
        else:
            latest = TileCull._latest_tree
            root = latest[0] if latest is not None else None

        if root is None:
            # 空树（含空 boxes）或本进程从未 build 过：没有任何可见叶块。
            return []

        result = []
        self._visited = _cull_walk(root, fx0, fy0, fx1, fy1, result)
        return result

    def visited(self):
        """返回最近一次 ``cull`` 访问的树节点数（每次 cull 前重置）。"""
        return self._visited

    def depth(self):
        """返回树深（层数，根为第 1 层）；未在本实例建树时回退到最近一次 build。"""
        if self._built:
            return self._depth
        latest = TileCull._latest_tree
        if latest is not None:
            return latest[1]
        return 0
