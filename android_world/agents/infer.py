# Copyright 2025 The android_world Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Some LLM inference interface."""

import abc
import base64
import io
import os
import time
from typing import Any, Optional
import google.generativeai as genai
from google.generativeai import types
from google.generativeai.types import answer_types
from google.generativeai.types import content_types
from google.generativeai.types import generation_types
from google.generativeai.types import safety_types
import numpy as np
from PIL import Image
import requests
# 添加OpenAI导入
from openai import OpenAI


ERROR_CALLING_LLM = 'Error calling LLM'


def array_to_jpeg_bytes(image: np.ndarray) -> bytes:
  """Converts a numpy array into a byte string for a JPEG image."""
  image = Image.fromarray(image)
  return image_to_jpeg_bytes(image)


def image_to_jpeg_bytes(image: Image.Image) -> bytes:
  in_mem_file = io.BytesIO()
  image.save(in_mem_file, format='JPEG')
  # Reset file pointer to start
  in_mem_file.seek(0)
  img_bytes = in_mem_file.read()
  return img_bytes


class LlmWrapper(abc.ABC):
  """Abstract interface for (text only) LLM."""

  @abc.abstractmethod
  def predict(
      self,
      text_prompt: str,
  ) -> tuple[str, Optional[bool], Any]:
    """Calling text-only LLM with a prompt.

    Args:
      text_prompt: Text prompt.

    Returns:
      Text output, is_safe, and raw output.
    """


class MultimodalLlmWrapper(abc.ABC):
  """Abstract interface for Multimodal LLM."""

  @abc.abstractmethod
  def predict_mm(
      self, text_prompt: str, images: list[np.ndarray]
  ) -> tuple[str, Optional[bool], Any]:
    """Calling multimodal LLM with a prompt and a list of images.

    Args:
      text_prompt: Text prompt.
      images: List of images as numpy ndarray.

    Returns:
      Text output and raw output.
    """


SAFETY_SETTINGS_BLOCK_NONE = {
    types.HarmCategory.HARM_CATEGORY_HARASSMENT: (
        types.HarmBlockThreshold.BLOCK_NONE
    ),
    types.HarmCategory.HARM_CATEGORY_HATE_SPEECH: (
        types.HarmBlockThreshold.BLOCK_NONE
    ),
    types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: (
        types.HarmBlockThreshold.BLOCK_NONE
    ),
    types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: (
        types.HarmBlockThreshold.BLOCK_NONE
    ),
}


class GeminiGcpWrapper(LlmWrapper, MultimodalLlmWrapper):
  """Gemini GCP interface."""

  def __init__(
      self,
      model_name: str | None = None,
      max_retry: int = 3,
      temperature: float = 0.0,
      top_p: float = 0.95,
      enable_safety_checks: bool = True,
  ):
    if 'GCP_API_KEY' not in os.environ:
      raise RuntimeError('GCP API key not set.')
    genai.configure(api_key=os.environ['GCP_API_KEY'])
    self.llm = genai.GenerativeModel(
        model_name,
        safety_settings=None
        if enable_safety_checks
        else SAFETY_SETTINGS_BLOCK_NONE,
        generation_config=generation_types.GenerationConfig(
            temperature=temperature, top_p=top_p
        ),
    )
    if max_retry <= 0:
      max_retry = 3
      print('Max_retry must be positive. Reset it to 3')
    self.max_retry = min(max_retry, 5)

  def predict(
      self,
      text_prompt: str,
      enable_safety_checks: bool = True,
      generation_config: generation_types.GenerationConfigType | None = None,
  ) -> tuple[str, Optional[bool], Any]:
    return self.predict_mm(
        text_prompt, [], enable_safety_checks, generation_config
    )

  def is_safe(self, raw_response):
    try:
      return (
          raw_response.candidates[0].finish_reason
          != answer_types.FinishReason.SAFETY
      )
    except Exception:  # pylint: disable=broad-exception-caught
      #  Assume safe if the response is None or doesn't have candidates.
      return True

  def predict_mm(
      self,
      text_prompt: str,
      images: list[np.ndarray],
      enable_safety_checks: bool = True,
      generation_config: generation_types.GenerationConfigType | None = None,
  ) -> tuple[str, Optional[bool], Any]:
    counter = self.max_retry
    retry_delay = 1.0
    output = None
    while counter > 0:
      try:
        output = self.llm.generate_content(
            [text_prompt] + [Image.fromarray(image) for image in images],
            safety_settings=None
            if enable_safety_checks
            else SAFETY_SETTINGS_BLOCK_NONE,
            generation_config=generation_config,
        )
        return output.text, True, output
      except Exception as e:  # pylint: disable=broad-exception-caught
        counter -= 1
        print('Error calling LLM, will retry in {retry_delay} seconds')
        print(e)
        if counter > 0:
          # Expo backoff
          time.sleep(retry_delay)
          retry_delay *= 2

    if (output is not None) and (not self.is_safe(output)):
      return ERROR_CALLING_LLM, False, output
    return ERROR_CALLING_LLM, None, None


class QwenWrapper(LlmWrapper, MultimodalLlmWrapper):
  """Qwen (千问) API wrapper using official OpenAI SDK.

  Attributes:
    client: OpenAI client configured for Qwen API
    model: Qwen model to use
    temperature: The temperature parameter in LLM
    max_retry: Max number of retries
    proxy: Optional proxy URL for API requests
  """

  RETRY_WAITING_SECONDS = 20

  def __init__(
      self,
      model_name: str = "qwen-turbo",
      max_retry: int = 3,
      temperature: float = 0.0,
      proxy: Optional[str] = None,
      api_key: Optional[str] = None,
  ):
    # 检查API密钥
    self.qwen_api_key = api_key or os.environ.get('QWEN_API_KEY')
    if not self.qwen_api_key:
      raise RuntimeError('Qwen API key not set. Please set QWEN_API_KEY environment variable or pass api_key parameter.')
    
    # 初始化OpenAI客户端
    client_kwargs = {
        'api_key': self.qwen_api_key,
        'base_url': "https://dashscope.aliyuncs.com/compatible-mode/v1",
    }
    
    if proxy:
      import requests
      client_kwargs['http_client'] = requests.Session()
      client_kwargs['http_client'].proxies = {'https': proxy}
    
    self.client = OpenAI(**client_kwargs)
    
    # 设置其他参数
    if max_retry <= 0:
      max_retry = 3
      print('Max_retry must be positive. Reset it to 3')
    self.max_retry = min(max_retry, 5)
    self.temperature = temperature
    self.model = model_name

  @classmethod
  def encode_image(cls, image: np.ndarray) -> str:
    """将numpy图像编码为base64字符串"""
    return base64.b64encode(array_to_jpeg_bytes(image)).decode('utf-8')

  def predict(
      self,
      text_prompt: str,
  ) -> tuple[str, Optional[bool], Any]:
    """纯文本预测"""
    return self.predict_mm(text_prompt, [])

  def predict_mm(
      self,
      text_prompt: str,
      images: list[np.ndarray]
  ) -> tuple[str, Optional[bool], Any]:
    """多模态预测（文本+图片）"""
    
    # 构建消息内容
    messages_content = [{'type': 'text', 'text': text_prompt}]
    
    # 添加图片
    for image in images:
      base64_image = self.encode_image(image)
      messages_content.append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{base64_image}'
          }
      })
    
    # 构建消息
    messages = [{
        'role': 'user',
        'content': messages_content
    }]
    
    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    
    while counter > 0:
      try:
        # 使用OpenAI SDK调用API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=1000,
            stream=False  # 非流式输出
        )
        
        # 提取回复内容
        content = response.choices[0].message.content
        return content, None, response
        
      except Exception as e:  # pylint: disable=broad-exception-caught
        print(f'Error calling Qwen API (attempt {self.max_retry - counter + 1}/{self.max_retry}): {e}')
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
    
    return ERROR_CALLING_LLM, None, None

  def predict_with_system(
      self,
      system_prompt: str,
      user_prompt: str,
      images: Optional[list[np.ndarray]] = None
  ) -> tuple[str, Optional[bool], Any]:
    """带有system角色的预测（可选方法，非必须）"""
    
    if images is None:
      images = []
    
    messages = [{
        'role': 'system',
        'content': system_prompt
    }]
    
    # 构建用户消息内容
    messages_content = [{'type': 'text', 'text': user_prompt}]
    
    # 添加图片
    for image in images:
      base64_image = self.encode_image(image)
      messages_content.append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{base64_image}'
          }
      })
    
    messages.append({
        'role': 'user',
        'content': messages_content
    })
    
    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    
    while counter > 0:
      try:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=1000,
            stream=False
        )
        
        content = response.choices[0].message.content
        return content, None, response
        
      except Exception as e:  # pylint: disable=broad-exception-caught
        print(f'Error calling Qwen API (attempt {self.max_retry - counter + 1}/{self.max_retry}): {e}')
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
    
    return ERROR_CALLING_LLM, None, None

  def generate(
      self,
      contents: (
          content_types.ContentsType | list[str | np.ndarray | Image.Image]
      ),
      safety_settings: safety_types.SafetySettingOptions | None = None,
      generation_config: generation_types.GenerationConfigType | None = None,
  ) -> tuple[str, Any]:
    """Exposes the generate_content API.

    Args:
      contents: The input to the LLM.
      safety_settings: Safety settings.
      generation_config: Generation config.

    Returns:
      The output text and the raw response.
    Raises:
      RuntimeError:
    """
    counter = self.max_retry
    retry_delay = 1.0
    response = None
    if isinstance(contents, list):
      contents = self.convert_content(contents)
    while counter > 0:
      try:
        response = self.llm.generate_content(
            contents=contents,
            safety_settings=safety_settings,
            generation_config=generation_config,
        )
        return response.text, response
      except Exception as e:  # pylint: disable=broad-exception-caught
        counter -= 1
        print('Error calling LLM, will retry in {retry_delay} seconds')
        print(e)
        if counter > 0:
          # Expo backoff
          time.sleep(retry_delay)
          retry_delay *= 2
    raise RuntimeError(f'Error calling LLM. {response}.')

  def convert_content(
      self,
      contents: list[str | np.ndarray | Image.Image],
  ) -> content_types.ContentsType:
    """Converts a list of contents to a ContentsType."""
    converted = []
    for item in contents:
      if isinstance(item, str):
        converted.append(item)
      elif isinstance(item, np.ndarray):
        converted.append(Image.fromarray(item))
      elif isinstance(item, Image.Image):
        converted.append(item)
    return converted


class Gpt4Wrapper(LlmWrapper, MultimodalLlmWrapper):
  """OpenAI GPT4 wrapper.

  Attributes:
    openai_api_key: The class gets the OpenAI api key either explicitly, or
      through env variable in which case just leave this empty.
    max_retry: Max number of retries when some error happens.
    temperature: The temperature parameter in LLM to control result stability.
    model: GPT model to use based on if it is multimodal.
  """

  RETRY_WAITING_SECONDS = 20
  DEFAULT_BASE_URL = 'https://api.openai.com/v1'

  def __init__(
      self,
      model_name: str,
      max_retry: int = 3,
      temperature: float = 0.0,
      proxy: Optional[str] = None,
  ):
    if 'OPENAI_API_KEY' not in os.environ:
      raise RuntimeError('OpenAI API key not set.')
    self.openai_api_key = os.environ['OPENAI_API_KEY']
    self.openai_api_base = os.environ.get(
        'OPENAI_API_BASE',
        os.environ.get('OPENAI_BASE_URL', self.DEFAULT_BASE_URL),
    ).rstrip('/')
    client_kwargs = {
        'api_key': self.openai_api_key,
        'base_url': self.openai_api_base,
    }
    if proxy:
      import requests
      client_kwargs['http_client'] = requests.Session()
      client_kwargs['http_client'].proxies = {'https': proxy}
    self.client = OpenAI(**client_kwargs)
    if max_retry <= 0:
      max_retry = 3
      print('Max_retry must be positive. Reset it to 3')
    self.max_retry = min(max_retry, 5)
    self.temperature = temperature
    self.model = model_name

  @classmethod
  def encode_image(cls, image: np.ndarray) -> str:
    return base64.b64encode(array_to_jpeg_bytes(image)).decode('utf-8')

  def predict(
      self,
      text_prompt: str,
  ) -> tuple[str, Optional[bool], Any]:
    return self.predict_mm(text_prompt, [])

  def predict_mm(
      self, text_prompt: str, images: list[np.ndarray]
  ) -> tuple[str, Optional[bool], Any]:
    messages = [{
        'role': 'user',
        'content': [
            {'type': 'text', 'text': text_prompt},
        ],
    }]

    # Gpt-4v supports multiple images, just need to insert them in the content
    # list.
    for image in images:
      messages[0]['content'].append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{self.encode_image(image)}'
          },
      })

    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    while counter > 0:
      try:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=messages,
            max_tokens=1000,
        )
        return response.choices[0].message.content, None, response
      except Exception as e:  # pylint: disable=broad-exception-caught
        # Want to catch all exceptions happened during LLM calls.
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
        print('Error calling LLM, will retry soon...')
        print(e)
    return ERROR_CALLING_LLM, None, None


class OpenAICompatibleWrapper(LlmWrapper, MultimodalLlmWrapper):
  """Generic wrapper for OpenAI-compatible APIs."""

  RETRY_WAITING_SECONDS = 20

  def __init__(
      self,
      model_name: str,
      max_retry: int = 3,
      temperature: float = 0.0,
      proxy: Optional[str] = None,
      api_key: Optional[str] = None,
      base_url: Optional[str] = None,
      api_key_env: str = 'CUSTOM_OPENAI_API_KEY',
      base_url_env: str = 'CUSTOM_OPENAI_BASE_URL',
      max_tokens: int = 1000,
  ):
    self.api_key = api_key or os.environ.get(api_key_env)
    if not self.api_key:
      raise RuntimeError(
          'API key not set. Please set '
          f'{api_key_env} environment variable or pass api_key parameter.'
      )

    self.base_url = (base_url or os.environ.get(base_url_env))
    if not self.base_url:
      raise RuntimeError(
          'Base URL not set. Please set '
          f'{base_url_env} environment variable or pass base_url parameter.'
      )

    client_kwargs = {
        'api_key': self.api_key,
        'base_url': self.base_url.rstrip('/'),
    }
    if proxy:
      import requests
      client_kwargs['http_client'] = requests.Session()
      client_kwargs['http_client'].proxies = {'https': proxy}

    self.client = OpenAI(**client_kwargs)
    if max_retry <= 0:
      max_retry = 3
      print('Max_retry must be positive. Reset it to 3')
    self.max_retry = min(max_retry, 5)
    self.temperature = temperature
    self.model = model_name
    self.max_tokens = max_tokens

  @classmethod
  def encode_image(cls, image: np.ndarray) -> str:
    return base64.b64encode(array_to_jpeg_bytes(image)).decode('utf-8')

  def _build_user_message(
      self,
      text_prompt: str,
      images: list[np.ndarray],
  ) -> dict[str, Any]:
    content = [{'type': 'text', 'text': text_prompt}]
    for image in images:
      content.append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{self.encode_image(image)}'
          },
      })
    return {
        'role': 'user',
        'content': content,
    }

  def _create_completion(
      self,
      messages: list[dict[str, Any]],
  ) -> tuple[str, Optional[bool], Any]:
    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    endpoint = f"{self.base_url.rstrip('/')}/chat/completions"
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {self.api_key}',
    }
    payload = {
        'model': self.model,
        'messages': messages,
        'temperature': self.temperature,
        'max_tokens': self.max_tokens,
        'stream': False,
    }
    while counter > 0:
      try:
        session = requests.Session()
        session.trust_env = False
        response = session.post(
            endpoint,
            headers=headers,
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        if not response.text.strip():
          raise RuntimeError(
              'Empty response body from OpenAI-compatible API.'
          )
        content_type = response.headers.get('content-type', '')
        if 'application/json' not in content_type.lower():
          raise RuntimeError(
              'Non-JSON response from OpenAI-compatible API: '
              f'status={response.status_code}, '
              f'content_type={content_type}, '
              f'body={response.text[:500]!r}'
          )
        response_json = response.json()
        content = response_json['choices'][0]['message']['content']
        if content is None:
          print(
              'OpenAI-compatible API returned null content. '
              f'Full response: {response_json}'
          )
        return content, None, response_json
      except Exception as e:  # pylint: disable=broad-exception-caught
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
        print('Error calling OpenAI-compatible API, will retry soon...')
        print(e)
    return ERROR_CALLING_LLM, None, None

  def predict(
      self,
      text_prompt: str,
  ) -> tuple[str, Optional[bool], Any]:
    return self.predict_mm(text_prompt, [])

  def predict_mm(
      self, text_prompt: str, images: list[np.ndarray]
  ) -> tuple[str, Optional[bool], Any]:
    messages = [self._build_user_message(text_prompt, images)]
    return self._create_completion(messages)

  def predict_with_system(
      self,
      system_prompt: str,
      user_prompt: str,
      images: Optional[list[np.ndarray]] = None,
  ) -> tuple[str, Optional[bool], Any]:
    if images is None:
      images = []
    messages = [
        {
            'role': 'system',
            'content': system_prompt,
        },
        self._build_user_message(user_prompt, images),
    ]
    return self._create_completion(messages)


class DeepSeekWrapper(LlmWrapper, MultimodalLlmWrapper):
  """DeepSeek API wrapper using official OpenAI SDK.

  Attributes:
    client: OpenAI client configured for DeepSeek API
    model: DeepSeek model to use
    temperature: The temperature parameter in LLM
    max_retry: Max number of retries
    proxy: Optional proxy URL for API requests
  """

  RETRY_WAITING_SECONDS = 20

  def __init__(
      self,
      model_name: str = "deepseek-chat",
      max_retry: int = 3,
      temperature: float = 0.0,
      proxy: Optional[str] = None,
  ):
    # 检查API密钥
    if 'DEEPSEEK_API_KEY' not in os.environ:
      raise RuntimeError('DeepSeek API key not set. Please set DEEPSEEK_API_KEY environment variable.')
    
    self.deepseek_api_key = os.environ['DEEPSEEK_API_KEY']
    
    # 初始化OpenAI客户端
    client_kwargs = {
        'api_key': self.deepseek_api_key,
        'base_url': "https://api.deepseek.com",
    }
    
    if proxy:
      import requests
      client_kwargs['http_client'] = requests.Session()
      client_kwargs['http_client'].proxies = {'https': proxy}
    
    self.client = OpenAI(**client_kwargs)
    
    # 设置其他参数
    if max_retry <= 0:
      max_retry = 3
      print('Max_retry must be positive. Reset it to 3')
    self.max_retry = min(max_retry, 5)
    self.temperature = temperature
    self.model = model_name

  @classmethod
  def encode_image(cls, image: np.ndarray) -> str:
    """将numpy图像编码为base64字符串"""
    return base64.b64encode(array_to_jpeg_bytes(image)).decode('utf-8')

  def predict(
      self,
      text_prompt: str,
  ) -> tuple[str, Optional[bool], Any]:
    """纯文本预测"""
    return self.predict_mm(text_prompt, [])

  def predict_mm(
      self,
      text_prompt: str,
      images: list[np.ndarray]
  ) -> tuple[str, Optional[bool], Any]:
    """多模态预测（文本+图片）"""
    
    # 构建消息内容
    messages_content = [{'type': 'text', 'text': text_prompt}]
    
    # 添加图片
    for image in images:
      base64_image = self.encode_image(image)
      messages_content.append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{base64_image}'
          }
      })
    
    # 构建消息
    messages = [{
        'role': 'user',
        'content': messages_content
    }]
    
    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    
    while counter > 0:
      try:
        # 使用OpenAI SDK调用API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=1000,
            stream=False  # 非流式输出
        )
        
        # 提取回复内容
        content = response.choices[0].message.content
        return content, None, response
        
      except Exception as e:  # pylint: disable=broad-exception-caught
        print(f'Error calling DeepSeek API (attempt {self.max_retry - counter + 1}/{self.max_retry}): {e}')
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
    
    return ERROR_CALLING_LLM, None, None

  def predict_with_system(
      self,
      system_prompt: str,
      user_prompt: str,
      images: Optional[list[np.ndarray]] = None
  ) -> tuple[str, Optional[bool], Any]:
    """带有system角色的预测（可选方法，非必须）"""
    
    if images is None:
      images = []
    
    messages = [{
        'role': 'system',
        'content': system_prompt
    }]
    
    # 构建用户消息内容
    messages_content = [{'type': 'text', 'text': user_prompt}]
    
    # 添加图片
    for image in images:
      base64_image = self.encode_image(image)
      messages_content.append({
          'type': 'image_url',
          'image_url': {
              'url': f'data:image/jpeg;base64,{base64_image}'
          }
      })
    
    messages.append({
        'role': 'user',
        'content': messages_content
    })
    
    counter = self.max_retry
    wait_seconds = self.RETRY_WAITING_SECONDS
    
    while counter > 0:
      try:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=1000,
            stream=False
        )
        
        content = response.choices[0].message.content
        return content, None, response
        
      except Exception as e:  # pylint: disable=broad-exception-caught
        print(f'Error calling DeepSeek API (attempt {self.max_retry - counter + 1}/{self.max_retry}): {e}')
        time.sleep(wait_seconds)
        wait_seconds *= 2
        counter -= 1
    
    return ERROR_CALLING_LLM, None, None
