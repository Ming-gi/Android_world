import os

# 检查所有环境变量中是否包含QWEN_API_KEY
print("检查环境变量:")
if 'QWEN_API_KEY' in os.environ:
    print(f"QWEN_API_KEY 存在: {os.environ['QWEN_API_KEY']}")
else:
    print("QWEN_API_KEY 不存在")
    
# 打印所有包含QWEN的环境变量
print("\n所有包含QWEN的环境变量:")
for key, value in os.environ.items():
    if 'QWEN' in key:
        print(f"{key}: {value}")

# 打印当前工作目录
print(f"\n当前工作目录: {os.getcwd()}")

# 检查所有环境变量中是否包含GCP_API_KEY
print("检查环境变量:")
if 'GCP_API_KEY' in os.environ:
    print(f"GCP_API_KEY 存在: {os.environ['GCP_API_KEY']}")
else:
    print("GCP_API_KEY 不存在")
    
# 打印所有包含GCP的环境变量
print("\n所有包含GCP的环境变量:")
for key, value in os.environ.items():
    if 'GCP' in key:    
        print(f"{key}: {value}")

# 打印当前工作目录
print(f"\n当前工作目录: {os.getcwd()}")