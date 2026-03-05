"""
枚举常量定义
定义系统中使用的各种枚举类型
"""
from enum import Enum


class FileFormat(str, Enum):
    """支持的文件格式"""
    PDF = "pdf"
    DOCX = "docx"
    DOC = "doc"
    MD = "md"


class Classification(str, Enum):
    """文件密级"""
    UNCLASSIFIED = "unclassified"  # 非密
    SECRET = "secret"              # 秘密
    CONFIDENTIAL = "confidential"  # 机密


class FileStatus(str, Enum):
    """文件处理状态"""
    UPLOADED = "uploaded"          # 已上传，等待解析
    PARSING = "parsing"            # 解析中
    PARSED = "parsed"              # 解析完成
    PARSE_FAILED = "parse_failed"  # 解析失败


class ChunkStrategy(str, Enum):
    """分块策略"""
    SENTENCE = "sentence"          # 句子分块（md 默认）
    SEMANTIC = "semantic"          # 语义分块（docx/pdf 默认）
    FIXED_SIZE = "fixed"           # 固定大小分块（doc 默认）


class ConfigValueType(str, Enum):
    """配置值类型"""
    STRING = "string"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    JSON = "json"


class ConfigCategory(str, Enum):
    """配置分类"""
    FILE = "file"
    RETRIEVAL = "retrieval"
    LLM = "llm"
    SYSTEM = "system"


class PermissionLevel(str, Enum):
    """用户权限级别（对应密级）"""
    UNCLASSIFIED = "unclassified"  # 只能查看非密文件
    SECRET = "secret"              # 可查看非密和秘密文件
    CONFIDENTIAL = "confidential"  # 可查看所有密级文件


# 密级访问控制映射：每个权限级别可以访问哪些密级
PERMISSION_ACCESSIBLE_CLASSIFICATIONS: dict[str, list[str]] = {
    PermissionLevel.UNCLASSIFIED: [Classification.UNCLASSIFIED],
    PermissionLevel.SECRET: [Classification.UNCLASSIFIED, Classification.SECRET],
    PermissionLevel.CONFIDENTIAL: [
        Classification.UNCLASSIFIED,
        Classification.SECRET,
        Classification.CONFIDENTIAL,
    ],
}

# 默认分块策略（按文件格式）
DEFAULT_CHUNK_STRATEGY: dict[str, str] = {
    FileFormat.PDF: ChunkStrategy.SEMANTIC,
    FileFormat.DOCX: ChunkStrategy.SEMANTIC,
    FileFormat.DOC: ChunkStrategy.FIXED_SIZE,
    FileFormat.MD: ChunkStrategy.SENTENCE,
}
