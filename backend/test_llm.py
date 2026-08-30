from app.services.batched_llm_service import batched_llm_service
result = batched_llm_service.call_llm('Say hello in JSON format: {"message": "hello"}')
print('Result:', result)