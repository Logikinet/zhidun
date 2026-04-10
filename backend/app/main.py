from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from app.config.database import engine, Base
from app.api.v1.routes import router as api_v1_router
from app.api.v2.routes import router as api_v2_router
from app import models  # noqa: F401
from app.core.logger import logger

# 加载环境变量
load_dotenv()


SCHEMA_NAME_MAP = {
    "BatchScanRequest": "批量文本检测请求",
    "Body_scan_file_api_v1_scan_file_post": "文件检测请求体",
    "HTTPValidationError": "HTTP校验错误",
    "LoginRequest": "登录请求",
    "RegisterRequest": "注册请求",
    "ReportDetailOut": "报告详情响应",
    "ReportListItemOut": "报告列表项响应",
    "ReportStatsOut": "报告统计响应",
    "RuleHitOut": "规则命中项",
    "ScanReportOut": "检测报告响应",
    "TextScanRequest": "文本检测请求",
    "TokenOut": "登录令牌响应",
    "UserOut": "用户信息响应",
    "ValidationError": "字段校验错误",
}

SECURITY_NAME_MAP = {
    "HTTPBearer": "令牌认证",
}


def _replace_schema_refs(obj, name_map: dict[str, str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "$ref" and isinstance(v, str) and v.startswith("#/components/schemas/"):
                old_name = v.split("/")[-1]
                new_name = name_map.get(old_name, old_name)
                obj[k] = f"#/components/schemas/{new_name}"
            else:
                _replace_schema_refs(v, name_map)
    elif isinstance(obj, list):
        for item in obj:
            _replace_schema_refs(item, name_map)


def _replace_security_scheme_names(obj, name_map: dict[str, str]) -> None:
    if isinstance(obj, dict):
        if "security" in obj and isinstance(obj["security"], list):
            for requirement in obj["security"]:
                if isinstance(requirement, dict):
                    for old_name, new_name in name_map.items():
                        if old_name in requirement:
                            requirement[new_name] = requirement.pop(old_name)
        for value in obj.values():
            _replace_security_scheme_names(value, name_map)
    elif isinstance(obj, list):
        for item in obj:
            _replace_security_scheme_names(item, name_map)


def _inject_docs_i18n_script(html: str) -> str:
    script = """
<script>
(() => {
  const textMap = {
    "Schemas": "数据模型",
    "Expand all": "展开全部",
    "Available authorizations": "可用授权",
    "Authorize": "授权",
    "Close": "关闭",
    "Value:": "令牌值：",
    "Example Value": "示例值",
    "Request body": "请求体",
    "Responses": "响应",
    "Parameters": "参数",
    "Execute": "执行",
    "Cancel": "取消",
    "Try it out": "在线调试",
    "Clear": "清空",
    "No links": "无关联链接",
    "object": "对象",
    "No parameters": "无参数",
    "Successful Response": "请求成功",
    "Code": "状态码",
    "Description": "说明",
    "Links": "链接",
    "Media type": "媒体类型",
    "Controls Accept header.": "用于控制 Accept 请求头。",
    "Undocumented": "未文档化",
    "Default Response": "默认响应"
  };

  const replaceText = () => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const raw = node.nodeValue;
      if (!raw) continue;
      let next = raw;
      for (const [en, zh] of Object.entries(textMap)) {
        if (next.includes(en)) {
          next = next.split(en).join(zh);
        }
      }
      if (next !== raw) {
        node.nodeValue = next;
      }
    }
  };

  const replaceAuthInputTitle = () => {
    document.querySelectorAll(".auth-container h4").forEach((el) => {
      if (el.textContent && el.textContent.includes("令牌认证")) return;
      if (el.textContent && el.textContent.includes("HTTPBearer")) {
        el.textContent = "令牌认证 (http, Bearer)";
      }
    });
  };

  const run = () => {
    replaceText();
    replaceAuthInputTitle();
  };

  const observer = new MutationObserver(run);
  observer.observe(document.documentElement, { childList: true, subtree: true });
  run();
})();
</script>
"""
    return html.replace("</body>", script + "</body>")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时的操作
    logger.info("正在初始化数据库...")
    Base.metadata.create_all(bind=engine)
    
    # 确保上传目录存在
    upload_dir = os.getenv("UPLOAD_DIR", "./uploads")
    os.makedirs(upload_dir, exist_ok=True)
    
    logger.info("应用启动完成")
    yield
    # 关闭时的操作
    logger.info("应用关闭")


# 创建 FastAPI 实例
openapi_tags = [
    {"name": "认证", "description": "用户注册、登录和身份信息接口"},
    {"name": "检测", "description": "文本、文件、批量内容的风险检测接口"},
    {"name": "报告", "description": "报告查询、详情和统计接口"},
    {"name": "系统", "description": "系统运行状态与版本检查接口"},
]

app = FastAPI(
    title="智审盾 - 网络敏感信息智能审核系统",
    description="用于智能检测和脱敏处理文档中的敏感信息",
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=openapi_tags,
    docs_url=None,
    redoc_url=None,
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=openapi_tags,
    )
    components = openapi_schema.get("components", {})
    schemas = components.get("schemas", {})
    rename_map = {old: new for old, new in SCHEMA_NAME_MAP.items() if old in schemas}

    if rename_map:
        _replace_schema_refs(openapi_schema, rename_map)
        localized_schemas = {}
        for old_name, schema in schemas.items():
            new_name = rename_map.get(old_name, old_name)
            if isinstance(schema, dict) and schema.get("title") in {None, old_name}:
                schema["title"] = new_name
            localized_schemas[new_name] = schema
        components["schemas"] = localized_schemas

    security_schemes = components.get("securitySchemes", {})
    if security_schemes:
        localized_security = {}
        for old_name, scheme in security_schemes.items():
            new_name = SECURITY_NAME_MAP.get(old_name, old_name)
            if isinstance(scheme, dict) and new_name == "令牌认证":
                scheme["description"] = "请输入 JWT 访问令牌（无需添加 Bearer 前缀）。"
            localized_security[new_name] = scheme
        components["securitySchemes"] = localized_security
        _replace_security_scheme_names(openapi_schema, SECURITY_NAME_MAP)

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# 设置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应更具体
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含 API 路由
app.include_router(api_v1_router, prefix="/api/v1")
app.include_router(api_v2_router, prefix="/api/v2")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_docs():
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - 中文接口文档",
        swagger_ui_parameters={
            "docExpansion": "list",
            "defaultModelsExpandDepth": 1,
            "displayRequestDuration": True,
        },
    )
    content = html.body.decode("utf-8")
    return HTMLResponse(_inject_docs_i18n_script(content))


@app.get("/", tags=["系统"], summary="根路径", description="返回服务状态说明。")
async def root():
    return {"message": "智审盾 API 服务已启动", "status": "ok"}


@app.get("/health", tags=["系统"], summary="健康检查", description="用于探活和部署健康探测。")
async def health_check():
    return {"status": "healthy", "service": "zhishen-dun-backend"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("DEBUG", "False") == "True"
    )
