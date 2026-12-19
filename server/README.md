# RAG 项目后端

## 快速开始
根据 `.env.example` 配置 `.env`

自己根据显卡更改 `pyproject.toml` 中 pytorch 版本或使用 CPU 版，并安装依赖
```bash
uv sync
```

启动 docker
```bash
docker compose up -d
```

下载 minerU 模型到本地

 `~/.mineru/config.yaml` 可以指定本地模型目录
```yaml
model:
  base_dir: F:/rag-project/server/models
```

```bash
mineru-models-download MinerU-4_models_torch -s modelscope
mineru-models-download MinerU2.5-Pro-2605-1.2B-GGUF -s modelscope
```

下载 bge-m3 模型到本地
```bash
git clone https://www.modelscope.cn/BAAI/bge-m3.git
```

启动服务
```bash
uvicorn main:app
```