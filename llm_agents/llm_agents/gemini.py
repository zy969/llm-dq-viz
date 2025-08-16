from typing import Optional, Dict, Any
from google import genai
from google.genai import types
import logging
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class GeminiLLM:
    """Google Gemini API实现"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        system_instruction: Optional[str] = None,
        generation_config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化Gemini接口
        
        Args:
            api_key: API密钥
            model: 模型名称
            system_instruction: 系统指令
            generation_config: 生成配置参数字典，包含以下可选参数：
                - temperature: float = 0.7
                - max_tokens: int = 250
                - top_p: float = 0.8
                - top_k: int = 40
                - candidate_count: int = 1
                - stop_sequences: Optional[list[str]] = None
        """
        self.api_key = api_key
        self.model = model
        # 使用新的客户端初始化方式
        self.client = genai.Client(api_key=api_key)
        # 保存系统指令
        self.system_instruction = system_instruction
        # 保存生成配置
        self.generation_config = generation_config or {}
        
    def _create_generation_config(
        self,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        candidate_count: Optional[int] = None,
        stop_sequences: Optional[list[str]] = None,
        response_mime_type: Optional[str] = None,
        response_schema: Optional[BaseModel] = None,
        **kwargs
    ) -> types.GenerateContentConfig:
        """
        创建生成配置
        
        Args:
            temperature: 温度参数
            max_tokens: 最大生成token数
            top_p: 核采样参数
            top_k: 保留的最高概率token数
            candidate_count: 生成的候选数
            stop_sequences: 停止序列
            response_mime_type: 响应的MIME类型，如"application/json"
            response_schema: Pydantic模型，用于解析和验证JSON响应,要定义一个类输入
            **kwargs: 其他参数
            
        Returns:
            GenerateContentConfig: 生成配置对象
        """
        # 使用实例配置覆盖默认值
        config_params = {
            'temperature': temperature or self.generation_config.get('temperature', 0.7),
            'max_output_tokens': max_tokens or self.generation_config.get('max_tokens', 250),
            'top_p': top_p or self.generation_config.get('top_p', 0.8),
            'top_k': top_k or self.generation_config.get('top_k', 40),
            'candidate_count': candidate_count or self.generation_config.get('candidate_count', 1),
            'stop_sequences': stop_sequences or self.generation_config.get('stop_sequences'),
            **kwargs
        }
        
        # 移除None值的参数
        config_params = {k: v for k, v in config_params.items() if v is not None}
        
        config = types.GenerateContentConfig(**config_params)
        
        # 如果有系统指令，添加到配置中
        if self.system_instruction:
            config.system_instruction = self.system_instruction
            
        # 添加响应类型和模式（如果提供）
        if response_mime_type:
            config.response_mime_type = response_mime_type
        if response_schema:
            config.response_schema = response_schema
            
        return config
        
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_mime_type: Optional[str] = None,
        response_schema: Optional[BaseModel] = None,
        **kwargs
    ) -> Any:
        """
        生成文本响应
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（如果实例化时没有设置system_instruction，则使用这个）
            temperature: 温度参数
            max_tokens: 最大生成token数
            response_mime_type: 响应的MIME类型，如"application/json"
            response_schema: Pydantic模型，用于解析和验证JSON响应
            **kwargs: 其他参数
            
        Returns:
            str或解析后的对象: 生成的文本响应或解析后的JSON对象
        """
        try:
            # 如果提供了system_prompt，创建新的配置
            if system_prompt or self.system_instruction:
                generation_config = types.GenerateContentConfig(
                    system_instruction=system_prompt or self.system_instruction,
                    temperature=temperature or self.generation_config.get('temperature', 0.7),
                    max_output_tokens=max_tokens or self.generation_config.get('max_tokens', 250),
                    **kwargs
                )
            else:
                generation_config = self._create_generation_config(
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_mime_type=response_mime_type,
                    **kwargs
                )
            
            # 添加响应类型和模式
            if response_mime_type:
                generation_config.response_mime_type = response_mime_type
            if response_schema:
                generation_config.response_schema = response_schema
            
            # 生成响应
            response = self.client.models.generate_content(
                model=self.model,
                config=generation_config,
                contents=prompt
            )
            
            # 处理响应
            if response.candidates:
                # 如果请求的是JSON格式并提供了模式，返回解析后的对象
                if response_mime_type == "application/json" and response_schema:
                    return response.text
                # 否则返回文本
                return response.candidates[0].content.parts[0].text.strip()
            return ""
            
        except Exception as e:
            logger.error(f"Gemini生成错误: {str(e)}")
            return "" 
        
# # 让gemini按照json格式返回示例
# class Recipe(BaseModel):
#     recipe_name: str
#     ingredients: list[str]

# client = genai.Client(api_key="GOOGLE_API_KEY")
# response = client.models.generate_content(
#     model="gemini-2.0-flash",
#     contents="List a few popular cookie recipes, and include the amounts of ingredients.",
#     config={
#         "response_mime_type": "application/json",
#         "response_schema": list[Recipe],
#     },
# )
# # Use the response as a JSON string.
# print(response.text)

# # Use instantiated objects.
# my_recipes: list[Recipe] = response.parsed

# test
if __name__ == "__main__":
    client = GeminiLLM(api_key="AIzaSyDlh-LNEE8_QbxB6ONr3D5C6y28V2fTTls")
    
    # 普通文本响应示例
    prompt = "写一段关于人工智能的介绍"
    response_text = client.generate(prompt)
    print("文本响应示例:")
    print(response_text)
    print("\n" + "-"*50 + "\n")
    
    # JSON格式响应示例
    # 定义一个Pydantic模型，用于解析JSON响应
    from pydantic import BaseModel, Field
    
    class Recipe(BaseModel):
        recipe_name: str
        ingredients: list[str]
    
    prompt = "提供三个简单的饼干食谱，包括详细的食材用量"
    response_json = client.generate(
        prompt, 
        response_mime_type="application/json", 
        response_schema=list[Recipe]
    )
    
    # 输出解析后的JSON对象
    print("JSON响应示例:")
    print(response_json)
   
    
    # test for proxy connection
    # client = genai.Client(api_key="your key")
    # response = client.models.generate_content(
    #     model="gemini-2.0-flash", contents="Explain how AI works in a few words"
    # )
    # print(response.text)
