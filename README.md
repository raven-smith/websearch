# Coze Web Search Plugin

这是一个可导入 Coze 的联网搜索插件模板，包含：

- `openapi.yaml`：导入 Coze 的 OpenAPI 描述文件
- `app.py`：FastAPI 后端服务
- `requirements.txt`：Python 依赖
- `.env.example`：环境变量示例
- `Dockerfile`：Docker 部署文件

## 一、先理解“公网地址”是什么

Coze 不能访问你电脑上的 `localhost` 或 `127.0.0.1`。你需要把这个 FastAPI 服务部署到云平台，部署成功后会得到一个 HTTPS 地址，例如：

```text
https://coze-web-search-plugin.onrender.com
```

这个地址就是 `openapi.yaml` 里面要填写的 `servers.url`。

## 二、准备搜索 API Key

默认使用 Serper：

```env
SEARCH_PROVIDER=serper
SERPER_API_KEY=你的 Serper API Key
PLUGIN_API_KEY=你自己生成的随机密钥
```

也可以改用 Tavily：

```env
SEARCH_PROVIDER=tavily
TAVILY_API_KEY=你的 Tavily API Key
PLUGIN_API_KEY=你自己生成的随机密钥
```

`PLUGIN_API_KEY` 是你自己设置的一串密钥，用于保护接口，建议设置复杂一点，例如：

```text
coze-search-2026-xf2685411-随机字符
```

## 三、推荐方式：部署到 Render

### 1. 创建 GitHub 仓库

把本文件夹里的所有文件上传到一个新的 GitHub 仓库，例如：

```text
coze-web-search-plugin
```

仓库根目录应包含：

```text
app.py
openapi.yaml
requirements.txt
Dockerfile
.env.example
README.md
```

### 2. 在 Render 创建 Web Service

进入 Render 后：

```text
New → Web Service → Connect GitHub Repository
```

配置建议：

```text
Language / Runtime: Docker
Branch: main
Dockerfile Path: Dockerfile
Health Check Path: /health
```

### 3. 添加环境变量

在 Render 的 Environment Variables 中添加：

```env
SEARCH_PROVIDER=serper
SERPER_API_KEY=你的 Serper API Key
PLUGIN_API_KEY=你自己设置的接口密钥
SERPER_GL=cn
SERPER_HL=zh-cn
```

如果使用 Tavily，则改成：

```env
SEARCH_PROVIDER=tavily
TAVILY_API_KEY=你的 Tavily API Key
PLUGIN_API_KEY=你自己设置的接口密钥
```

### 4. 部署并测试

部署成功后，Render 会给你一个地址，例如：

```text
https://coze-web-search-plugin.onrender.com
```

先访问：

```text
https://coze-web-search-plugin.onrender.com/health
```

看到下面内容说明服务正常：

```json
{"status":"ok"}
```

然后测试搜索接口：

```bash
curl -X POST https://你的Render地址/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: 你设置的 PLUGIN_API_KEY" \
  -d '{"query":"中国碳交易市场最新政策","num_results":5,"freshness":"month"}'
```

## 四、修改 openapi.yaml

把：

```yaml
servers:
  - url: https://YOUR_DEPLOYED_DOMAIN.com
```

改成你的真实部署地址，例如：

```yaml
servers:
  - url: https://coze-web-search-plugin.onrender.com
```

注意不要在末尾加 `/search`，这里只填基础域名。

## 五、导入 Coze

1. 进入 Coze 工作空间。
2. 打开资源库或插件管理。
3. 新建插件，选择通过 JSON/YAML 文件导入。
4. 上传修改后的 `openapi.yaml`。
5. 如果开启了 `PLUGIN_API_KEY`，在插件鉴权中配置 Header：
   - Header 名称：`X-API-Key`
   - Header 值：你的 `PLUGIN_API_KEY`
6. 测试 `/search` 工具。
7. 发布插件后，在智能体中添加该插件。

## 六、本地运行测试

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

本地测试：

```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: 你设置的 PLUGIN_API_KEY" \
  -d '{"query":"中国碳交易市场最新政策","num_results":5,"freshness":"month"}'
```

## 七、Docker 本地运行

```bash
docker build -t coze-web-search-plugin .
docker run -p 8000:8000 \
  -e SEARCH_PROVIDER=serper \
  -e SERPER_API_KEY=你的 Serper API Key \
  -e PLUGIN_API_KEY=你自己生成的随机密钥 \
  coze-web-search-plugin
```

## 八、接口说明

POST `/search`

请求体：

```json
{
  "query": "搜索问题或关键词",
  "num_results": 5,
  "freshness": "month"
}
```

响应体：

```json
{
  "query": "搜索问题或关键词",
  "answer": "可选直接答案",
  "results": [
    {
      "title": "网页标题",
      "url": "网页地址",
      "snippet": "摘要",
      "source": "来源",
      "published_date": "发布时间"
    }
  ]
}
```
