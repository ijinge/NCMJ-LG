"""
Redis客户端工具类

特性：
1. 单例模式保证全局唯一连接池
2. 自动化的连接管理和异常处理
3. 支持常见数据结构操作
"""
import redis
from redis.exceptions import RedisError
import json

class RedisClient:
    _instance = None  # 单例实例引用

    """
    Redis键命名规范类
    格式: 业务模块:数据分类:唯一标识
    """
    # 公共信息
    COMMON_PREFIX = "NCMJ:COMMONINFO:"
    # 卡牌信息
    CARD_PREFIX = "NCMJ:CARDINFO:"
    # 操作信息
    OP_PREFIX = "NCMJ:OPINFO:"

    def __new__(cls, host='localhost', port=6378, db=0, password=None):
        """
        单例构造方法
        Args:
            host: Redis服务器地址
            port: Redis服务端口
            db: 数据库编号
            password: 认证密码
        """
        if not cls._instance:
            cls._instance = super().__new__(cls)
            # 创建连接池（10个最大连接，自动回收闲置连接）
            pool = redis.ConnectionPool(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,  # 自动解码为字符串
                max_connections=10
            )
            cls._instance.r = redis.Redis(connection_pool=pool)
        return cls._instance

    def set(self, key, value, ex=None):
        """
        设置键值对
        Args:
            key: 键名
            value: 值（自动序列化）
            ex: 过期时间（秒）
        Returns:
            bool: 成功返回True，失败返回False
        """
        try:
            return self.r.set(key, value, ex=ex)
        except RedisError as e:
            print(f"Redis操作异常：{str(e)}")
            return False

    def hset(self, name, mapping):
        """
        设置哈希表字段
        Args:
            name: 哈希表名
            mapping: 字段字典（如 {'field1':'value1', 'field2':'value2'}）
        Returns:
            int: 成功设置的字段数
        """
        try:
            return self.r.hset(name, mapping=mapping)
        except RedisError:
            return 0

    def pipeline(self):
        """
        获取管道对象（用于批量执行命令）
        示例：
            pipe = redis_client.pipeline()
            pipe.set('foo', 'bar')
            pipe.get('foo')
            result = pipe.execute()
        """
        return self.r.pipeline()

    # 实用方法
    def exists(self, key):
        try:
            return self.r.exists(key)
        except RedisError:
            return False

    def expire(self, key, seconds):
        try:
            return self.r.expire(key, seconds)
        except RedisError:
            return False
    
    def delete(self, *keys):
        """
        删除一个或多个键
        Args:
            *keys: 可变参数，支持多个键名
        Returns:
            int: 成功删除的键数量（异常时返回0）
        """
        try:
            return self.r.delete(*keys)
        except RedisError as e:
            print(f"删除键失败：{str(e)}")
            return 0

    def set_object(self, key, obj, ex=None):
        """存储自定义对象（自动JSON序列化）"""
        try:
            # 如果对象有to_dict方法则优先使用
            if hasattr(obj, 'to_dict'):
                return self.set(key, json.dumps(obj.to_dict()), ex=ex)
            return self.set(key, json.dumps(obj.__dict__), ex=ex)
        except Exception as e:
            print(f"对象序列化失败: {str(e)}")
            return False

    def get(self, key: str):
        """
        基础GET操作
        """
        try:
            return self.r.get(key)
        except RedisError:
            return None

    def get_object(self, key, cls):
        """获取并反序列化为指定类对象"""
        try:
            data = self.get(key)
            if data:
                return cls(**json.loads(data))
            return None
        except Exception as e:
            print(f"反序列化失败: {str(e)}")
            return None
