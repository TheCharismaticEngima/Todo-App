from typing import Annotated
from fastapi import APIRouter, Depends, Path, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from starlette import status


from ..models import Todos
from ..database import  SessionLocal

from .auth import get_current_user
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="TodoApp/templates")



router = APIRouter(
    prefix= '/todos',
    tags= ['todos']
)


#This function opens a database connection, lets other functions use it,and then closes it after use.
def get_db():
    db = SessionLocal() #SessionLocal() creates a new session (connection) to the database
    try:
        yield db #yield db temporarily gives the database connection to another function
    finally:
        db.close()



#Whenever a function needs a database, give it one by calling get_db()
#Annotated lets you add extra information to a type.
#Session is the type of the object — a database session made by SQLAlchemy
#Depends(get_db) tells FastAPI to call the get_db() function automatically whenever something needs the database.
db_dependency = Annotated [Session, Depends (get_db)]
#FastAPI should automatically run get_current_user() and give me the user info as a dictionary.”
user_dependency = Annotated [dict, Depends(get_current_user)]

#Pydantic Object
class TodoRequest(BaseModel):
    title : str = Field(min_length = 4)
    description : str = Field (min_length = 4,max_length = 100)
    priority: int = Field(gt = 0, lt = 6)
    complete : bool

def redirect_to_login():
    redirect_response = RedirectResponse(url="/auth/login-page",status_code=status.HTTP_302_FOUND)
    redirect_response.delete_cookie(key="access_token")
    return redirect_response



### Pages  ###
@router.get("/todo-page")
async def render_todo_page(request: Request, db: db_dependency):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()

        todos = db.query(Todos).filter(Todos.owner_id == user.get("id")).all()
        return templates.TemplateResponse("todo.html", {"request": request, "todos": todos, "user": user})
    except:
        return redirect_to_login()

@router.get('/add-todo-page')
async def render_todo_page(request:Request):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()
        return templates.TemplateResponse("add-todo.html", {"request": request, "user": user})
    except:
        return redirect_to_login()

@router.get("/edit-todo-page/{todo_id}")
async def render_edit_todo_page(request: Request, todo_id: int, db: db_dependency):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()
        todo = db.query(Todos).filter(Todos.id == todo_id).first()
        return templates.TemplateResponse("edit-todo.html", {"request": request, "todo": todo, "user": user})
    except:
        return redirect_to_login()

###End Points ###

@router.get("/", status_code = status.HTTP_200_OK)
async def read_all(user: user_dependency,db:db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')
    return db.query(Todos).filter(Todos.owner_id == user.get('id')).all()

@router.get("/todo/{todo_id}", status_code = status.HTTP_200_OK)
async def read_todo(user:user_dependency,db:db_dependency, todo_id: int = Path(gt =0)):
    if user is None:
        raise HTTPException(status_code = 401, detail = 'Authentication Failed')
    #the database connection is preparing to search inside the Todos table, but the query hasn’t run yet
    # db → your database connection (session)
    # .query(Todos) → tells SQLAlchemy:
    todo_model = db.query(Todos).filter(Todos.id == todo_id).filter(Todos.owner_id == user.get('id')).first()
    if todo_model is not None:
        return todo_model
    raise HTTPException(status_code = 404, detail = 'Todo not found.')

@router.post("/todo", status_code = status.HTTP_201_CREATED)
async def create_todo(user: user_dependency, db:db_dependency, todo_request: TodoRequest):
    if user is None:
        raise HTTPException(status_code = 401, detail = 'Authentication Failed')
    todo_model = Todos(**todo_request.model_dump(), owner_id = user.get('id'))  #Converting Dictionary
    db.add(todo_model)
    db.commit()



@router.put("/todo/{todo_id}", status_code = status.HTTP_204_NO_CONTENT)
async def update_todo(user: user_dependency,db: db_dependency,  todo_request: TodoRequest, todo_id : int = Path(gt =0)):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')
    todo_model = db.query(Todos).filter(Todos.id == todo_id).filter(Todos.owner_id == user.get('id')).first()
    if todo_model is None:
        raise HTTPException(status_code = 404, detail = 'Todo not found')

#TodoRequest → is the class, like a blueprint. You cannot use the class directly because it has no actual data
#It only defines the structure of the data (fields, types, rules).
#todo_request → is an instance of that class.
#todo_request.title is client-inputted data.
#todo_request → the data the client sent in the request.todo_model → the database object that stores a todo.

    # Initialized Variable = Pydantic Object
    todo_model.title = todo_request.title
    todo_model.description = todo_request.description
    todo_model.priority = todo_request.priority
    todo_model.complete = todo_request.complete

    db.add(todo_model)
    db.commit()

@router.delete("/todo/{todo_id}", status_code = status.HTTP_204_NO_CONTENT)
async def delete_todo(user: user_dependency,db:db_dependency, todo_id: int = Path (gt = 0)):
    if user is None:
        raise HTTPException(status_code=401, detail='Authentication Failed')
    todo_model = db.query(Todos).filter(Todos.id == todo_id).filter(Todos.owner_id == user.get('id')).first()
    if todo_model is None:
        raise HTTPException(status_code = 404 , detail = 'Todo not found')
    db.query(Todos).filter(Todos.id == todo_id).filter(Todos.owner_id == user.get('id')).delete()
    db.commit()





