# 交付前质量审查报告

**2026-12-03，结论：本地可复现，可交团队审阅。** 正式结果仍为 151/156，完整测试仍是 44 项中 31 项通过、13 项断言失败。两位真人的解释有效性评分、整篇 IEEE 稿件的编译和 GitHub 发布尚未完成。[统一英文 README](README.md) · [简短团队交接](TEAM_HANDOFF.md) · [IEEE 英文段落](ieee-final-report.tex)

## 三项贡献复核

| 贡献 | 本次执行与交叉检查 | 结果 |
| --- | --- | --- |
| 独立结果分析 | 从三个原始 JSON 重新生成 7 张 CSV、2 张 PNG 和英文报告；核对 156 个联合键、三阶段分数、24 行资源统计、52 个配对任务和全部异常记录。两张图已查看，柱状图标签与阶段表一致，散点图的单位与中位数标识可读。 | 468 次存档判决一致；成功数 58 → 80 → 151；A/B/C 最终为 50/52、51/52、50/52。 |
| 实验有效性审计 | 重建 156 份初始目录，运行 6 对反馈 fixture 与 6 个电路回放，核查任务级证据行号、H3 表、参考控制和正式电路分组。 | 52 个标题暴露标签；24 个任务明示组件；1 个电路存在工况键不匹配；10/10 个参考通过归档回放。33 个 H3 位置中 22 个改判，与分析表逐键相同。 |
| 评分器回归 | 从仓库根目录重跑 44 项 unittest，将每个测试名称及 PASS/FAIL 与原日志、覆盖矩阵匹配，再单独运行归档子集。 | 44 项逐项一致，无意外测试错误；完整套件退出码 1；5 项只读归档测试全部通过，退出码 0。13 个失败对应 9 个实现问题及 1 个统计口径差异。 |

首次复跑后，原有 31 个文件的 SHA-256 **全部与复跑前相同**。随后只做了四处交付整理：分析报告模板、其生成的英文报告及中文说明澄清 B/C 的分配条件与实际可见反馈；回归日志中的本机仓库前缀与随机临时目录改为可移植表示。保留所有断言、异常类型、行号和结果。分析重新生成后，原有 12 张 CSV、两张图、所有测试源码及断言均保持原哈希。正式快照、主程序、测试配置和原始实验记录均无修改。

## 新增交付物核查

- IEEE 插入片段含 Results、Experimental Validity、Limitations、Grader Validation 四段，对照表格核实分母、阈值修订及证据边界。只检查了 LaTeX 结构；当前环境没有可用的 PDFLaTeX，完整排版应在团队论文环境中核实。
- 两份评分表分别有 30 行，覆盖同一组 26 个任务、6 个电路的 30 个首诊记录，每个条件 10 条。两份表顺序不同，全部评分和理由均为空。源键映射由协调人命令按需输出；评分员只应收到自己的空表及 rubric。微观电路特征仍可能提示任务类型。
- 重建评分包并按字节核对，两份均一致。程序按匿名 ID 配对，空表得到 0/30 对，kappa 未定义；以数学列联表核验了常规与零分母计算。这些核验没有产生任何人工评分。
- 三项贡献与评分包共 **14 张 CSV** 均用标准 CSV 读取器和电子表格导入器读取，核对了行列数及多行文本；两张 PNG 校验通过，Python 源码可解析，本地 Markdown 引用已核查。

## Git 与上传适宜性

工作分支为 `jingshu/experimental-validation`，尚未设置上游。HEAD、main 和已有的 origin/main 均为 `0b687071c2b872629fd4bbc468d0f462ceb6ca77`。现有 origin 的取回与推送地址均指向 T9 原始快照。快照自身登记的 GitHub 地址对应 `saunak-samantray/eece7398_llm_project`；这是本地配置证据，未联网验证仓库权限和远端当前分支位置。建议保留 T9 origin，确认目标后另加名为 `github` 的远端，再只读取回、比较分支历史。[连接方案及命令](README.md)

检查范围为本贡献树内的文本、CSV 和 PNG 元数据。原测试日志含 13 个本机仓库 traceback 路径和 1 个临时工作目录路径，交付版已规范化。在最终文件中，常见密钥前缀、私钥块、含凭证 URL、明文凭证赋值及常见主机绝对路径模式均未命中；未发现字节码缓存、编辑器备份、临时表或符号链接。这是限定范围的模式扫描，不能保证识别未知凭证格式。未读取凭证目录。仓库只有未跟踪的贡献文件；暂存区与已跟踪文件无差异。未启动 Claude、配置远端、commit、push、创建 PR 或向外发送材料。

## 交付后的研究事项

1. 论文可以采用当前装置下的描述性成功率。B 多通过一个任务、其余 41 个工况键匹配任务三组各过 40 个，都不能证明某种反馈更优或三组等效。
2. 下一轮采集前，优先统一快速工况键、核对完整评分网格、修复失败记录结构及诊断日志导致的丢分问题，再验证候选与调用预算。保留旧结果并给新装置单独版本号。
3. 分发两份独立评分表。先锁定两位评分员的原始标签、计算一致性，再另行记录复议。不得把冻结评分脚本在单标签情况下返回的 1.0 写成真实的一致性证据。
4. 将英文段落并入主稿、清理旧占位符并编译排版，确认 GitHub 目标与访问权限后再决定发表步骤。

## 完整文件清单

共 **40 个文件**。路径相对于本目录。前 31 个属于三项研究贡献，另 9 个为本次交付与人工评分准备材料。

### 独立结果分析（13 个）

- [trial1-independent-analysis/GUIDE.zh-CN.md](trial1-independent-analysis/GUIDE.zh-CN.md)
- [trial1-independent-analysis/REPORT.md](trial1-independent-analysis/REPORT.md)
- [trial1-independent-analysis/analyze.py](trial1-independent-analysis/analyze.py)
- [trial1-independent-analysis/figures/resources.png](trial1-independent-analysis/figures/resources.png)
- [trial1-independent-analysis/figures/scores.png](trial1-independent-analysis/figures/scores.png)
- [trial1-independent-analysis/report-template.md.in](trial1-independent-analysis/report-template.md.in)
- [trial1-independent-analysis/tables/failures_and_timeouts.csv](trial1-independent-analysis/tables/failures_and_timeouts.csv)
- [trial1-independent-analysis/tables/paired_comparisons.csv](trial1-independent-analysis/tables/paired_comparisons.csv)
- [trial1-independent-analysis/tables/paired_tasks.csv](trial1-independent-analysis/tables/paired_tasks.csv)
- [trial1-independent-analysis/tables/records.csv](trial1-independent-analysis/tables/records.csv)
- [trial1-independent-analysis/tables/resource_summary.csv](trial1-independent-analysis/tables/resource_summary.csv)
- [trial1-independent-analysis/tables/stage_summary.csv](trial1-independent-analysis/tables/stage_summary.csv)
- [trial1-independent-analysis/tables/threshold_changes.csv](trial1-independent-analysis/tables/threshold_changes.csv)

### 实验有效性审计（9 个）

- [experimental-validity-audit/GUIDE.zh-CN.md](experimental-validity-audit/GUIDE.zh-CN.md)
- [experimental-validity-audit/REPORT.md](experimental-validity-audit/REPORT.md)
- [experimental-validity-audit/audit.py](experimental-validity-audit/audit.py)
- [experimental-validity-audit/circuit_feedback.csv](experimental-validity-audit/circuit_feedback.csv)
- [experimental-validity-audit/feedback.py](experimental-validity-audit/feedback.py)
- [experimental-validity-audit/feedback_fixtures.csv](experimental-validity-audit/feedback_fixtures.csv)
- [experimental-validity-audit/h3_regrade.csv](experimental-validity-audit/h3_regrade.csv)
- [experimental-validity-audit/reference_controls.csv](experimental-validity-audit/reference_controls.csv)
- [experimental-validity-audit/task_leakage.csv](experimental-validity-audit/task_leakage.csv)

### 评分器回归测试（9 个）

- [grader-regression-tests/COVERAGE.md](grader-regression-tests/COVERAGE.md)
- [grader-regression-tests/GUIDE.zh-CN.md](grader-regression-tests/GUIDE.zh-CN.md)
- [grader-regression-tests/REPORT.md](grader-regression-tests/REPORT.md)
- [grader-regression-tests/execution-results.txt](grader-regression-tests/execution-results.txt)
- [grader-regression-tests/fixtures.py](grader-regression-tests/fixtures.py)
- [grader-regression-tests/test_archive.py](grader-regression-tests/test_archive.py)
- [grader-regression-tests/test_budgets.py](grader-regression-tests/test_budgets.py)
- [grader-regression-tests/test_diagnosis.py](grader-regression-tests/test_diagnosis.py)
- [grader-regression-tests/test_grading.py](grader-regression-tests/test_grading.py)

### 统一交付文档（4 个）

- [QA.zh-CN.md](QA.zh-CN.md)
- [README.md](README.md)
- [TEAM_HANDOFF.md](TEAM_HANDOFF.md)
- [ieee-final-report.tex](ieee-final-report.tex)

### 人工诊断评估（5 个）

- [diagnosis-evaluation/PROTOCOL.md](diagnosis-evaluation/PROTOCOL.md)
- [diagnosis-evaluation/RUBRIC.md](diagnosis-evaluation/RUBRIC.md)
- [diagnosis-evaluation/blank/R1.csv](diagnosis-evaluation/blank/R1.csv)
- [diagnosis-evaluation/blank/R2.csv](diagnosis-evaluation/blank/R2.csv)
- [diagnosis-evaluation/evaluate.py](diagnosis-evaluation/evaluate.py)
