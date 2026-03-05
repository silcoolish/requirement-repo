# requirement-repo
playdough使用的需求库

## 概述
系统核心功能：多格式文档上传与异步解析、基于 RAG 的智能检索问答、完善的后台配置体系。技术栈：Python 3.11.14 + FastAPI + LangGraph + LlamaIndex + Milvus + MinIO + Deepseek + Qwen。 

## 项目目录结构
requirement-repo/                                                                                                                                                          
├── pyproject.toml                    # 项目依赖（PEP 517/518）                                                                                                            
├── .env.example                      # 环境变量模板                                                                                                                       
├── alembic.ini                       # 数据库迁移配置                                                                                                                     
├── alembic/                                                                                                                                                               
│   ├── env.py                                                                                                                                                             
│   └── versions/                                                                                                                                                          
│       └── 0001_initial_schema.py                                                                                                                                         
│                                                                                                                                                                          
├── app/                                                                                                                                                                   
│   ├── main.py                       # FastAPI 入口，注册路由/中间件/lifespan                                                                                             
│   ├── dependencies.py               # 全局依赖注入（db session、当前用户）                                                                                               
│   │                                                                                                                                                                      
│   ├── config/                                                                                                                                                            
│   │   ├── settings.py               # Pydantic BaseSettings，读取 .env                                                                                                   
│   │   └── constants.py              # 枚举常量（密级、文档状态等）                                                                                                       
│   │                                                                                                                                                                     
│   ├── api/                                                                                                                                                               
│   │   ├── router.py                 # 汇总所有路由                                                                                                                       
│   │   ├── v1/                                                                                                                                                            
│   │   │   ├── files.py              # 文件管理接口                                                                                                                       
│   │   │   ├── rag.py                # RAG 检索问答接口                                                                                                                   
│   │   │   └── admin/                                                                                                                                                    
│   │   │       ├── config.py         # 后台配置接口                                                                                                                       
│   │   │       └── words.py          # 屏蔽词/敏感词接口                                                                                                                  
│   │   └── middleware/                                                                                                                                                   
│   │       ├── auth.py               # JWT 验证中间件（解析外部服务签发的 Token）                                                                                         
│   │       ├── logging.py            # 请求日志中间件                                                                                                                     
│   │       └── error_handler.py      # 全局异常处理                                                                                                                       
│   │                                                                                                                                                                      
│   ├── schemas/                      # Pydantic 数据模型（请求/响应）                                                                                                     
│   │   ├── common.py                 # 统一响应信封 ApiResponse                                                                                                           
│   │   ├── current_user.py           # CurrentUser（从 JWT 解析，非 ORM，预留扩展字段）                                                                                   
│   │   ├── file.py                                                                                                                                                        
│   │   ├── rag.py                                                                                                                                                         
│   │   ├── config.py                                                                                                                                                      
│   │   └── word.py                                                                                                                                                        
│   │                                                                                                                                                                      
│   ├── models/                       # SQLAlchemy ORM 模型                                                                                                                
│   │   ├── base.py                   # DeclarativeBase + 公共字段 mixin                                                                                                   
│   │   ├── file.py                   # 文件记录                                                                                                                           
│   │   ├── config.py                 # 系统配置 KV 表                                                                                                                     
│   │   ├── word.py                   # 屏蔽词/敏感词                                                                                                                      
│   │   └── operation_log.py          # 操作日志（user_id 存外部用户 ID 字符串）                                                                                           
│   │                                                                                                                                                                      
│   ├── repositories/                 # Repository 模式，封装数据库操作                                                                                                    
│   │   ├── file_repo.py                                                                                                                                                   
│   │   ├── config_repo.py                                                                                                                                                 
│   │   ├── word_repo.py                                                                                                                                                   
│   │   └── operation_log_repo.py                                                                                                                                          
│   │                                                                                                                                                                      
│   ├── services/                     # 业务逻辑层                                                                                                                         
│   │   ├── file_service.py           # 文件上传/下载/列表/重解析编排                                                                                                      
│   │   ├── rag_service.py            # RAG 问答编排（调用 LangGraph 图）                                                                                                  
│   │   ├── config_service.py         # 配置读写（带 TTL 缓存）                                                                                                            
│   │   └── word_service.py           # 屏蔽词/敏感词                                                                                                                      
│   │                                                                                                                                                                      
│   ├── core/                         # 核心基础设施                                                                                                                       
│   │   ├── storage/                                                                                                                                                       
│   │   │   ├── base.py               # StorageBackend 抽象基类                                                                                                            
│   │   │   └── minio_storage.py      # MinIO 实现                                                                                                                         
│   │   ├── database/                                                                                                                                                      
│   │   │   └── session.py            # SQLAlchemy async engine/session                                                                                                    
│   │   ├── vector_store/                                                                                                                                                  
│   │   │   ├── base.py               # VectorStore 抽象基类                                                                                                               
│   │   │   └── milvus_store.py       # Milvus 实现（含权限过滤）                                                                                                          
│   │   ├── user_client/              # 【预留】外部用户管理服务适配层                                                                                                   
│   │   │   ├── base.py               # UserClient 抽象基类（预留接口定义）                                                                                                
│   │   │   └── stub.py               # 桩实现（仅从 JWT claims 提取信息，无网络调用）                                                                                     
│   │   ├── parsers/                  # 文档解析器（扩展点）                                                                                                               
│   │   │   ├── base.py               # DocumentParser 抽象基类                                                                                                            
│   │   │   ├── registry.py           # 解析器注册表（格式→解析器）                                                                                                        
│   │   │   ├── pdf_parser.py                                                                                                                                              
│   │   │   ├── docx_parser.py                                                                                                                                             
│   │   │   ├── doc_parser.py                                                                                                                                              
│   │   │   └── md_parser.py                                                                                                                                               
│   │   ├── chunkers/                 # 分块策略（扩展点）                                                                                                                 
│   │   │   ├── base.py               # Chunker 抽象基类                                                                                                                   
│   │   │   ├── registry.py           # 分块策略注册表                                                                                                                     
│   │   │   ├── sentence_chunker.py   # 句子分块（md 默认）                                                                                                                
│   │   │   ├── semantic_chunker.py   # 语义分块（docx/pdf 默认）                                                                                                          
│   │   │   └── fixed_size_chunker.py # 固定大小分块（doc 默认）                                                                                                           
│   │   ├── embedder/                                                                                                                                                      
│   │   │   └── qwen_embedder.py      # Qwen Embedding 接口                                                                                                                
│   │   ├── reranker/                                                                                                                                                      
│   │   │   └── qwen_reranker.py      # Qwen Reranking 接口                                                                                                                
│   │   ├── retriever/                                                                                                                                                     
│   │   │   ├── vector_retriever.py   # 纯向量检索                                                                                                                         
│   │   │   ├── bm25_retriever.py     # BM25 检索                                                                                                                          
│   │   │   └── hybrid_retriever.py   # 混合检索（向量+BM25，RRF融合）                                                                                                     
│   │   ├── graph/                    # LangGraph RAG 流程图                                                                                                               
│   │   │   ├── rag_graph.py          # 主图定义（节点编排）                                                                                                               
│   │   │   ├── state.py              # GraphState TypedDict                                                                                                               
│   │   │   └── nodes/                                                                                                                                                     
│   │   │       ├── sensitive_check.py   # 敏感词检测节点                                                                                                                  
│   │   │       ├── retrieve.py          # 检索节点                                                                                                                        
│   │   │       ├── mmr.py               # MMR 多样性排序节点（可配置开关）                                                                                                
│   │   │       ├── rerank.py            # 重排序节点                                                                                                                      
│   │   │       ├── quality_score.py     # 质量评分节点                                                                                                                    
│   │   │       ├── generate.py          # LLM 生成节点（Deepseek）                                                                                                        
│   │   │       └── block_filter.py      # 屏蔽词过滤节点                                                                                                                  
│   │   └── security/                                                                                                                                                      
│   │       └── jwt.py                # JWT 验证（验证外部服务签发的 Token）                                                                                               
│   │                                                                                                                                                                      
│   ├── worker/                       # 异步任务处理                                                                                                                       
│   │   ├── task_queue.py             # asyncio.Queue 任务队列                                                                                                             
│   │   ├── pipeline.py               # 文档处理流水线                                                                                                                     
│   │   └── startup.py                # Worker 启动（FastAPI lifespan）                                                                                                    
│   │                                                                                                                                                                      
│   └── utils/                                                                                                                                                             
│       ├── logging.py                # Structlog 结构化日志配置                                                                                                           
│       └── pagination.py             # 分页工具                                                                                                                           
│                                                                                                                                                                          
├── tests/                                                                                                                                                                 
│   ├── conftest.py                                                                                                                                                        
│   ├── unit/                                                                                                                                                              
│   │   ├── test_chunkers.py                                                                                                                                               
│   │   ├── test_parsers.py                                                                                                                                                
│   │   ├── test_word_service.py                                                                                                                                           
│   │   └── test_config_service.py                                                                                                                                         
│   ├── integration/                                                                                                                                                       
│   │   ├── test_file_api.py                                                                                                                                               
│   │   ├── test_rag_api.py                                                                                                                                                
│   │   └── test_admin_api.py                                                                                                                                              
│   └── e2e/                                                                                                                                                               
│       └── test_rag_flow.py                                                                                                                                               
│                                                                                                                                                                          
└── logs/                                                                                                                                                                  
    └── .gitkeep 

## 数据库设计
关系型数据库（MySQL 8.x）

      files 表 - 文件记录                                                                                                                                                        
      id              UUID          PK                                                                                                                                           
      filename        VARCHAR(512)  原始文件名                                                                                                                                   
      storage_path    VARCHAR(1024) MinIO 对象路径（bucket/key）                                                                                                                 
      file_format     VARCHAR(20)   pdf / docx / doc / md                                                                                                                        
      file_size       BIGINT        字节数                                                                                                                                       
      classification  VARCHAR(20)   unclassified / secret / confidential                                                                                                         
      status          VARCHAR(30)   uploaded / parsing / parsed / parse_failed                                                                                                   
      error_message   TEXT          解析失败原因（nullable）                                                                                                                     
      chunk_count     INTEGER       成功入库分块数（nullable）                                                                                                                   
      uploaded_by     VARCHAR(200)  上传者 user_id（来自外部用户服务的 JWT，字符串存储，无 FK）                                                                                  
      created_at      DATETIME                                                                                                                                                   
      updated_at      DATETIME                                                                                                                                                   
                                                                                                                                                                                 
      system_config 表 - 系统配置 KV                                                                                                                                             
      id              INTEGER       PK AUTOINCREMENT                                                                                                                             
      config_key      VARCHAR(200)  唯一键（如 retrieval.rerank.enabled）                                                                                                        
      config_value    TEXT          JSON 序列化                                                                                                                                  
      value_type      VARCHAR(20)   string / int / float / bool / json                                                                                                           
      description     VARCHAR(500)                                                                                                                                               
      category        VARCHAR(100)  file / retrieval / llm / system                                                                                                              
      is_sensitive    BOOLEAN                                                                                                                                                    
      created_at / updated_at DATETIME                                                                                                                                           
                                                                                                                                                                                 
      关键配置键：                                                                                                                                                               
      # 文件类                                                                                                                                                                   
      file.allowed_formats           ["pdf","docx","doc","md"]                                                                                                                   
      file.max_size_mb               50                                                                                                                                          
      file.default_classification    "unclassified"                                                                                                                              
                                                                                                                                                                                 
      # 分块策略（每格式独立）                                                                                                                                                   
      chunk.{format}.strategy        "semantic" / "sentence" / "fixed"                                                                                                           
      chunk.{format}.chunk_size      512                                                                                                                                         
      chunk.{format}.chunk_overlap   50                                                                                                                                          
                                                                                                                                                                                 
      # 检索                                                                                                                                                                     
      retrieval.top_k                20                                                                                                                                          
      retrieval.hybrid.enabled       true                                                                                                                                        
      retrieval.hybrid.bm25_weight   0.3                                                                                                                                         
      retrieval.hybrid.vector_weight 0.7                                                                                                                                         
      retrieval.mmr.enabled          true      # MMR 多样性排序开关                                                                                                              
      retrieval.mmr.lambda           0.6       # λ 越大越偏向相关性，越小越偏向多样性（0~1）                                                                                     
      retrieval.mmr.top_n            10        # MMR 输出的候选数量                                                                                                             
      retrieval.rerank.enabled       true                                                                                                                                        
      retrieval.rerank.top_n         5                                                                                                                                           
      retrieval.quality_score.threshold  0.5                                                                                                                                     
                                                                                                                                                                                 
      # LLM                                                                                                                                                                      
      llm.model                      "deepseek-chat"                                                                                                                            
      llm.temperature                0.1                                                                                                                                         
      llm.max_tokens                 2048       

      其他表： blocked_words（word/replacement/is_active）、sensitive_words（word/hint/is_active）、operation_logs（user_id VARCHAR 存外部用户 ID / action / resource_type /     
      resource_id / request_data / response_status / ip / created_at）

Milvus Collection

      document_chunks                                                                                                                                          
      chunk_id        VARCHAR       PK（uuid）                                                                                                                                   
      file_id         VARCHAR       关联 files 表                                                                                                                                
      content         VARCHAR       原始文本（BM25 和展示用）                                                                                                                    
      classification  VARCHAR       权限过滤字段（scalar index）                                                                                                                 
      chunk_index     INT64         分块序号                                                                                                                                     
      metadata        JSON          文件名、页码等附加信息                                                                                                                       
      embedding       FLOAT_VECTOR  1536 维（Qwen text-embedding-v3）                                                                                                            
                                                                                                                                                                                 
      索引：embedding → HNSW（余弦相似度）                                                                                                                                       
           classification → scalar index                                                                                                                                         
           file_id → scalar index（按文件删除）   

## API接口设计
所有接口统一响应信封：{ "success": true, "data": {}, "error": null, "meta": { "total": 0, "page": 1, "limit": 20 } }                                                                             

      auth.py 中间件负责：                                                                                                                                                       
      1. 提取并验证 JWT 签名（使用外部服务公钥或共享密钥，通过 .env 配置）                                                                                                      
      2. 从 JWT claims 中解析 user_id、permission（密级权限：unclassified/secret/confidential）、username                                                                        
      3. 构建 CurrentUser 对象注入到请求上下文                                                                                                                                   
      4. 验证失败返回 401 Unauthorized                                                                                                                                            
      预留扩展点：app/core/user_client/base.py 定义 UserClient 抽象接口（如 get_user_info(user_id)），stub.py 为当前桩实现（仅返回 JWT                                          
      中已有信息），未来对接外部用户服务时只需实现真实 client 并替换注入。

文件管理 /api/v1/files

      POST   /api/v1/files/upload               # 上传文件（multipart），立即返回，异步解析                                                                                      
      GET    /api/v1/files                      # 文件列表（分页+过滤）                                                                                                          
      GET    /api/v1/files/{file_id}            # 文件详情                                                                                                                       
      GET    /api/v1/files/{file_id}/download   # 下载（302 → MinIO 预签名 URL）                                                                                                 
      DELETE /api/v1/files/{file_id}            # 删除（MinIO + Milvus + DB）                                                                                                    
      POST   /api/v1/files/{file_id}/reparse    # 重新解析（仅 parse_failed 状态）                                                                                               
                                                                                                                                                                                 
RAG 问答 /api/v1/rag                                                                                                                                                       
                                                                                                                                                                                 
      POST /api/v1/rag/query        # 非流式问答                                                                                                                                 
      POST /api/v1/rag/query/stream # SSE 流式问答                                                                                                                               
                                                                                                                                                                                 
      响应字段：answer / sources / quality_score / no_result / sensitive_hit / session_id                                                                                        
      权限：从 JWT 读取用户 permission，自动过滤不可见文档                                                                                                                       
                                                                                                                                                                                 
后台配置 /api/v1/admin（需管理员权限，由 JWT claims 中 permission 字段判断）                                                                                               
                                                                                                                                                                                 
      GET/PUT  /api/v1/admin/config              # 配置列表/批量更新                                                                                                             
      PUT      /api/v1/admin/config/{key}        # 单项更新                                                                                                                      
      POST     /api/v1/admin/config/batch        # 批量更新                                                                                                                      
                                                                                                                                                                                 
      GET/POST/DELETE /api/v1/admin/words/blocked    # 屏蔽词增删查                                                                                                              
      POST            /api/v1/admin/words/blocked/import  # 批量导入                                                                                                             
      GET/POST/DELETE /api/v1/admin/words/sensitive  # 敏感词增删查                                                                                                              

      GET /api/v1/admin/logs                     # 操作日志查询（含 user_id 字段）


## RAG流程图
    用户输入                                                                                                                                                                   
    ↓                                                                                                                                                                      
    [sensitive_check] ──命中──→ 返回友好提示（END）                                                                                                                            
    ↓ 正常                                                                                                                                                                 
    [retrieve]         # 调用 HybridRetriever（按配置开关向量/BM25/混合），输出 top_k 候选                                                                                     
    ↓                                                                                                                                                                      
    [mmr]              # 按 retrieval.mmr.enabled 开关执行 MMR 多样性排序                                                                                                      
    # 开启时：从 top_k 候选中选出 mmr.top_n 个兼顾相关性与多样性的节点                                                                                      
    # 关闭时：直接透传 retrieved_nodes                                                                                                                      
    ↓                                                                                                                                                                      
    [rerank]           # 按 retrieval.rerank.enabled 开关，调用 Qwen Reranker 对 MMR 结果再精排                                                                                
    ↓                                                                                                                                                                      
    [quality_score]    # 计算检索质量分（取最终节点的最高相似度分）                                                                                                            
    ├──低于阈值──→ 返回"无关联文档"提示（END）                                                                                                                             
    └──正常─────→                                                                                                                                                          
    [generate]         # 调用 Deepseek 生成答案                                                                                                                                
    ↓                                                                                                                                                                      
    [block_filter]     # 屏蔽词替换                                                                                                                                            
    ↓                                                                                                                                                                      
    END → 返回结果

    MMR 算法说明（app/core/graph/nodes/mmr.py）：                                                                                                                              
                                                                                                                                                                                 
    MMR（Maximal Marginal Relevance）在保证检索相关性的同时提升结果多样性，避免重复冗余文档。                                                                                  
                                                                                                                                                                         
    算法步骤：                                                                                                                                                                 
    已选集合 S = []，候选集合 C = retrieved_nodes（已含向量）                                                                                                                  
                                                                                                                                                                             
    while len(S) < mmr.top_n and C 非空:                                                                                                                                       
      score(d) = λ × sim(d, query) - (1-λ) × max{sim(d, s) | s ∈ S}                                                                                                          
      选出 score 最高的文档 d* 加入 S，从 C 中移除                                                                                                                           
                                                                                                                                                                             
    - λ = retrieval.mmr.lambda（配置项）：λ→1 纯相关性，λ→0 纯多样性，默认 0.6                                                                                                 
    - sim(d, query)：文档 embedding 与查询 embedding 的余弦相似度（检索时已计算）                                                                                              
    - sim(d, s)：文档间余弦相似度（应用层计算，无需额外模型调用）                                                                                                              
    - 计算复杂度 O(top_k × top_n)，完全在内存中完成，无外部依赖                                                                                                                
                                                                                                                                                                         
    GraphState（不可变 TypedDict）：                                                                                                                                           
    class RagState(TypedDict):                                                                                                                                                 
      question: str                                                                                                                                                          
      query_embedding: list[float]      # 查询向量（MMR 相似度计算用）                                                                                                       
      user_permission: str              # unclassified / secret / confidential                                                                                               
      retrieved_nodes: list             # retrieve 节点输出（top_k 候选）                                                                                                    
      mmr_nodes: list                   # mmr 节点输出（多样性筛选后，top_n）                                                                                                
      reranked_nodes: list              # rerank 节点输出（最终精排结果）                                                                                                    
      quality_score: float                                                                                                                                                   
      answer: str                                                                                                                                                            
      sources: list[dict]                                                                                                                                                    
      sensitive_hit: bool                                                                                                                                                    
      no_result: bool                                                                                                                                                        
      session_id: str

## 异步文档处理流水架构：asyncio.Queue + FastAPI lifespan Worker                                                                                                                              

POST /files/upload   

    1. 文件写入 MinIO                                                                                                                                                        
    2. DB 创建记录（status=uploaded）                                                                                                                                        
    3. 任务入队 task_queue.put(ParseTask)                                                                                                                                    
    4. 立即返回 HTTP 201                                                                                                                                                     
                                                                                                                                                                  
    Worker Coroutine（N 个并发，受 Semaphore 限制）：                                                                                                                          
    loop:                                                                                                                                                                    
    task = await task_queue.get()                                                                                                                                          
    await pipeline.process(task)                                                                                                                                           

Pipeline 步骤（app/worker/pipeline.py）                                                                                                                                    

    1. DB status → "parsing"                                                                                                                                                   
    2. 从 MinIO 下载文件字节流                                                                                                                                                 
    3. ParserRegistry.get(format) → 解析为 LlamaIndex Documents                                                                                                                
    4. ConfigService.get_chunk_config(format) → 读取分块参数                                                                                                                   
    5. ChunkerRegistry.get(strategy) → 分块为 TextNodes                                                                                                                        
    6. QwenEmbedder.embed_batch(texts) → 生成向量                                                                                                                              
    7. 注入 file_id / classification 到 node metadata                                                                                                                          
    8. VectorStoreService.add_nodes(nodes) → 批量写入 Milvus                                                                                                                   
    9. DB status → "parsed"（失败则 → "parse_failed" + error_message）                                                                                                         
   
重解析逻辑（POST /files/{file_id}/reparse）                                                                                                                                
                                                                                                                                                            
    1. 校验 status == "parse_failed"                                                                                                                                           
    2. Milvus 清理该文件的已有 chunks                                                                                                                                          
    3. DB status → "uploaded"，清除 error_message                                                                                                                              
    4. 重新入队

## 拓展点设计

┌──────────────────┬─────────────────────────────────────────┬───────────────────────────────┐                                                                             
│      扩展点      │                  机制                   │             位置              │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 新文件格式       │ ParserRegistry.register(fmt, cls)       │ app/core/parsers/registry.py  │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 新分块策略       │ ChunkerRegistry.register(strategy, cls) │ app/core/chunkers/registry.py │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 支持格式开关     │ 后台配置 file.allowed_formats           │    system_config 表              │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 分块参数调整     │ 后台配置 chunk.{format}.*               │ system_config 表              │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 检索参数调整     │ 后台配置 retrieval.*                    │ system_config 表              │                                                                             
├──────────────────┼─────────────────────────────────────────┼───────────────────────────────┤                                                                             
│ 外部用户服务对接 │ 实现 UserClient 接口并替换依赖注入      │ app/core/user_client/         │                                                                             
└──────────────────┴─────────────────────────────────────────┴───────────────────────────────┘

## 配置两层分工

┌─────────────────────────────────────────┬──────────────────┬────────────────────────────────────────┐                                                                    
│                  类别                   │     存储位置     │                  说明                  │                                                                    
├─────────────────────────────────────────┼──────────────────┼────────────────────────────────────────┤                                                                    
│ 数据库 URL、MinIO/Milvus 连接、API Keys │ .env 环境变量    │ 机密，不入库                           │                                                                    
├─────────────────────────────────────────┼──────────────────┼────────────────────────────────────────┤                                                                    
│ 外部用户服务 JWT 公钥/共享密钥          │ .env 环境变量    │ AUTH_JWT_SECRET 或 AUTH_JWT_PUBLIC_KEY │                                                                    
├─────────────────────────────────────────┼──────────────────┼────────────────────────────────────────┤                                                                    
│ 外部用户服务 URL（预留）                │ .env 环境变量    │ USER_SERVICE_URL（当前桩实现不使用）   │                                                                    
├─────────────────────────────────────────┼──────────────────┼────────────────────────────────────────┤                                                                    
│ 文件格式、分块策略、检索参数、LLM 参数  │ system_config DB │ 运行时可通过后台 API 动态调整          │                                                                    
├─────────────────────────────────────────┼──────────────────┼────────────────────────────────────────┤                                                                    
│ 屏蔽词、敏感词                          │ 独立表           │ 运行时增删                             │                                                                    
└─────────────────────────────────────────┴──────────────────┴────────────────────────────────────────┘ 
ConfigService 使用 TTL=60s 内存缓存，写入时立即 invalidate。 

## 日志策略
logs/                                                                                                                                                                      
├── app.log      # 应用主日志（INFO+）                                                                                                                                    
├── access.log   # HTTP 请求/响应（每次请求一行 JSON）                                                                                                                     
├── worker.log   # 异步任务日志                                                                                                                                            
└── error.log    # 错误日志（ERROR+）                   
