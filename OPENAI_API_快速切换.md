# OpenAI API 快速使用指南

> **更新**: OpenAI API 现在是默认选项！

## 🚀 快速开始（默认使用 OpenAI API）

### 方法 1: 环境变量（最简单）

```bash
export OPENAI_API_KEY=sk-your-openai-key
python inference_llm.py
```

### 方法 2: 命令行参数

```bash
python inference_llm.py \
    --llm-api-key sk-your-openai-key \
    --model gpt-3.5-turbo
```

### 方法 3: 明确指定 OpenAI（可选）

```bash
python inference_llm.py \
    --llm-client-type openai \
    --llm-api-key sk-your-openai-key
```

---

## 🔄 切换到 New-API

如果仍想使用 New-API:

```bash
python inference_llm.py \
    --llm-client-type newapi \
    --llm-api-key sk-your-newapi-key
```

---

## 📊 参数对比

| 参数 | OpenAI API (默认) | New-API |
|------|------------------|---------|
| `--llm-client-type` | `openai` (默认) | `newapi` |
| `--llm-api-key` | OpenAI Key | New-API Key |
| `--llm-api-url` | `https://api.openai.com/v1` (默认) | `http://localhost:3000/v1` (默认) |
| 环境变量 | `OPENAI_API_KEY` | `NEW_API_KEY` |

---

## ⚡ 最简单的使用方式

```bash
# 设置环境变量（一次性）
export OPENAI_API_KEY=sk-your-openai-key

# 直接运行（默认使用 OpenAI API）
python inference_llm.py
```

---

## 📝 完整文档

详细说明请查看: `1205-1.md`

