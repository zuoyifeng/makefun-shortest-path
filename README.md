# Shortest Path Blitz

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zuoyifeng/makefun-shortest-path/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/zuoyifeng/makefun-shortest-path/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

针对 [make.fun「Shortest Path Blitz: Fastest Solver Wins」](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) 的最短路求解器：Python 3.13、仅标准库、无网络，逐个测试用例从 `/input/<id>.in` 读取有向图与查询，把每条查询的精确最小总权重写到 `/output/<id>.out`。

## 任务

- 输入：第一行 `N M Q`；随后 `M` 行 `u v w` 表示有向边 `u -> v`、权重 `w`（0 ≤ w ≤ 10^12）；随后 `Q` 行 `s t`。
- 输出：`Q` 行，每行是 `s` 到 `t` 的最小总权重（精确十进制整数），不可达为 `-1`；`s == t` 为 `0`。
- 支持自环、平行边、零权边与零权环。

## 算法

查询先按源点分组，每个不同的源点只做一次搜索：

- **同一源点查询很多**：从源点做一次 Dijkstra，用「已决出的不同目标数」做提前终止——当该源点的所有目标都出堆时立即停止。距离数组只分配一次，每个源点结束时只复位实际写过的元素，因此总代价与用例的 reach 成正比，而不是每个源点都付出 `O(N)`。
- **源点目标很少且图较大**：对每个不同的 `(s, t)` 做双向 Dijkstra（正向 + 反向同时扩展，两端相遇即停），不必清扫源点的整个可达域。每次搜索带工作量预算；一旦超出预算，该源点退回上面的单向 Dijkstra，保证最坏情况不退化。

优先队列把 `(距离, 节点)` 打包成一个整数 `距离 << bits | 节点`，让 `heapq` 只比较普通整数，比比较元组更快。所有距离都是 Python 精确整数，绝不使用浮点。

## 运行

```bash
# 默认读取 /input，写到 /output
python3.13 main.py

# 或通过环境变量指定目录
MAKEFUN_INPUT_DIR=./examples/input MAKEFUN_OUTPUT_DIR=./examples/output python3.13 main.py
```

入口为仓库根目录的 `main.py`，只使用 `os` 与 `heapq`，不依赖 stdin/stdout，不访问网络。

## 复杂度

设用例所有源点的 reach 之和为 `R`（规则保证 ≤ 160,000）：主路径的时间为 `O((N + M + Q) + R log R)`，空间为 `O(N + M + Q)`。

## 许可

MIT，见 [LICENSE](LICENSE)。
