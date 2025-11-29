# 推理脚本使用说明

**文件**: `inference_ppo.py`  
**功能**: 使用训练好的PPO模型进行推理并输出动作序列

---

## 📋 基本使用

### 1. 基本命令

```bash
python inference_ppo.py --model ppo_building_final.zip
```

这会：
- 加载模型 `ppo_building_final.zip`
- 使用默认配置
- 运行一个完整的episode
- 输出动作文件到 `inference_output/ppo_building_final_<timestamp>/`

### 2. 指定输出目录

```bash
python inference_ppo.py --model ppo_building_final.zip --output-dir my_results
```

### 3. 指定配置文件

```bash
python inference_ppo.py --model ppo_building_final.zip --config path/to/config.yaml
```

### 4. 设置随机种子（保证可复现）

```bash
python inference_ppo.py --model ppo_building_final.zip --seed 42
```

### 5. 显示环境渲染

```bash
python inference_ppo.py --model ppo_building_final.zip --render
```

---

## 📊 输出内容

### 输出目录结构

```
inference_output/
  └── ppo_building_final_20251118_143022/
      ├── actions_month_01.txt
      ├── actions_month_02.txt
      ├── ...
      ├── actions_month_62.txt
      └── inference_summary.txt
```

### 动作文件格式

每个 `actions_month_MM.txt` 文件包含该月份的所有动作，格式为：
```
a(x,y,z)b, a(x,y,z)b, ...
```

例如：
```
13(10.5,20.3,1)0.0, 15(10.5,20.3,2)0.0, 17(15.2,25.1,1)0.0
```

### 摘要文件

`inference_summary.txt` 包含推理的详细信息：
- 使用的模型路径
- 配置文件路径
- 随机种子
- 总步数
- 总奖励
- 最终月份
- 输出文件数量

---

## 🔧 命令行参数

| 参数 | 必需 | 说明 | 默认值 |
|------|------|------|--------|
| `--model` | ✅ | 训练好的模型文件路径 | - |
| `--config` | ❌ | 配置文件路径 | 使用默认config.yaml |
| `--output-dir` | ❌ | 输出目录 | `inference_output/<model_name>_<timestamp>` |
| `--seed` | ❌ | 随机种子 | None |
| `--deterministic` | ❌ | 使用确定性策略 | True |
| `--render` | ❌ | 显示环境渲染 | False |

---

## 💡 使用场景

### 场景1：评估训练好的模型

```bash
# 运行推理，查看模型性能
python inference_ppo.py --model ppo_building_final.zip

# 查看输出目录中的动作文件和摘要
cat inference_output/ppo_building_final_*/inference_summary.txt
```

### 场景2：对比不同模型

```bash
# 推理模型A
python inference_ppo.py --model model_a.zip --output-dir results/model_a

# 推理模型B
python inference_ppo.py --model model_b.zip --output-dir results/model_b

# 对比两个结果目录
```

### 场景3：生成可复现的结果

```bash
# 使用固定种子，确保结果可复现
python inference_ppo.py --model ppo_building_final.zip --seed 42 --output-dir results/reproducible
```

### 场景4：调试和可视化

```bash
# 启用渲染，查看推理过程
python inference_ppo.py --model ppo_building_final.zip --render
```

---

## ⚠️ 注意事项

1. **模型文件必须存在**：确保模型文件路径正确
2. **配置文件兼容性**：推理时使用的配置应该与训练时一致（或兼容）
3. **输出目录**：如果输出目录已存在，会覆盖其中的文件
4. **确定性策略**：默认使用确定性策略，结果可复现

---

## 🔄 与训练脚本的区别

| 特性 | 训练脚本 (`train_ppo.py`) | 推理脚本 (`inference_ppo.py`) |
|------|-------------------------|---------------------------|
| **目的** | 训练模型 | 使用模型推理 |
| **策略** | 探索+利用 | 确定性策略 |
| **输出** | 不输出动作文件 | 输出动作文件 |
| **环境模式** | `mode="training"` | `mode="inference"` |
| **输出目录** | 无 | `inference_output/` |

---

## 📝 示例输出

```
Loading model from: ppo_building_final.zip
Model loaded successfully
Output directory: inference_output/ppo_building_final_20251118_143022

============================================================
Starting inference...
============================================================
Step   10 | Month  0 | Action 10/6 | Reward:    1.00 | Total:    10.00
Step   20 | Month  1 | Action  4/6 | Reward:    0.80 | Total:    18.00
...
Step 1116 | Month 61 | Action  6/6 | Reward:    1.20 | Total:  1234.56

============================================================
Inference completed!
============================================================
Total steps: 1116
Total reward: 1234.56
Final month: 62
Output directory: inference_output/ppo_building_final_20251118_143022

Generated 62 action files:
  - actions_month_01.txt
  - actions_month_02.txt
  ...
  - actions_month_62.txt

Summary saved to: inference_summary.txt

[OK] Inference completed successfully!
```

---

**文档版本**: 1.0  
**最后更新**: 2025-11-18

