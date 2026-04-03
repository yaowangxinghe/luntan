"""
FastAPI 应用主入口
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import logging

from config.settings import settings
from app.db import init_db
from app.api.auth import router as auth_router
from app.api.posts import router as posts_router
from app.api.comments import router as comments_router
from app.api.notifications import router as notifications_router
from app.api.files import router as files_router

# 配置日志
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用"""
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="公司内部论坛系统 API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )
    
    # 配置 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由
    app.include_router(auth_router, prefix=settings.API_PREFIX)
    app.include_router(posts_router, prefix=settings.API_PREFIX)
    app.include_router(comments_router, prefix=settings.API_PREFIX)
    app.include_router(notifications_router, prefix=settings.API_PREFIX)
    app.include_router(files_router, prefix=settings.API_PREFIX)
    
    # 全局异常处理
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"全局异常：{exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "message": "服务器内部错误",
                "detail": str(exc) if settings.DEBUG else None
            }
        )
    
    # 启动静态文件服务
    from fastapi.staticfiles import StaticFiles
    import os
    
    # 创建 static 目录
    os.makedirs("./static", exist_ok=True)
    app.mount("/static", StaticFiles(directory="./static"), name="static")
    
    # 启动事件
    @app.on_event("startup")
    async def startup_event():
        logger.info(f"应用启动：{settings.APP_NAME} v{settings.APP_VERSION}")
        logger.info(f"调试模式：{settings.DEBUG}")
        # 初始化数据库（开发环境）
        if settings.DEBUG:
            try:
                init_db()
                logger.info("数据库初始化完成")
            except Exception as e:
                logger.warning(f"数据库初始化失败：{e}")
    
    # 关闭事件
    @app.on_event("shutdown")
    async def shutdown_event():
        logger.info("应用关闭")
    
    # 健康检查
    @app.get("/health", tags=["健康检查"])
    async def health_check():
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.APP_VERSION
        }
    
    # 根路径
    @app.get("/", tags=["根路径"])
    async def root():
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": "/health"
        }
    
    # 前端页面服务
    from fastapi.responses import FileResponse
    
    @app.get("/frontend", tags=["前端页面"])
    @app.get("/frontend/", tags=["前端页面"])
    async def serve_frontend():
        """提供前端首页"""
        frontend_path = os.path.join(os.path.dirname(__file__), "../../frontend/index.html")
        if os.path.exists(frontend_path):
            return FileResponse(frontend_path)
        return {"message": "Frontend not found", "hint": "Place index.html in /frontend directory"}
    
    return app


# 创建应用实例
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
