# Paper Converter — 原型

此仓库包含一个最小可运行的原型：

- 后端：FastAPI（`backend/main.py`）
- 模板：`backend/templates/template.tex.jinja`
- 依赖：`requirements.txt`

功能：上传可检索 PDF，提取每页文本，渲染到简单 LaTeX 模板，生成 `.tex` 并尝试使用 `tectonic` 或 `xelatex` 渲染为 PDF（如本机可用）。

快速上手（Windows PowerShell）：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd backend
uvicorn main:app --reload --port 8000
```

打开浏览器访问 http://127.0.0.1:8000 并上传 PDF 测试。上传后会返回可下载的 `.tex`（以及如果渲染成功的 `.pdf`）。

注意：本原型仅为演示解析与渲染流程的最小实现，后续将集成 GROBID、引用校验、对话式 LLM 编辑、页面校正 UI、向量索引等功能。
