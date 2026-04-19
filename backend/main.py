from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from jinja2 import Environment, FileSystemLoader
import os
import uuid
import shutil
import subprocess
from pypdf import PdfReader

app = FastAPI()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = os.path.join(BASE_DIR, "workspace")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
os.makedirs(WORK_DIR, exist_ok=True)
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))

def latex_escape(s: str) -> str:
    if s is None:
        return ""
    replacements = {
        "\\": "\\\\",
        "%": "\\%",
        "$": "\\$",
        "#": "\\#",
        "_": "\\_",
        "{": "\\{",
        "}": "\\}",
        "~": "\\textasciitilde{}",
        "^": "\\textasciicircum{}",
        "&": "\\&",
    }
    out = s
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out

env.filters['latex_escape'] = latex_escape


@app.get("/", response_class=HTMLResponse)
async def index():
    return """
    <html>
      <head><title>Paper Converter Prototype</title></head>
      <body>
        <h2>上传可检索 PDF（演示）</h2>
        <form action="/upload" enctype="multipart/form-data" method="post">
          <input name="file" type="file" accept="application/pdf" />
          <input type="submit" value="Upload" />
        </form>
        <p>上传后会生成 `.tex`（可下载）并尝试调用本地 `tectonic` 或 `xelatex` 渲染 PDF（如可用）。</p>
      </body>
    </html>
    """


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    import traceback

    task_id = uuid.uuid4().hex
    task_dir = os.path.join(WORK_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    input_path = os.path.join(task_dir, file.filename)
    with open(input_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        # 提取文本（按页）
        reader = PdfReader(input_path)
        pages = [p.extract_text() or "" for p in reader.pages]

        # 渲染为 LaTeX（使用简单模板）
        template = env.get_template("template.tex.jinja")
        tex_content = template.render(title=file.filename, pages=pages)
        tex_path = os.path.join(task_dir, "output.tex")
        with open(tex_path, "w", encoding="utf-8") as tf:
            tf.write(tex_content)

        # 尝试使用 tectonic 或 xelatex 生成 PDF
        pdf_path = os.path.join(task_dir, "output.pdf")
        rendered = False
        try:
            subprocess.run(["tectonic", tex_path, "--outdir", task_dir], check=True, timeout=60)
            candidate = tex_path.replace('.tex', '.pdf')
            if os.path.exists(candidate):
                shutil.move(candidate, pdf_path)
                rendered = True
        except Exception:
            try:
                subprocess.run(["xelatex", "-output-directory", task_dir, tex_path], check=True, timeout=120)
                candidate = tex_path.replace('.tex', '.pdf')
                if os.path.exists(candidate):
                    shutil.move(candidate, pdf_path)
                    rendered = True
            except Exception:
                rendered = False

        return {
            "id": task_id,
            "tex_download": f"/download/{task_id}/output.tex",
            "pdf_download": f"/download/{task_id}/output.pdf" if rendered else None,
            "rendered": rendered,
        }
    except Exception as e:
        tb = traceback.format_exc()
        err_path = os.path.join(task_dir, "error.log")
        with open(err_path, "w", encoding="utf-8") as ef:
            ef.write(tb)
        return {"error": str(e), "task_id": task_id, "error_log": f"/download/{task_id}/error.log"}


@app.get("/download/{task_id}/{filename}")
async def download(task_id: str, filename: str):
    path = os.path.join(WORK_DIR, task_id, filename)
    if os.path.exists(path):
        return FileResponse(path, filename=filename)
    return {"error": "file not found"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
