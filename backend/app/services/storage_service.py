"""
文件上传服务 - 支持阿里云 OSS 和本地存储
"""
import os
import uuid
from typing import Optional, Dict, Any
from fastapi import UploadFile, HTTPException
from config.settings import settings


class StorageService:
    """存储服务基类"""
    
    async def upload(self, file: UploadFile, folder: str = "uploads") -> Dict[str, Any]:
        raise NotImplementedError
    
    async def delete(self, file_url: str) -> bool:
        raise NotImplementedError
    
    def get_url(self, file_path: str) -> str:
        raise NotImplementedError


class LocalStorageService(StorageService):
    """本地存储服务"""
    
    def __init__(self, base_path: str = "./static"):
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
    
    async def upload(self, file: UploadFile, folder: str = "uploads") -> Dict[str, Any]:
        """上传文件到本地存储"""
        # 验证文件类型
        allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp", 
                        "application/pdf", "application/msword", 
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
        
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="不支持的文件类型")
        
        # 限制文件大小 (10MB)
        MAX_SIZE = 10 * 1024 * 1024
        content = await file.read()
        if len(content) > MAX_SIZE:
            raise HTTPException(status_code=400, detail="文件大小超过限制 (10MB)")
        
        # 生成唯一文件名
        file_extension = file.filename.split(".")[-1] if "." in file.filename else ""
        unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
        file_path = os.path.join(self.base_path, folder, unique_filename)
        
        # 创建目录
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 生成访问 URL
        file_url = f"/static/{folder}/{unique_filename}"
        
        return {
            "url": file_url,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(content),
            "storage_type": "local"
        }
    
    async def delete(self, file_url: str) -> bool:
        """删除本地文件"""
        try:
            # 从 URL 提取文件路径
            file_path = file_url.replace("/static/", self.base_path + "/")
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"删除文件失败：{str(e)}")
    
    def get_url(self, file_path: str) -> str:
        """获取文件访问 URL"""
        return f"/static/{file_path}"


class OSSStorageService(StorageService):
    """阿里云 OSS 存储服务（示例实现）"""
    
    def __init__(self, bucket: str, endpoint: str, access_key: str, secret_key: str):
        self.bucket = bucket
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        # 实际使用时需要安装 oss2 SDK
        # import oss2
        # self.auth = oss2.Auth(access_key, secret_key)
        # self.bucket_client = oss2.Bucket(self.auth, endpoint, bucket)
    
    async def upload(self, file: UploadFile, folder: str = "uploads") -> Dict[str, Any]:
        """上传文件到阿里云 OSS"""
        # 验证文件类型
        allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp",
                        "application/pdf", "application/msword",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
        
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="不支持的文件类型")
        
        # 限制文件大小 (10MB)
        MAX_SIZE = 10 * 1024 * 1024
        content = await file.read()
        if len(content) > MAX_SIZE:
            raise HTTPException(status_code=400, detail="文件大小超过限制 (10MB)")
        
        # 生成唯一文件名
        file_extension = file.filename.split(".")[-1] if "." in file.filename else ""
        unique_filename = f"{folder}/{uuid.uuid4().hex}.{file_extension}"
        
        # 实际使用时使用 OSS SDK 上传
        # self.bucket_client.put_object(unique_filename, content)
        
        # 生成访问 URL
        file_url = f"https://{self.bucket}.{self.endpoint}/{unique_filename}"
        
        return {
            "url": file_url,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(content),
            "storage_type": "oss"
        }
    
    async def delete(self, file_url: str) -> bool:
        """删除 OSS 文件"""
        try:
            # 从 URL 提取对象键
            object_key = file_url.split(f"{self.bucket}.{self.endpoint}/")[-1]
            # 实际使用时使用 OSS SDK 删除
            # self.bucket_client.delete_object(object_key)
            return True
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"删除文件失败：{str(e)}")
    
    def get_url(self, file_path: str) -> str:
        """获取文件访问 URL"""
        return f"https://{self.bucket}.{self.endpoint}/{file_path}"


# 根据配置选择存储服务
def get_storage_service() -> StorageService:
    """工厂方法：根据配置返回合适的存储服务"""
    if settings.OSS_ENABLED and settings.OSS_BUCKET:
        return OSSStorageService(
            bucket=settings.OSS_BUCKET,
            endpoint=settings.OSS_ENDPOINT,
            access_key=settings.OSS_ACCESS_KEY,
            secret_key=settings.OSS_SECRET_KEY
        )
    else:
        return LocalStorageService()


# 单例实例
storage_service = get_storage_service()
