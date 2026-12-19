# RAG 项目

## 启动后端

首次使用先完成以下配置。

根据 `server/.env.example` 配置 `server/.env`

自己根据显卡更改 `server/pyproject.toml` 中 pytorch 版本或使用 CPU 版，并安装依赖
```bash
cd server
uv sync
```

启动 docker（在 server 目录下）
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
cd server/src
uv run uvicorn main:app
```

服务运行在 http://localhost:8000。

## 启动前端

```bash
cd front
npm install
npm run dev
```

浏览器访问 http://localhost:5173。接口经 vite 代理转发到 localhost:8000，需先启动后端。
