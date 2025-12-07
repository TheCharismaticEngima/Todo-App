from datetime import timedelta, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette import status

from ..database import SessionLocal
from ..models import Users
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from fastapi.templating import Jinja2Templates

router = APIRouter(
    prefix = '/auth',
    tags = ['auth']
)

SECRET_KEY = 'Hx3jr4nd8dhi3h98o0dhj93hdi9d984f8d8d0dh4hso4hd7sl373skf0s343e87os3e0s'
ALGORITHM = 'HS256'

bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated = 'auto') #default setup information for our passlib to work properly
oauth2_bearer = OAuth2PasswordBearer(tokenUrl = 'auth/token')



class CreateUserRequest(BaseModel):
    email: str
    username: str
    first_name : str
    last_name : str
    password : str
    role: str
    phone_number : str

class Token(BaseModel):
    access_token : str
    token_type: str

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

templates = Jinja2Templates(directory="TodoApp/templates")

###Pages
@router.get("/login-page")
def render_login_page(request:Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/register-page")
def render_register_page(request:Request):
    return templates.TemplateResponse("register.html", {"request": request})

###End-points
#Checks username and password , if both are correct it returns the user object
def authenticate_user(username:str, password :str, db):
    # Get the user from the database
    user = db.query(Users).filter(Users.username == username).first() #user holds a Python object that represents one row from the Users table where the username matches.
    if not user:
        return False
    #Check if the password is correct
    #bcrypt_context.verify takes the plain password, hashes it internally, and sees if it fits the stored hash
    if not bcrypt_context.verify(password [:72], user.hashed_password):
     return False
    #If both are correct, return true
    #user is returned to pass the logged-in user’s information
    return user

def create_access_token(username:str, user_id: int, role:str,expires_delta: timedelta):
    encode = {'sub': username, 'id' : user_id, 'role':role}  # This dictionary stores the data that will be placed inside the JWT token.
                                                # "sub": common claim meaning “subject”, usually the username. Most JWT systems use sub for the user’s identity
                                                # "id": the user's ID
    expires = datetime.now(timezone.utc) + expires_delta #Gets the current date and time and add the token lifespan
    encode.update({'exp': expires}) #Add the expiration to the token data
    return jwt.encode(encode, SECRET_KEY, algorithm = ALGORITHM) #Create and return the JWT token


async def get_current_user(token:Annotated[str, Depends(oauth2_bearer)]): #This function receives a JWT token, .oauth2_bearer extracts the token automatically.
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms = [ALGORITHM])  #token → the JWT token you got
                                                                        # SECRET_KEY → used to verify the token
                                                                        # ALGORITHM → must match the one used when creating the token

        username : str = payload.get('sub') #Extract username
        user_id : int = payload.get('id')  # Extract user_id
        user_role = str = payload.get('role') #Extracts role
        if username is None or user_id is None:
            raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,detail = 'Could not validate user')
        return {'username': username, 'id' : user_id, 'user_role': user_role}
    except JWTError: raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,detail = 'Could not validate user')




@router.post("/", status_code = status.HTTP_201_CREATED)
async def create_user(db: db_dependency, create_user_request:CreateUserRequest):
    create_user_model = Users(
        email=create_user_request.email,
        username=create_user_request.username,
        first_name=create_user_request.first_name,
        last_name=create_user_request.last_name,
        role=create_user_request.role,
        hashed_password=bcrypt_context.hash(create_user_request.password[:72]), #transform our password into long string
        is_active=True,
        phone_number  = create_user_request.phone_number
    )
    db.add(create_user_model)
    db.commit()


@router.post("/token", response_model = Token)
#FastAPI reads the username and password sent by the user.
# These values go inside form_data.
# So form_data.username is the username they typed.
#And form_data.password is the password they typed.
async def login_for_access_token(form_data:Annotated[OAuth2PasswordRequestForm, Depends()], db:db_dependency):
    user = authenticate_user(form_data.username,form_data.password,db)
    if not user:
        raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,detail = 'Could not validate user')
    token = create_access_token(user.username,user.id,user.role,timedelta(minutes = 20))
    return {'access_token': token, 'token_type': 'bearer'}
