from typing import List, Dict, Optional, Any
from openai import OpenAI
import logging

logger = logging.getLogger(__name__)

class DeepseekLLM:
    """Deepseek API实现"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "deepseek-chat",
        system_instruction: Optional[str] = None,
        generation_config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化Deepseek接口
        
        Args:
            api_key: API密钥
            model: 模型名称
            system_instruction: 系统指令
            generation_config: 生成配置参数字典，包含以下可选参数：
                - temperature: float = 0.7
                - max_tokens: int = 1024
                - top_p: float = 1.0
                - stream: bool = False
        """
        self.api_key = api_key
        self.model = model
        self.system_instruction = system_instruction
        self.generation_config = generation_config or {}
        
        # 使用OpenAI客户端，但设置Deepseek的base_url
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"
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
                'stream': self.generation_config.get('stream', False),
                **kwargs
            }
            
            # 如果generation_config中有其他参数，也添加进去
            for key, value in self.generation_config.items():
                if key not in ['temperature', 'max_tokens', 'stream'] and key not in config_params:
                    config_params[key] = value
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                **config_params
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Deepseek生成错误: {str(e)}")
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
                'stream': self.generation_config.get('stream', False),
                **kwargs
            }
            
            # 如果generation_config中有其他参数，也添加进去
            for key, value in self.generation_config.items():
                if key not in ['temperature', 'max_tokens', 'stream'] and key not in config_params:
                    config_params[key] = value
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                **config_params
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Deepseek对话错误: {str(e)}")
            return "" 