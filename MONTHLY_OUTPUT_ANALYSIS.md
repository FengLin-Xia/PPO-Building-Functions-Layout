# 月度动作输出分析

**分析日期**: 2025-11-20

---

## 🔍 问题描述

推理时只生成了7个动作文件（月份28, 29, 44, 45, 46, 47, 48），而不是62个月都有输出。

---

## 📊 当前输出逻辑

### 动作记录逻辑

**文件**: `city_building_rl/envs/building_env_1117.py`

```python
def step(self, action):
    success, error_msg, z = self.action_executor.execute_action(slot_id, function_choice)
    
    if not success:
        # 动作失败，返回惩罚
        reward = -10.0
        info = {"error": error_msg, "success": False}
        # ❌ 不记录到 monthly_actions
    else:
        # ✅ 只有动作成功时才记录
        if slot:
            action_record = {...}
            if self.current_month not in self.monthly_actions:
                self.monthly_actions[self.current_month] = []
            self.monthly_actions[self.current_month].append(action_record)
```

### 文件输出逻辑

```python
def _start_new_month(self):
    # 输出当前月份的动作（在进入新月份之前）
    if self.mode == "inference" and self.current_month > 0 and self.current_month in self.monthly_actions:
        # ✅ 只有当 monthly_actions 中有该月份记录时才输出
        self._output_monthly_actions(self.current_month)
```

### 输出函数逻辑

```python
def _output_monthly_actions(self, month: int):
    if self.mode != "inference" or self.output_dir is None:
        return
    
    if month not in self.monthly_actions:
        return  # ❌ 如果月份不在 monthly_actions 中，直接返回，不输出文件
    
    actions = self.monthly_actions[month]
    # ... 输出逻辑 ...
```

---

## 🎯 问题根源

**核心问题**：只有**有成功动作的月份**才会输出文件。

**原因**：
1. 只有当动作成功时，才会记录到 `monthly_actions`
2. 只有当 `monthly_actions` 中有该月份记录时，才会输出文件
3. 如果某个月份所有动作都失败，`monthly_actions` 中就没有该月份，也就不会输出文件

**实际情况**：
- 模型只训练了1个episode，策略很差
- 很多动作失败（返回-10奖励）
- 只有7个月份有成功的动作，所以只输出了7个文件

---

## 💡 解决方案

### 方案A：输出所有月份（包括空月份）- 推荐

**优点**：
- 输出完整，便于对比和分析
- 可以清楚看到哪些月份没有动作
- 与输入文件格式一致（输入文件有62个月）

**实现**：
```python
def _start_new_month(self):
    # 输出当前月份的动作（即使为空也输出）
    if self.mode == "inference" and self.current_month > 0:
        self._output_monthly_actions(self.current_month)  # 移除条件检查

def _output_monthly_actions(self, month: int):
    if self.mode != "inference" or self.output_dir is None:
        return
    
    # 即使没有动作也输出空文件
    actions = self.monthly_actions.get(month, [])
    
    if not actions:
        # 空月份，输出空文件或空行
        output_line = ""
    else:
        # 有动作，正常输出
        output_line = ", ".join([...])
    
    # 保存文件
    output_file = self.output_dir / f"actions_month_{month:02d}.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(output_line + "\n")
```

### 方案B：在episode结束时输出所有月份

**优点**：
- 确保所有月份都有输出
- 逻辑清晰

**实现**：
```python
def output_all_monthly_actions(self):
    # 输出所有月份（1到current_month），包括空月份
    for month in range(1, self.current_month + 1):
        self._output_monthly_actions(month)
```

### 方案C：保持现状（只输出有动作的月份）

**优点**：
- 简洁，只输出有意义的月份
- 文件更少

**缺点**：
- 不完整，难以对比
- 与输入文件格式不一致

---

## 📋 建议

**推荐方案A**：输出所有月份（包括空月份）

**理由**：
1. **完整性**：与输入文件格式一致（输入有62个月）
2. **可对比性**：可以清楚看到哪些月份有动作，哪些没有
3. **便于分析**：可以分析动作分布情况
4. **符合预期**：用户期望看到所有月份的输出

---

## 🔧 实现细节

### 需要修改的地方

1. **`_start_new_month()`**：移除 `self.current_month in self.monthly_actions` 条件
2. **`_output_monthly_actions()`**：处理空月份的情况
3. **`output_all_monthly_actions()`**：确保输出所有月份

### 空月份处理

- 选项1：输出空文件（文件存在但内容为空）
- 选项2：输出空行（文件有一行空行）
- 选项3：输出注释（如 `# No actions this month`）

**推荐**：选项2（输出空行），保持格式一致性。

---

**文档版本**: 1.0  
**最后更新**: 2025-11-20

