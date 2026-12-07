import os
from langchain_aws import ChatBedrockConverse

def get_llm(max_token:int = 512, temperature:float = 0.3, model:str = "BEDROCK_MODEL_ID"):
    return ChatBedrockConverse(
        model=os.getenv(model, "global.amazon.nova-2-lite-v1:0"), 
        region_name=os.getenv("AWS_DEFAULT_REGION", "ap-northeast-2"),
        credentials_profile_name=os.getenv("AWS_PROFILE", "my-bedrock"),
        max_tokens=max_token,
        temperature=temperature,
    )