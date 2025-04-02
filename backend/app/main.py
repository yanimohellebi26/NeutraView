from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "NeutraView API is running"}
