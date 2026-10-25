# §5.98 opt-in 实测证据（2026-10-25 · Mac-mini）

- 范围：`origin/main = 1033637` 上 10 个已接第 14 面的探针。
- 方法：每个探针默认只读参数 ＋ `--fail-on-declaration-drift`；未运行
  `compute_capability_probe --probe-usability`，未访问未授权资产。
- `opt-in-results.tsv` 是实际退出码与裁决；`compute_capability_after_fix.tsv`
  是 §0.1 回填后的复验。
- 该证据只证明只读探针行为与仓内声明对账，不证明任何运行态或业务结果。
