# Task 7 学习说明

## 从一条测量到一个可发表的 verdict

以 `lb_opamp_47_9` 为例，规格给出三档供电和三档温度，预期有九个不同的键。先验证 evaluator 确实返回了这九个键，再逐点检查公开指标。H1 检查其中八个非 nominal 点；H3 从 1.89 V、27 °C 的日志取电流；H4 的最差 slew 要有九个点的读数才能确定。一个角落缺少日志时，即使九份公开指标都通过，也不能给该电路完整的隐藏通过判定。没有某项适用探针的电路会留下明确的 applicable 标记。

`graded/electrical-grade.json` 在解析诊断前原子写入。诊断文件按行处理，行号和错误保存在 `diagnosis_errors`。缺失输入和无效提交是可评价失败；grader 超时、损坏的 evaluator 结果或基础设施异常通常留下空电气判定和具体原因。agent 超时后，最后一个有资格的网表仍接受独立评分。若 agent 在提交前异常退出，起始网表的电气检查点可保留，实验行同时反映 agent 失败。

## 候选与调用如何计数

初始故障网表是 ID 0。一次正式提交包含 DUT 和参数两个文件，harness 将文件长度和内容一起做 SHA-256，并把完整字节写入事务账本，再分配 ID 1–5。诊断条数、agent 自报 edits 和公开计数文件都不能增加名额。拒绝第六次提交后，最后一个已接受的候选仍然有效。

例如 B 先测 ID 0，再提交并测量 ID 1。此时已有 1 个新候选、2 次仿真，还可以提交 4 个候选、调用 3 次仿真。重复测 ID 1 会被拒绝。两个请求同时竞争最后一个名额时，SQLite 事务只允许其中一个成功。票据绑定预约时的两份文件，即使后来提交了新的网表，旧预约也只能测旧快照。A 可以提交和接受最终电气评分，反馈仿真的配额为零。

模型使用 `read_task`、`submit_candidate` 和条件允许时的 `simulate`。读写范围由 harness 工具本身固定。机主直接运行 Python 并拥有仓库和数据库的操作系统权限，属于受信任环境；这套机制面向实验中的 agent 工具边界。

## 读一份新结果

1. 用 `*.schedule.json` 核对原计划，用最终结果的 `rows` 核对每个电路、实例、条件、agent 和 trial 的终态。JSONL 是按尝试追加的日志，重试后同一身份可能有多行。
2. 查看 `accounting` 和 `accounting_by_condition`。例如四项任务中有一个通过、一个缺提交、一个 grader 超时、一个因批次停止没有执行，则 scheduled=4、evaluable=2、verified=1、unresolved=2、infrastructure_failure=1。两种比例分别为 1/4 和 1/2。基础设施失败包含在未决数内。
3. 在每个 run 的 `candidate-history.json` 看提交、拒绝、测量和最终 ID；用 `graded/electrical-grade.json` 核对评分与哈希。工作目录归档旁的 `.workspace-candidates.sqlite` 保留完整候选字节。评分细节与诊断错误分开读取。
4. 小组仍需确定论文的主分母。历史 Trial 1 数据、统计及昨晚的原始证据均按原版本解释。

## 离线复测

在仓库根目录执行。第一套命令会忠实报告历史断言与新协议的差异。

```bash
mkdir -p .local/harness-7/tmp
export TMPDIR="$PWD/.local/harness-7/tmp"
python3 -B -m unittest discover -s contributions/jingshu/grader-regression-tests -v
python3 -B -m unittest discover -s dataset-build/stage5-eval/tests -p test_harness_inputs.py -v
python3 -B -m unittest discover -s dataset-build/stage5-eval/tests -p test_task7.py -v
```

[英文变更与逐类失败解释](TASK7-CHANGELOG.md) · [Saunak 的真实 Oracle 命令和验收标准](ORACLE-CHECK.md)
