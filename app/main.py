from fastapi import FastAPI, Form, HTTPException, status
import os
from fastapi.templating import Jinja2Templates
from fastapi import Request
from fastapi import Response
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from models import Product, CreateProductDTO, UpdateProductDTO
from pydantic import BaseModel
from database import(
    create_tables,
    create_product,
    get_product_by_name,
    get_all_products,
    update_product,
    delete_product,
)

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
    },
}


app = FastAPI()



base_dir = os.path.dirname(os.path.abspath(__file__))
template_path = os.path.join(base_dir, "templates")
templates = Jinja2Templates(directory="templates")

@app.get("/login")
def get_login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

def fake_hash_password(password: str):
    return "fakehashed" + password


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")



from fastapi.responses import RedirectResponse

@app.post("/login")
async def login_post(
    response: Response, 
    username: str = Form(...), 
    password: str = Form(...)
):
    user_dict = fake_users_db.get(username)
    
    # We check if the user exists and if the password matches our fake hash
    # Note: In your DB, the password is "fakehashedsecret"
    if user_dict and password == "secret": # Since your hash function adds 'fakehashed'
        # 1. Create a redirect to the products page
        res = RedirectResponse(url="/products-page", status_code=status.HTTP_302_FOUND)
        # 2. Set a cookie so the browser remembers 'johndoe'
        res.set_cookie(key="session_user", value=username)
        return res
    
    # If login fails, send them back to the login page with an error
    return templates.TemplateResponse("login.html", {
        "request": {}, 
        "error": "Invalid username or password"
    })

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDb(User):
    hashed_password: str
# Correct: fake_decode_token is **outside** get_user
def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDb(**user_dict)
    return None  # if user not found


def fake_decode_token(token: str):
    user = get_user(fake_users_db, token)
    return user


  
    

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDb(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}


@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
# Ensure DB exists at startup
create_tables()


# ROOT

@app.get("/")
def root():
    return RedirectResponse(url="/login")


@app.get("/products-page")
def products_page(request: Request):
    # Try to get the user from the cookie
    user = request.cookies.get("session_user")
    
    if not user:
        # No cookie? Go back to login!
        return RedirectResponse(url="/login")

    products = get_all_products()
    return templates.TemplateResponse(
        "products.html",
        {
            "request": request,
            "products": products,
            "username": user # You can now show "Welcome, johndoe" in your HTML!
        }
    )

# products table page
@app.get("/products-table")
def products_table(request: Request):
    products = get_all_products()
    return templates.TemplateResponse(
        "products_table.html",
        {
            "request": request,
            "products": products
        }
    )


# product form page to create new product
@app.get("/products-form")
def products_form(request: Request):
    return templates.TemplateResponse(
        "product_form.html",
        {"request": request}
    )


# CREATE (JSON API – Swagger, Postman, etc.)
@app.post("/products", response_model=Product)
def create(dto: CreateProductDTO):
    existing = get_product_by_name(dto.name)
    if existing:
        raise HTTPException(status_code=409, detail="Product already exists")

    return create_product(dto)


# READ ALL
@app.get("/products", response_model=list[Product])
def read_all():
    return get_all_products()


# READ ONE
@app.get("/products/{name}", response_model=Product)
def read_one(name: str):
    product = get_product_by_name(name)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


# UPDATE
@app.put("/products/{name}", response_model=Product)
def update(name: str, dto: UpdateProductDTO):
    product = update_product(name, dto)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


# DELETE
@app.delete("/products/{name}")
def delete(name: str): #defines function that will respond to DELETE requests at the /products/{name} endpoint
    success = delete_product(name) # calls the delete_product function from database
    if not success: # checks if the deletion was unsuccessful
        raise HTTPException(status_code=404, detail="Product not found") # raises 404 error if product not found
    return ""


# new endpoint to create product via form
@app.post("/products-form")
def create_from_form(
    request: Request,
    name: str = Form(...),
    price: float = Form(...),
    in_stock: bool = Form(False),
    image_url: str = Form("https://via.placeholder.com/200?text=No+Image"),
):
    dto = CreateProductDTO(
        name=name,
        price=price,
        in_stock=in_stock,
        image_url=image_url
    )

    existing = get_product_by_name(dto.name)
    if existing:
        raise HTTPException(status_code=409, detail="Product already exists")

    create_product(dto)

    # Return success status - frontend will handle the reload
    return {"status": "success"}