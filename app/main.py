from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import uvicorn
from db import create_db_and_tables, SessionDep, Debt, select
from sqlmodel import SQLModel


app = FastAPI()


app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")

class DebtCreate(SQLModel):
    title: str
    amount: int
    is_paid: bool = False


@app.on_event("startup")
def on_startup():
    create_db_and_tables()



@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Главная"}
    )

@app.get('/debts', response_class=HTMLResponse)
def get_debts(request: Request, session: SessionDep):
    statement = select(Debt)
    debts = session.exec(statement).all()

    total_amount = sum(debt.amount for debt in debts if not debt.is_paid)
    return templates.TemplateResponse(
        request=request,
        name='debts.html',
        context={
            'title': 'Debts',
            'debts': debts,
            'total_amount': total_amount
        }
    )
@app.post('/debts/create',)
def create_debt_from_form(
     title: str = Form(...),
    amount: int = Form(...),
    is_paid: bool = Form(False),
    session: SessionDep = None
):
    new_debt = Debt(
        title=title,
        amount=amount,
        is_paid=is_paid
)
    session.add(new_debt)
    session.commit()
    return RedirectResponse(url="/debts", status_code=303)


@app.post("/debts")
def create_debt(debt_data: DebtCreate, session: SessionDep):
    new_debt = Debt(
        title=debt_data.title,
        amount=debt_data.amount,
        is_paid=debt_data.is_paid
    )

    session.add(new_debt)
    session.commit()
    session.refresh(new_debt)

    return new_debt


@app.post("/debts/{debt_id}/delete")
def delete_debt(debt_id: int, session: SessionDep):
    debt = session.get(Debt, debt_id)

    if debt is None:
        raise HTTPException(status_code=404, detail="Debt not found")
    
    session.delete(debt)
    session.commit()
    return RedirectResponse(url="/debts", status_code=303)
 

@app.post('/debts/{debt_id}/change_status')
def update_status(debt_id: int, session: SessionDep):
    debt = session.get(Debt, debt_id)

    if not debt:
        return {"error": "Debt not found"}

    debt.is_paid = not debt.is_paid

    session.commit()

    return RedirectResponse(url="/debts", status_code=303)









    

if __name__ == "__main__":
    uvicorn.run(app='main:app',reload=True)
