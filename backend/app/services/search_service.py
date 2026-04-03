"""
搜索服务模块 - Elasticsearch 集成
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from elasticsearch import AsyncElasticsearch
from sqlalchemy.orm import Session

from app.models import Post


class SearchService:
    """Elasticsearch 搜索服务类"""
    
    def __init__(self, es_hosts: List[str] = None):
        self.es_hosts = es_hosts or ["http://localhost:9200"]
        self.client: Optional[AsyncElasticsearch] = None
        self.index_prefix = "forum"
        
    async def connect(self):
        """连接 Elasticsearch"""
        self.client = AsyncElasticsearch(hosts=self.es_hosts)
        
    async def disconnect(self):
        """断开 Elasticsearch 连接"""
        if self.client:
            await self.client.close()
            
    async def index_post(self, post_data: Dict[str, Any]):
        """索引帖子文档"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        doc = {
            "post_id": post_data["post_id"],
            "user_id": post_data["user_id"],
            "category_id": post_data["category_id"],
            "title": post_data["title"],
            "content": post_data["content"],
            "content_type": post_data.get("content_type", "markdown"),
            "view_count": post_data.get("view_count", 0),
            "like_count": post_data.get("like_count", 0),
            "comment_count": post_data.get("comment_count", 0),
            "is_pinned": post_data.get("is_pinned", False),
            "is_essence": post_data.get("is_essence", False),
            "created_at": post_data.get("created_at", datetime.utcnow()),
            "updated_at": post_data.get("updated_at", datetime.utcnow())
        }
        
        response = await self.client.index(
            index=index_name,
            id=str(post_data["post_id"]),
            document=doc
        )
        return response
        
    async def update_post(self, post_id: int, post_data: Dict[str, Any]):
        """更新帖子文档"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        doc = {
            "doc": post_data,
            "doc_as_upsert": True
        }
        
        response = await self.client.update(
            index=index_name,
            id=str(post_id),
            body=doc
        )
        return response
        
    async def delete_post(self, post_id: int):
        """删除帖子文档"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        try:
            response = await self.client.delete(
                index=index_name,
                id=str(post_id)
            )
            return response
        except Exception as e:
            # 文档不存在时忽略
            if "not_found" not in str(e):
                raise
                
    async def search_posts(
        self,
        keyword: str,
        category_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        order_by: str = "relevance"
    ) -> Dict[str, Any]:
        """搜索帖子"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        
        # 构建查询
        query_body = {
            "query": {
                "multi_match": {
                    "query": keyword,
                    "fields": ["title^3", "content"],
                    "fuzziness": "AUTO"
                }
            }
        }
        
        # 添加分类过滤
        if category_id:
            query_body["query"] = {
                "bool": {
                    "must": query_body["query"],
                    "filter": {"term": {"category_id": category_id}}
                }
            }
            
        # 排序
        if order_by == "created_at":
            query_body["sort"] = [{"created_at": {"order": "desc"}}]
        elif order_by == "view_count":
            query_body["sort"] = [{"view_count": {"order": "desc"}}]
        elif order_by == "like_count":
            query_body["sort"] = [{"like_count": {"order": "desc"}}]
            
        # 分页
        from_param = (page - 1) * page_size
        
        response = await self.client.search(
            index=index_name,
            body=query_body,
            from_=from_param,
            size=page_size
        )
        
        hits = response["hits"]["hits"]
        total = response["hits"]["total"]["value"]
        
        results = [hit["_source"] for hit in hits]
        
        return {
            "items": results,
            "total": total,
            "page": page,
            "page_size": page_size
        }
        
    async def suggest_titles(self, prefix: str, size: int = 5) -> List[str]:
        """标题自动补全建议"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        
        response = await self.client.search(
            index=index_name,
            body={
                "suggest": {
                    "title-suggest": {
                        "prefix": prefix,
                        "completion": {
                            "field": "title.suggest",
                            "size": size
                        }
                    }
                }
            }
        )
        
        suggestions = []
        try:
            for option in response["suggest"]["title-suggest"][0]["options"]:
                suggestions.append(option["text"])
        except KeyError:
            pass
            
        return suggestions
        
    async def create_index(self):
        """创建索引和映射"""
        if not self.client:
            await self.connect()
            
        index_name = f"{self.index_prefix}_posts"
        
        # 检查索引是否存在
        exists = await self.client.indices.exists(index=index_name)
        if exists:
            return
            
        # 定义映射
        mapping = {
            "mappings": {
                "properties": {
                    "post_id": {"type": "integer"},
                    "user_id": {"type": "integer"},
                    "category_id": {"type": "integer"},
                    "title": {
                        "type": "text",
                        "analyzer": "ik_max_word",
                        "fields": {
                            "keyword": {"type": "keyword"},
                            "suggest": {
                                "type": "completion",
                                "analyzer": "simple"
                            }
                        }
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "ik_max_word"
                    },
                    "content_type": {"type": "keyword"},
                    "view_count": {"type": "integer"},
                    "like_count": {"type": "integer"},
                    "comment_count": {"type": "integer"},
                    "is_pinned": {"type": "boolean"},
                    "is_essence": {"type": "boolean"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"}
                }
            },
            "settings": {
                "number_of_shards": 3,
                "number_of_replicas": 1,
                "analysis": {
                    "analyzer": {
                        "ik_max_word": {
                            "type": "custom",
                            "tokenizer": "ik_max_word"
                        }
                    }
                }
            }
        }
        
        await self.client.indices.create(index=index_name, body=mapping)


def sync_post_to_es(db: Session, post_id: int, es_service: SearchService):
    """同步帖子到 Elasticsearch"""
    from sqlalchemy.orm import joinedload
    
    post = db.query(Post).options(
        joinedload(Post.user),
        joinedload(Post.category)
    ).filter(Post.post_id == post_id).first()
    
    if post:
        post_data = {
            "post_id": post.post_id,
            "user_id": post.user_id,
            "category_id": post.category_id,
            "title": post.title,
            "content": post.content,
            "content_type": post.content_type.value if post.content_type else "markdown",
            "view_count": post.view_count,
            "like_count": post.like_count,
            "comment_count": post.comment_count,
            "is_pinned": bool(post.is_pinned),
            "is_essence": bool(post.is_essence),
            "created_at": post.created_at.isoformat(),
            "updated_at": post.updated_at.isoformat()
        }
        import asyncio
        asyncio.run(es_service.index_post(post_data))
