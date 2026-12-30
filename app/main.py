from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import analytics, auth, transactions
from app.database import Base, engine

Base.metadata.create_all(bind=engine)  # creates the tables if not there

app = FastAPI(title="Travel Agency Analytics API")
app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(analytics.router)


@app.exception_handler(RequestValidationError)
def bad_data(request: Request, exc: RequestValidationError):
    # Same shape as other errors: {"detail": "text"}
    message = "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in exc.errors())
    return JSONResponse(status_code=422, content={"detail": message})