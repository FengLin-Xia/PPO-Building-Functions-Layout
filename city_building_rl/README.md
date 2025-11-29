# 建筑功能分层强化学习系统

一个支持城市建筑垂直功能布局的强化学习环境，实现多建筑楼层功能决策、主功能约束、各种奖励规则等功能。

## 功能特性

- ✅ 多建筑楼层功能决策
- ✅ 主功能约束（占比>0.5）
- ✅ 底-中-顶层功能偏好奖励
- ✅ 局部连续性奖励（≤4层）
- ✅ 车站层水平对齐奖励
- ✅ 完整配置驱动（YAML）
- ✅ gym-like环境接口

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

```python
from city_building_rl import BuildingEnv

# 创建环境
env = BuildingEnv(seed=42)

# 运行一个episode
obs = env.reset()
done = False

while not done:
    action = env.action_space.sample()  # 随机策略
    obs, reward, done, info = env.step(action)
    print(f"奖励: {reward:.2f}, 信息: {info}")

env.render()  # 显示最终状态
```

## 运行示例

```bash
cd city_building_rl
python main_example.py
```

## 项目结构

```
city_building_rl/
  config/
    config.yaml      # 配置文件
    loader.py        # 配置加载器
  core/
    types.py         # 核心数据类型
    building_state.py # 建筑状态管理
  reward/
    base.py          # 奖励规则基类
    rules.py         # 具体奖励规则
    engine.py        # 奖励引擎
  envs/
    building_env.py  # gym环境
  main_example.py    # 示例程序
```

## 配置说明

所有规则参数都在 `config/config.yaml` 中配置，包括：
- 主功能类型映射
- 分层功能启用/禁用
- 奖励权重
- 环境参数

## 核心概念

### 主功能类型（建筑级别）
- EDU（教育）: 0-2
- IND（工业）: 3-5
- RES（居住）: 6-8
- RND（研发）: 9-11

### 分层功能类型（楼层级）
- 13: 零售
- 14: 公共空间
- 15: 办公
- 16: 绿地
- 17: 车站

### 奖励规则
- 零售/公共空间：靠地面加分、靠车站加分
- 办公：非底层奖励
- 绿地：顶层奖励、邻车站层奖励
- 车站：非底层、水平对齐奖励
- 主功能占比<0.5：大惩罚
- 连续段奖励（≤4层）

## 许可证

MIT License

