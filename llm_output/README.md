# LLM Actor-Reflection 推理输出目录

此目录用于存储LLM Actor-Reflection方法的推理输出结果。

## 输出结构

每次推理会在 `llm_output/llm_actor_<timestamp>/` 目录下生成：

```
llm_actor_20251202_123456/
├── actions_month_01.txt          # 第1个月的动作序列
├── actions_month_02.txt          # 第2个月的动作序列
├── ...
├── rewards_month_01.txt          # 第1个月的奖励明细
├── rewards_month_02.txt          # 第2个月的奖励明细
├── ...
├── rewards_episode_end.txt       # Episode结束时的奖励
├── inference_summary.txt         # 推理摘要信息
└── ...
```

## 文件格式

输出文件格式与PPO推理输出相同，便于对比分析。

- `actions_month_*.txt`: 动作序列文件
- `rewards_month_*.txt`: 月度奖励明细
- `rewards_episode_end.txt`: Episode结束奖励
- `inference_summary.txt`: 推理摘要（总奖励、步数等）

## 使用

运行推理：

```bash
python inference_llm.py \
    --llm-api-url http://localhost:3000/v1 \
    --llm-api-key sk-xxxxx... \
    --model gpt-3.5-turbo \
    --seed 42
```

输出会自动保存到此目录下。



