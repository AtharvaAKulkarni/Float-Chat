from fastapi import FastAPI
from pydantic import BaseModel

# Import your separate modules
from intent_classifi.classifier import classify_intent
from sql_generator.sql_gen import generate_sql
from sql_generator.sql_gen import fire_sql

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

@app.post("/get-trajectory")
async def get_trajectory(request: QueryRequest):
    query = f"""
    SELECT DISTINCT ON (DATE(time)) 
        time AS obs_time, latitude, longitude
    FROM temp
    WHERE platform_number = {request.text}
      AND latitude BETWEEN -90 AND 90
      AND longitude BETWEEN -180 AND 180
    ORDER BY DATE(time), time DESC
    LIMIT 35;
    """
    return fire_sql(query)

@app.get("/get-all-floats")
async def get_all_floats():
    query=f"""
        SELECT platform_number, latitude, longitude, platform_type, time
        FROM latest_float_positions
        ORDER BY platform_number;
    """
    return {"response": fire_sql(query)}