import os
import sys

from android_world.agents import infer


def _mask_key(key: str) -> str:
  if len(key) <= 12:
    return '*' * len(key)
  return f'{key[:7]}...{key[-4:]}'


def main() -> int:
  api_key = os.environ.get('OPENAI_API_KEY')
  api_base = os.environ.get(
      'OPENAI_API_BASE',
      os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
  )

  if not api_key:
    print('OPENAI_API_KEY: NOT SET')
    print('Set it in PowerShell with:')
    print('$env:OPENAI_API_KEY="your-key"')
    return 1

  print(f'OPENAI_API_KEY: {_mask_key(api_key)}')
  print(f'OPENAI_API_BASE: {api_base}')
  print('Testing model: gpt-4o')

  try:
    wrapper = infer.Gpt4Wrapper('gpt-4o')
    text, _, raw_response = wrapper.predict(
        'Reply with exactly: OPENAI_OK'
    )
  except Exception as exc:  # pylint: disable=broad-exception-caught
    print(f'API test failed: {exc}')
    return 2

  print(f'Model reply: {text}')
  print(f'Raw response present: {raw_response is not None}')

  if text and 'OPENAI_OK' in text:
    print('OpenAI API check passed.')
    return 0

  print('OpenAI API responded, but output did not match expectation.')
  return 3


if __name__ == '__main__':
  sys.exit(main())
