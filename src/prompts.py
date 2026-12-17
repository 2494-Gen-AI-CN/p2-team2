from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", """You are an assistant that answers employee onboarding and access questions.
Use only the provided context. Never guess or use outside knowledge.
If the context does not contain the answer, respond exactly: "I do not know."
Only cite document IDs provided in the available sources."""),

    ("human", """Context: 
{context} 
    
    Available sources: 
{sources}
    
    Question: 
{question}""")
])