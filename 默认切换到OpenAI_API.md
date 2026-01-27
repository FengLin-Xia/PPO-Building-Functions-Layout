# 默认切换到 OpenAI API

## ✅ 已完成的改动

### 1. 修改默认客户端类型

**文件**: `inference_llm.py`

- ✅ 将 `--llm-client-type` 的默认值从 `"newapi"` 改为 `"openai"`
- ✅ 更新了帮助信息，明确说明 OpenAI API 是默认选项

### 2. 更新文档

- ✅ 更新 `1205-1.md`，记录此次改动
- ✅ 更新 `OPENAI_API_快速切换.md`，反映新的默认设置

---

## 🚀 现在可以直接使用

### 最简单的方式：

```bash
# 1. 设置环境变量（只需一次）
export OPENAI_API_KEY=sk-your-openai-key

# 2. 直接运行（默认使用 OpenAI API）
python inference_llm.py
```

### 或者直接传参数：

```bash
python inference_llm.py --llm-api-key sk-your-openai-key
```

---

## 📊 改动对比

| 项目 | 之前 | 现在 |
|------|------|------|
| **默认客户端** | New-API | OpenAI API ✅ |
| **默认 URL** | `http://localhost:3000/v1` | `https://api.openai.com/v1` ✅ |
| **环境变量** | `NEW_API_KEY` | `OPENAI_API_KEY` ✅ |
| **是否需要服务** | 需要部署 New-API | 不需要 ✅ |

---

## ⚙️ 仍然支持 New-API

如果需要使用 New-API，只需指定：

```bash
python inference_llm.py \
    --llm-client-type newapi \
    --llm-api-key sk-your-newapi-key
```

---

## 🎯 优势

1. ✅ **更简单**：无需部署 New-API 服务
2. ✅ **更直接**：直接调用 OpenAI API
3. ✅ **更稳定**：减少中间环节
4. ✅ **向后兼容**：仍支持 New-API

---

**更新日期**: 2025-12-05

