from fastapi import FastAPI
from pydantic import BaseModel

# Import your separate modules
from intent_classifi.classifier import classify_intent
from sql_generator.sql_gen import generate_sql

app = FastAPI(title="Intent + SQL Generator")
@app.get("/")
def read_root():
    return {"message": "Hello World"}

class QueryRequest(BaseModel):
    text: str

@app.post("/process_query")
async def process_query(request: QueryRequest):
    # Step 1: Detect intent
    intent_result = classify_intent(request.text)
    predicted_label = intent_result['predicted_label']

    response = {
        "query": request.text,
        "intent": predicted_label
    }

    # Step 2: If it's a database query, generate SQL
    if predicted_label == "Database Query":
        sql_query = generate_sql(request.text)
        response['sql_query'] = sql_query

    return response
