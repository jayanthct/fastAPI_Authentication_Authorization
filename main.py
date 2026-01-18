import datetime
from fastapi import FastAPI
from Auth.router import auth_router
from Controllers.Projects.project_controller import router as project_router
from Database.db import Base
from Database.db import engine


app = FastAPI()

@app.middleware("http")
async def logger(request, call_next):
    print(f"Request: {request.method} {request.url} {datetime.datetime.now()}")
    response = await call_next(request)
    print(f"Response: {response.status_code}")
    return response

Base.metadata.create_all(bind=engine)

app.include_router(auth_router)
app.include_router(project_router)
