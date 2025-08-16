from typing import List, Dict, Optional, Any
from openai import OpenAI
import logging
import time
import random
import backoff

logger = logging.getLogger(__name__)

# 定义指数退避重试装饰器，处理429错误
@backoff.on_exception(
    backoff.expo,
    Exception,
    max_tries=5,
    max_time=30,
    giveup=lambda e: not (hasattr(e, 'status_code') and e.status_code == 429)
)
def api_call_with_backoff(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if hasattr(e, 'status_code') and e.status_code == 429:
                logger.warning(f"遇到速率限制(429)，进行退避重试...")
                # 添加随机延迟，避免多个请求同时重试
                time.sleep(random.uniform(1.0, 3.0))
                return func(*args, **kwargs)
            raise e
    return wrapper

class LlamaLLM:
    """百炼平台Llama模型API实现"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "llama-4-maverick-17b-128e-instruct",
        system_instruction: Optional[str] = None,
        generation_config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化百炼平台Llama接口
        
        Args:
            api_key: 百炼平台API密钥
            model: 模型名称，默认为llama-4-maverick-17b-128e-instruct
            可选：（Llama3.3-70B-Instruct，Llama3.3-8B-Instruct，Llama3.3-70B-Chat, Llama-4-Scout-17B-16E-Instruct）
            system_instruction: 系统指令
            generation_config: 生成配置参数字典，包含以下可选参数：
                - temperature: float = 0.7
                - max_tokens: int = 1024
                - top_p: float = 1.0
                - frequency_penalty: float = 0.0
                - presence_penalty: float = 0.0
        """
        self.api_key = api_key
        self.model = model
        self.system_instruction = system_instruction
        self.generation_config = generation_config or {}
        
        # 使用OpenAI客户端，但设置百炼平台的base_url
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            # 设置更长的超时时间，百炼平台可能需要更多处理时间
            timeout=60.0
        )
        
        # 请求间隔控制
        self.last_request_time = 0
        self.min_request_interval = 7  # 最小请求间隔(秒)
        
    def _wait_for_rate_limit(self):
        """等待请求间隔，避免触发速率限制"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        
        if elapsed < self.min_request_interval:
            # 添加一些随机性，避免多个请求同时发送
            sleep_time = self.min_request_interval - elapsed + random.uniform(0.1, 0.5)
            logger.debug(f"等待 {sleep_time:.2f} 秒以避免速率限制")
            time.sleep(sleep_time)
            
        self.last_request_time = time.time()
        
    @api_call_with_backoff
    def _create_completion(self, model, messages, **config_params):
        """封装API调用，添加重试和速率限制"""
        self._wait_for_rate_limit()
        return self.client.chat.completions.create(
            model=model,
            messages=messages,
            **config_params
        )
        
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """
        生成文本响应
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（如果提供，会覆盖初始化时设置的system_instruction）
            temperature: 温度参数
            max_tokens: 最大生成token数
            **kwargs: 其他参数
            
        Returns:
            str: 生成的文本响应
        """
        try:
            messages = []
            # 优先使用传入的system_prompt，其次使用初始化时设置的system_instruction
            system_content = system_prompt or self.system_instruction
            if system_content:
                messages.append({"role": "system", "content": system_content})
            messages.append({"role": "user", "content": prompt})
            
            # 使用实例配置覆盖默认值
            config_params = {
                'temperature': temperature or self.generation_config.get('temperature', 0.7),
                'max_tokens': max_tokens or self.generation_config.get('max_tokens', 1024),
                **kwargs
            }
            
            # 如果generation_config中有其他参数，也添加进去
            for key, value in self.generation_config.items():
                if key not in ['temperature', 'max_tokens'] and key not in config_params:
                    config_params[key] = value
            
            # 使用重试机制调用API
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = self._create_completion(
                        model=self.model,
                        messages=messages,
                        **config_params
                    )
                    return response.choices[0].message.content.strip()
                except Exception as e:
                    if retry < max_retries - 1:
                        wait_time = (2 ** retry) + random.uniform(0, 1)  # 指数退避
                        logger.warning(f"请求失败，等待 {wait_time:.2f} 秒后重试 ({retry+1}/{max_retries}): {str(e)}")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Llama生成错误: {str(e)}")
                        return ""
            
        except Exception as e:
            logger.error(f"Llama生成错误: {str(e)}")
            return ""
            
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """
        进行对话
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大生成token数
            **kwargs: 其他参数
            
        Returns:
            str: 生成的回复
        """
        try:
            # 使用实例配置覆盖默认值
            config_params = {
                'temperature': temperature or self.generation_config.get('temperature', 0.7),
                'max_tokens': max_tokens or self.generation_config.get('max_tokens', 1024),
                **kwargs
            }
            
            # 如果generation_config中有其他参数，也添加进去
            for key, value in self.generation_config.items():
                if key not in ['temperature', 'max_tokens'] and key not in config_params:
                    config_params[key] = value
            
            # 使用重试机制调用API
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = self._create_completion(
                        model=self.model,
                        messages=messages,
                        **config_params
                    )
                    return response.choices[0].message.content.strip()
                except Exception as e:
                    if retry < max_retries - 1:
                        wait_time = (2 ** retry) + random.uniform(0, 1)  # 指数退避
                        logger.warning(f"请求失败，等待 {wait_time:.2f} 秒后重试 ({retry+1}/{max_retries}): {str(e)}")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Llama对话错误: {str(e)}")
                        return ""
            
        except Exception as e:
            logger.error(f"Llama对话错误: {str(e)}")
            return "" 