from langchain_aws import ChatBedrockConverse

def make_model():
    return ChatBedrockConverse(model=MODEL,region=REGION,temperature=0.2,max_tokens=400)