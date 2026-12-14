"""Bộ đi dây A* trên lưới cho mạch in 1 mặt (đồng ở B.Cu) có dây nối (jumper) bắc trên mặt linh kiện.

Mô hình:
- Lưới vuông bước PITCH mm, 2 lớp: 0 = B.Cu (lớp đồng thật), 1 = F.Cu (dây nối cách điện trên mặt linh kiện).
- Một đường đi gồm các bước 8 hướng; đổi lớp = 1 lỗ (via) để hàn đầu dây nối.
- Vật cản được "phồng" theo khoảng cách an toàn giữa 2 net + nửa bề rộng vết đồng + biên an toàn lưới.
- Net nhiều chân: nối dần theo cây (Prim): chân gần cây nhất nối trước, đích là mọi điểm của cây trên B.Cu.

Chỉ dùng numpy + thư viện chuẩn, chạy được trong python của KiCad.
"""
import heapq
import math

import numpy as np

PITCH = 0.5
MARGIN = 0.15          # biên an toàn bù sai số lưới (mm)
VIA_D = 2.0            # đường kính pad hàn đầu dây nối (mm)
VIA_DRILL = 0.8
JUMPER_W = 1.0         # bề rộng vẽ dây nối trên F.Cu (chỉ để minh họa)
COST_VIA = 12.0        # chi phí 1 lỗ dây nối, tính như 12 mm đường đồng
COST_F = 4.0           # mỗi mm dây nối đắt gấp 4 lần đồng
TURN45, TURN90 = 0.4, 1.2
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
STEP = [1.0, math.sqrt(2)] * 4


# ----------------------------------------------------------------------------- hình học
def d_circle(X, Y, cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def d_segment(X, Y, x1, y1, x2, y2, r):
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy
    if L2 < 1e-12:
        return np.hypot(X - x1, Y - y1) - r
    t = np.clip(((X - x1) * vx + (Y - y1) * vy) / L2, 0.0, 1.0)
    return np.hypot(X - (x1 + t * vx), Y - (y1 + t * vy)) - r


def d_rect(X, Y, cx, cy, hx, hy, ang):
    """Khoảng cách có dấu tới hình chữ nhật xoay ang độ (quy ước KiCad: x' = x cos + y sin, y' = -x sin + y cos)."""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    dx, dy = X - cx, Y - cy
    u = dx * c - dy * s
    v = dx * s + dy * c
    qx, qy = np.abs(u) - hx, np.abs(v) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


def pad_axis(ang):
    a = math.radians(ang)
    return (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))


class Shape:
    """Hình đồng: circle / oval / rect / seg (vết đồng). Có hàm khoảng cách và hộp bao."""

    def __init__(self, kind, **k):
        self.kind = kind
        self.__dict__.update(k)
        if kind == "circle":
            self.bb = (self.cx - self.r, self.cy - self.r, self.cx + self.r, self.cy + self.r)
        elif kind == "seg":
            self.bb = (min(self.x1, self.x2) - self.r, min(self.y1, self.y2) - self.r,
                       max(self.x1, self.x2) + self.r, max(self.y1, self.y2) + self.r)
        elif kind == "oval":
            ex, ey = pad_axis(self.ang)
            if self.sx >= self.sy:
                ux, uy, self.r, a = ex[0], ex[1], self.sy / 2, (self.sx - self.sy) / 2
            else:
                ux, uy, self.r, a = ey[0], ey[1], self.sx / 2, (self.sy - self.sx) / 2
            self.x1, self.y1 = self.cx - a * ux, self.cy - a * uy
            self.x2, self.y2 = self.cx + a * ux, self.cy + a * uy
            self.bb = (min(self.x1, self.x2) - self.r, min(self.y1, self.y2) - self.r,
                       max(self.x1, self.x2) + self.r, max(self.y1, self.y2) + self.r)
        elif kind == "rect":
            h = math.hypot(self.sx, self.sy) / 2
            self.bb = (self.cx - h, self.cy - h, self.cx + h, self.cy + h)
        else:
            raise ValueError(kind)

    def dist(self, X, Y):
        if self.kind == "circle":
            return d_circle(X, Y, self.cx, self.cy, self.r)
        if self.kind in ("seg", "oval"):
            return d_segment(X, Y, self.x1, self.y1, self.x2, self.y2, self.r)
        return d_rect(X, Y, self.cx, self.cy, self.sx / 2, self.sy / 2, self.ang)


class Item:
    """Một vật trên mạch: pad, vết đồng, lỗ via, lỗ không mạ, vùng cấm, thân linh kiện (chặn dây nối)."""

    def __init__(self, kind, shape, net=None, layers=(0, 1), ref=None, num=None):
        self.kind = kind            # 'pad' | 'track' | 'via' | 'hole' | 'keepout' | 'body'
        self.shape = shape
        self.net = net
        self.layers = layers
        self.ref = ref
        self.num = num


# ----------------------------------------------------------------------------- bộ đi dây
class Router:
    def __init__(self, width, height, clearance_fn, width_fn, edge_fn, mains_nets, pitch=PITCH):
        self.W, self.H = width, height
        self.p = pitch
        self.nx = int(round(width / pitch)) + 1
        self.ny = int(round(height / pitch)) + 1
        self.N = self.nx * self.ny
        xs = np.arange(self.nx) * pitch
        ys = np.arange(self.ny) * pitch
        self.X, self.Y = np.meshgrid(xs, ys)
        self.clr = clearance_fn
        self.width = width_fn
        self.edge = edge_fn
        self.mains = set(mains_nets)
        self.items = []
        self.tracks = []            # (net, layer, x1, y1, x2, y2, w)
        self.vias = []              # (net, x, y)
        self.log = []

    # ---- toạ độ
    def node_xy(self, n):
        n %= self.N
        return (n % self.nx) * self.p, (n // self.nx) * self.p

    def add(self, item):
        self.items.append(item)

    # ---- mặt nạ vật cản
    def _paint(self, mask, shape, R):
        x0, y0, x1, y1 = shape.bb
        i0 = max(int(math.floor((x0 - R) / self.p)), 0)
        i1 = min(int(math.ceil((x1 + R) / self.p)), self.nx - 1)
        j0 = max(int(math.floor((y0 - R) / self.p)), 0)
        j1 = min(int(math.ceil((y1 + R) / self.p)), self.ny - 1)
        if i0 > i1 or j0 > j1:
            return
        X = self.X[j0:j1 + 1, i0:i1 + 1]
        Y = self.Y[j0:j1 + 1, i0:i1 + 1]
        mask[j0:j1 + 1, i0:i1 + 1] |= shape.dist(X, Y) < R

    def masks(self, net):
        """Trả về (chặn vết đồng lớp B, chặn vết lớp F, chặn lỗ via) cho net đang đi."""
        w = self.width(net)
        hv = net in self.mains
        tb = np.zeros((self.ny, self.nx), bool)
        tf = np.zeros((self.ny, self.nx), bool)
        vb = np.zeros((self.ny, self.nx), bool)
        rv = VIA_D / 2
        for it in self.items:
            if it.kind == "guide":             # vùng cấm riêng cho 1 net (để chừa lối cho vùng đồng GND)
                if it.net == net:
                    self._paint(tb, it.shape, w / 2 + MARGIN)
                    self._paint(tf, it.shape, JUMPER_W / 2 + MARGIN)
                    self._paint(vb, it.shape, rv + MARGIN)
                continue
            if it.kind == "keepout":
                self._paint(tb, it.shape, w / 2 + MARGIN)
                self._paint(tf, it.shape, JUMPER_W / 2 + MARGIN)
                self._paint(vb, it.shape, rv + MARGIN)
                continue
            if it.kind == "body":              # thân linh kiện nằm sát mạch: dây nối không đi qua được
                self._paint(tf, it.shape, JUMPER_W / 2 + 0.2)
                self._paint(vb, it.shape, rv + 0.2)
                continue
            if it.kind == "hole":              # lỗ không mạ
                self._paint(tb, it.shape, 0.5 + w / 2 + MARGIN)
                self._paint(tf, it.shape, 0.5 + JUMPER_W / 2 + MARGIN)
                self._paint(vb, it.shape, 0.5 + rv + MARGIN)
                continue
            if it.net == net:
                if it.kind == "pad":            # không khoan lỗ dây nối chồng lên pad cùng net
                    self._paint(vb, it.shape, 0.6 + rv)
                    self._paint(tf, it.shape, 0.4 + JUMPER_W / 2)
                elif it.kind == "via":
                    self._paint(vb, it.shape, 0.6 + rv)
                continue
            c = self.clr(net, it.net)
            other_hv = it.net in self.mains
            if 0 in it.layers:
                self._paint(tb, it.shape, c + w / 2 + MARGIN)
            # Lớp F (dây nối): tránh mọi pad, mọi dây nối khác; tránh đồng 220 V ở BẤT KỲ lớp nào.
            if 1 in it.layers or other_hv:
                cf = max(c, 6.0) if other_hv else max(c, 0.6)
                self._paint(tf, it.shape, cf + JUMPER_W / 2 + MARGIN)
            self._paint(vb, it.shape, c + rv + MARGIN)
        # mép mạch
        e = self.edge(net)
        dist_edge = np.minimum.reduce([self.X, self.W - self.X, self.Y, self.H - self.Y])
        tb |= dist_edge < e + w / 2 + MARGIN
        tf |= dist_edge < 1.0 + JUMPER_W / 2 + MARGIN
        vb |= dist_edge < e + rv + MARGIN
        if hv:                                  # 220 V không được dùng dây nối
            tf[:] = True
            vb[:] = True
        return tb, tf, vb

    # ---- điểm vào pad
    def access(self, pad_items, tb):
        out = {}
        for it in pad_items:
            s = it.shape
            x0, y0, x1, y1 = s.bb
            i0, i1 = int(math.floor(x0 / self.p)), int(math.ceil(x1 / self.p))
            j0, j1 = int(math.floor(y0 / self.p)), int(math.ceil(y1 / self.p))
            for relax in (-0.05, 0.35):
                found = False
                for j in range(max(j0, 0), min(j1, self.ny - 1) + 1):
                    for i in range(max(i0, 0), min(i1, self.nx - 1) + 1):
                        x, y = i * self.p, j * self.p
                        if tb[j, i]:
                            continue
                        if s.dist(np.array(x), np.array(y)) <= relax:
                            n = j * self.nx + i
                            cost = math.hypot(x - s.cx, y - s.cy)
                            if n not in out or out[n][0] > cost:
                                out[n] = (cost, it)
                            found = True
                if found:
                    break
        return out

    # ---- A*
    def astar(self, starts, targets, tb, tf, vb, allow_f, box):
        nx, N = self.nx, self.N
        blocked = (tb.tobytes(), tf.tobytes())
        vblock = vb.tobytes()
        tx0, ty0, tx1, ty1 = box["t"]
        bi0, bj0, bi1, bj1 = box["s"]
        p = self.p
        heap = []
        g = {}
        came = {}
        for n, c0 in starts.items():
            st = n * 9 + 8
            g[st] = c0
            ix, iy = n % nx, n // nx
            hx = max(tx0 - ix, 0, ix - tx1)
            hy = max(ty0 - iy, 0, iy - ty1)
            h = (max(hx, hy) + (math.sqrt(2) - 1) * min(hx, hy)) * p
            heapq.heappush(heap, (c0 + h, c0, st))
            came[st] = -1
        closed = set()
        goal = None
        expansions = 0
        while heap:
            f, gc, st = heapq.heappop(heap)
            if st in closed:
                continue
            closed.add(st)
            expansions += 1
            if expansions > 1_500_000:
                break
            node, d0 = divmod(st, 9)
            layer = 1 if node >= N else 0
            cell = node - N if layer else node
            if layer == 0 and cell in targets:
                goal = st
                break
            ix, iy = cell % nx, cell // nx
            lf = COST_F if layer else 1.0
            tmul = 3.0 if layer else 1.0
            bl = blocked[layer]
            for d in range(8):
                if d0 != 8:
                    dd = abs(d - d0)
                    dd = min(dd, 8 - dd)
                    if dd > 2:
                        continue
                    turn = 0.0 if dd == 0 else (TURN45 if dd == 1 else TURN90) * tmul
                else:
                    turn = 0.0
                dx, dy = DIRS[d]
                jx, jy = ix + dx, iy + dy
                if jx < bi0 or jx > bi1 or jy < bj0 or jy > bj1:
                    continue
                c2 = jy * nx + jx
                if bl[c2]:
                    continue
                ng = gc + STEP[d] * p * lf + turn
                ns = ((c2 + N) if layer else c2) * 9 + d
                if ng < g.get(ns, 1e18):
                    g[ns] = ng
                    came[ns] = st
                    hx = max(tx0 - jx, 0, jx - tx1)
                    hy = max(ty0 - jy, 0, jy - ty1)
                    h = (max(hx, hy) + 0.41421356 * min(hx, hy)) * p
                    heapq.heappush(heap, (ng + h, ng, ns))
            # đổi lớp (khoan 1 lỗ dây nối)
            if allow_f and not vblock[cell]:
                other = 0 if layer else 1
                if not blocked[other][cell]:
                    ns = ((cell + N) if other else cell) * 9 + 8
                    ng = gc + COST_VIA
                    if ng < g.get(ns, 1e18):
                        g[ns] = ng
                        came[ns] = st
                        hx = max(tx0 - ix, 0, ix - tx1)
                        hy = max(ty0 - iy, 0, iy - ty1)
                        h = (max(hx, hy) + 0.41421356 * min(hx, hy)) * p
                        heapq.heappush(heap, (ng + h, ng, ns))
        if goal is None:
            return None, expansions
        path = []
        st = goal
        while st != -1:
            path.append(st // 9)
            st = came[st]
        path.reverse()
        return path, expansions

    # ---- chuyển đường đi thành vết đồng
    def emit(self, net, path, w, start_pad, end_pad):
        N = self.N
        pts = []
        for n in path:
            layer = 1 if n >= N else 0
            x, y = self.node_xy(n)
            pts.append((layer, x, y))
        segs = []
        new_vias = []
        if start_pad is not None:
            segs.append((0, start_pad.shape.cx, start_pad.shape.cy, pts[0][1], pts[0][2]))
        run = [pts[0]]
        for q in pts[1:]:
            if q[0] != run[-1][0]:
                new_vias.append((q[1], q[2]))
                segs += self._compress(run)
                run = [q]
            else:
                run.append(q)
        segs += self._compress(run)
        if end_pad is not None:
            segs.append((0, pts[-1][1], pts[-1][2], end_pad.shape.cx, end_pad.shape.cy))
        out = []
        for (layer, x1, y1, x2, y2) in segs:
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
                continue
            ww = w if layer == 0 else JUMPER_W
            self.tracks.append((net, layer, x1, y1, x2, y2, ww))
            self.add(Item("track", Shape("seg", x1=x1, y1=y1, x2=x2, y2=y2, r=ww / 2), net, (layer,)))
            out.append((layer, x1, y1, x2, y2))
        for vx, vy in new_vias:
            self.vias.append((net, vx, vy))
            self.add(Item("via", Shape("circle", cx=vx, cy=vy, r=VIA_D / 2), net, (0, 1)))
        return out

    @staticmethod
    def _compress(run):
        segs = []
        if len(run) < 2:
            return segs
        layer = run[0][0]
        sx, sy = run[0][1], run[0][2]
        pdx = pdy = None
        for k in range(1, len(run)):
            dx = round((run[k][1] - run[k - 1][1]) / PITCH)
            dy = round((run[k][2] - run[k - 1][2]) / PITCH)
            if pdx is not None and (dx, dy) != (pdx, pdy):
                segs.append((layer, sx, sy, run[k - 1][1], run[k - 1][2]))
                sx, sy = run[k - 1][1], run[k - 1][2]
            pdx, pdy = dx, dy
        segs.append((layer, sx, sy, run[-1][1], run[-1][2]))
        return segs

    # ---- đi 1 net
    def route_net(self, net, groups, allow_f=True, start_ref=None):
        """groups: danh sách nhóm pad (mỗi nhóm = các pad đã nối sẵn bên trong linh kiện).
        start_ref: cây nối bắt đầu từ nhóm pad của linh kiện này (nguồn của net), mặc định là nhóm gần tâm nhất."""
        w = self.width(net)
        if len(groups) < 2:
            return True
        cent = [(sum(i.shape.cx for i in gr) / len(gr), sum(i.shape.cy for i in gr) / len(gr)) for gr in groups]
        mx = sum(c[0] for c in cent) / len(cent)
        my = sum(c[1] for c in cent) / len(cent)
        cand = [k for k, gr in enumerate(groups) if start_ref and any(i.ref == start_ref for i in gr)]
        first = min(cand or range(len(groups)), key=lambda k: math.hypot(cent[k][0] - mx, cent[k][1] - my))
        done = {first}
        tree_nodes = {}            # node -> pad item (hoặc None nếu là điểm trên vết đồng)
        tb, tf, vb = self.masks(net)
        for n, (c, it) in self.access(groups[first], tb).items():
            tree_nodes[n] = it
        ok = True
        while len(done) < len(groups):
            rest = [k for k in range(len(groups)) if k not in done]
            k = min(rest, key=lambda r: min(math.hypot(cent[r][0] - cent[d][0], cent[r][1] - cent[d][1])
                                            for d in done))
            tb, tf, vb = self.masks(net)
            starts = self.access(groups[k], tb)
            if not starts or not tree_nodes:
                self.log.append(f"{net}: không có điểm vào pad {groups[k][0].ref}.{groups[k][0].num}")
                ok = False
                done.add(k)
                continue
            path = None
            for pad_mm in (20.0, 60.0, None):
                xs = [n % self.nx for n in list(starts) + list(tree_nodes)]
                ys = [n // self.nx for n in list(starts) + list(tree_nodes)]
                tx = [n % self.nx for n in tree_nodes]
                ty = [n // self.nx for n in tree_nodes]
                if pad_mm is None:
                    sbox = (0, 0, self.nx - 1, self.ny - 1)
                else:
                    m = int(pad_mm / self.p)
                    sbox = (max(min(xs) - m, 0), max(min(ys) - m, 0),
                            min(max(xs) + m, self.nx - 1), min(max(ys) + m, self.ny - 1))
                box = {"t": (min(tx), min(ty), max(tx), max(ty)), "s": sbox}
                st = {n: c for n, (c, it) in starts.items()}
                path, exp = self.astar(st, set(tree_nodes), tb, tf, vb, allow_f, box)
                if path:
                    break
            if not path:
                self.log.append(f"{net}: KHÔNG nối được {groups[k][0].ref}.{groups[k][0].num}")
                ok = False
                done.add(k)
                continue
            start_item = starts[path[0]][1]
            end_item = tree_nodes.get(path[-1])
            self.emit(net, path, w, start_item, end_item)
            for n in path:
                if n < self.N:
                    tree_nodes.setdefault(n, None)
            for n, (c, it) in starts.items():
                tree_nodes.setdefault(n, it)
            done.add(k)
        return ok
