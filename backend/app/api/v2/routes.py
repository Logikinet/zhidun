from fastapi import APIRouter

router = APIRouter()


@router.get("/ping", tags=["系统"], summary="v2 连通测试", description="用于验证 v2 API 扩展入口是否可访问。")
async def ping_v2():
    return {
        "message": "pong",
        "api_version": "v2",
        "capabilities": ["provider_switch", "prompt_template", "batch_ready"],
    }
