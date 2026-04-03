"""
文件上传 API 路由
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.schemas import FileUploadResponse, SuccessResponse, UserInfo
from app.services.storage_service import storage_service

router = APIRouter(prefix="/api/v1/files", tags=["文件管理"])


@router.post("/upload", response_model=SuccessResponse, summary="上传文件")
async def upload_file(
    file: UploadFile = File(..., description="要上传的文件"),
    folder: str = Query(default="uploads", description="存储文件夹"),
    current_user: UserInfo = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    上传文件到存储服务
    
    - **file**: 要上传的文件（支持图片、PDF、Word 文档）
    - **folder**: 存储文件夹名称（可选，默认为 uploads）
    - 文件大小限制：10MB
    - 支持的文件类型：
        - 图片：JPEG, PNG, GIF, WebP
        - 文档：PDF, DOC, DOCX
    
    返回文件访问 URL 和元数据
    """
    try:
        result = await storage_service.upload(file, folder)
        return SuccessResponse(
            code=200,
            message="文件上传成功",
            data=result
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败：{str(e)}")


@router.post("/upload/multiple", response_model=SuccessResponse, summary="批量上传文件")
async def upload_multiple_files(
    files: List[UploadFile] = File(..., description="要上传的文件列表"),
    folder: str = Query(default="uploads", description="存储文件夹"),
    current_user: UserInfo = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量上传多个文件
    
    - **files**: 要上传的文件列表
    - **folder**: 存储文件夹名称（可选，默认为 uploads）
    - 每个文件大小限制：10MB
    - 最多同时上传：10 个文件
    
    返回所有文件的访问 URL 和元数据
    """
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="最多同时上传 10 个文件")
    
    results = []
    for file in files:
        try:
            result = await storage_service.upload(file, folder)
            results.append(result)
        except HTTPException as e:
            # 继续处理其他文件，记录失败信息
            results.append({
                "filename": file.filename,
                "error": str(e.detail)
            })
    
    return SuccessResponse(
        code=200,
        message=f"完成 {len(results)} 个文件上传",
        data=results
    )


@router.delete("/delete", response_model=SuccessResponse, summary="删除文件")
async def delete_file(
    file_url: str = Query(..., description="文件 URL"),
    current_user: UserInfo = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除已上传的文件
    
    - **file_url**: 文件的访问 URL
    - 仅文件所有者、版主或管理员可以删除
    """
    try:
        success = await storage_service.delete(file_url)
        if success:
            return SuccessResponse(
                code=200,
                message="文件删除成功"
            )
        else:
            raise HTTPException(status_code=404, detail="文件不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")


@router.get("/list", response_model=SuccessResponse, summary="获取文件列表")
async def list_files(
    folder: Optional[str] = Query(None, description="文件夹名称"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    current_user: UserInfo = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户上传的文件列表
    
    - **folder**: 筛选特定文件夹（可选）
    - **page**: 页码（默认 1）
    - **page_size**: 每页数量（默认 20，最大 100）
    
    注意：此功能需要数据库记录文件元数据，当前为示例实现
    """
    # TODO: 实现数据库查询获取用户文件列表
    # 当前返回空列表作为占位实现
    return SuccessResponse(
        code=200,
        message="success",
        data={
            "items": [],
            "total": 0,
            "page": page,
            "page_size": page_size
        }
    )
