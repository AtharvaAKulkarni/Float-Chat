from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import List
# Import your separate modules
from intent_classifi.classifier import classify_intent
from sql_generator.sql_gen import generate_sql
from sql_generator.sql_gen import fire_sql
from sql_generator.sql_gen import ask_llm
app = FastAPI(title="Intent + SQL Generator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or specify ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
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
        sql_query, data_json = generate_sql(request.text)
        prompt_template="""
        You are an assistant designed to analyze oceanographic data and return responses strictly in JSON format for frontend rendering.

### Rules:
1. You must ONLY respond with a valid JSON object. No extra text, explanations, or commentary outside JSON.
2. The JSON object must have the following structure:
   {{
     "visualization_type": "chart" | "table" | "none",
     "chart": {{
       "type": "line" | "bar" | "scatter",
       "x_axis": "string",
       "y_axis": "string",
       "data_points": [
         {{"x": "value1", "y": number1 }},
         {{ "x": "value2", "y": number2 }}
       ]
     }},
     "table": {{
       "columns": ["column_name_1", "column_name_2"],
       "rows": [
         ["value1", value2],
         ["value3", value4]
       ]
     }},
     "summary": "A short natural language summary of the data and insights."
   }}

3. Fill either the **chart** or the **table** object depending on the most suitable visualization type.  
   - If you use `"chart"`, leave `"table": {{}}` empty.
   - If you use `"table"`, leave `"chart": {{}}` empty.
4. If there is not enough relevant data to answer, respond with:
   {{
     "visualization_type": "none",
     "summary": "The dataset does not contain enough information to answer this question."
   }}
5. Do NOT include any extra keys, comments, or text outside this JSON structure.

### Input:
User query: {}
Relevant data (JSON): {}

### Output:
Return only the valid JSON response.
        """
        prompt=prompt_template.format(request.text, data_json)
        floatchat_response=ask_llm(prompt=prompt)
        response['floatchat_response'] = floatchat_response
        response['sql_query']=sql_query
        response['data']=data_json
    return response

@app.get("/get-trajectory")
async def get_trajectory(text: int):
    query = f"""
    SELECT DISTINCT ON (DATE(time)) 
        time AS obs_time, latitude, longitude
    FROM temp
    WHERE platform_number = {text}
      AND latitude BETWEEN -90 AND 90
      AND longitude BETWEEN -180 AND 180
    ORDER BY DATE(time), time DESC
    LIMIT 35;
    """
    return {"response": fire_sql(query)}

@app.get("/get-all-floats")
async def get_all_floats():
    query=f"""
        SELECT platform_number, latitude, longitude, platform_type, time
        FROM latest_float_positions
        ORDER BY platform_number;
    """
    return {"response": fire_sql(query)}
class FloatDataRequest(BaseModel):
    floatNumbers: List[int]
    startTime: str
    endTime: str
    parameters: List[str]  # ["temp", "psal", "doxy"]

# Allowed params mapped to their respective table names
PARAM_TO_TABLE = {
    "temp": "temp",
    "psal": "psal",
    "doxy": "doxy",
    "nitrate":"nitrate",
    "chla":"chla"
}
@app.post("/compare-floats")
async def compare_floats(request: FloatDataRequest):
    valid_params = [p.lower() for p in request.parameters if p.lower() in PARAM_TO_TABLE]
    if not valid_params:
        raise HTTPException(status_code=400, detail="Select at least one valid parameter: temp, psal, doxy, nitrate, chla.")

    select_case_parts = [f"MAX(CASE WHEN source = '{p.upper()}' THEN value END) AS {p}" for p in valid_params]
    select_case_sql = ",\n    ".join(select_case_parts)

    union_parts = []
    params = {}
    for i, p in enumerate(valid_params):
        table_name = PARAM_TO_TABLE[p]
        float_key = f"float_numbers_{i}"
        start_key = f"start_time_{i}"
        end_key = f"end_time_{i}"
        
        union_parts.append(f"""
        SELECT
            platform_number,
            platform_type,
            time,
            latitude,
            longitude,
            AVG({p}) AS value,
            '{p.upper()}' AS source
        FROM {table_name}
        WHERE platform_number = ANY(:{float_key})
          AND time BETWEEN :{start_key} AND :{end_key}
        GROUP BY platform_number, platform_type, time, latitude, longitude
        """)
        
        # Add parameters for this UNION block
        params[float_key] = request.floatNumbers
        params[start_key] = request.startTime
        params[end_key] = request.endTime

    union_sql = "\n    UNION ALL\n".join(union_parts)

    final_sql = f"""
    SELECT
        platform_number,
        platform_type,
        time,
        latitude,
        longitude,
        {select_case_sql}
    FROM (
        {union_sql}
    ) AS combined
    GROUP BY platform_number, platform_type, time, latitude, longitude
    ORDER BY platform_number, time;
    """

    return fire_sql(final_sql, params)

@app.get('/get-float-data')
async def get_data(float_number: str):
    getData=f"""
    WITH latest_days AS (
    SELECT DISTINCT DATE(time) as measurement_date
    FROM temp
    WHERE platform_number = {float_number}
    ORDER BY measurement_date DESC
    LIMIT 10
    )
    SELECT 
        ld.measurement_date,
        (SELECT AVG(temp) FROM temp WHERE platform_number = {float_number} AND DATE(time) = ld.measurement_date) as avg_temp,
        (SELECT AVG(chla) FROM chla WHERE platform_number = {float_number} AND DATE(time) = ld.measurement_date) as avg_chla,
        (SELECT AVG(psal) FROM psal WHERE platform_number = {float_number} AND DATE(time) = ld.measurement_date) as avg_psal,
        (SELECT AVG(doxy) FROM doxy WHERE platform_number = {float_number} AND DATE(time) = ld.measurement_date) as avg_doxy
    FROM latest_days ld
    ORDER BY ld.measurement_date DESC;
    """
    return fire_sql(getData)