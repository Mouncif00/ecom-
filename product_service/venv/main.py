from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware 
from sqlalchemy.orm import Session
import models, schemas, crud
from database import engine, get_db
from search import create_index, index_product, search_products
from fastapi import Query
from fastapi import FastAPI, Depends, Query, HTTPException




models.Base.metadata.create_all(bind=engine)
create_index()  # Initialize Elasticsearch index

app = FastAPI(title="Product Service")
# 👇 Allow React frontend to access FastAPI
origins = [
    "http://localhost:3000",  # React dev server
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Product Service API"}


# ----- CATEGORY -----
@app.post("/categories/", response_model=schemas.Category)
def create_category(category: schemas.CategoryCreate, db: Session = Depends(get_db)):
    return crud.create_category(db=db, category=category)

@app.get("/categories/", response_model=list[schemas.Category])
def get_all_categories(db: Session = Depends(get_db)):
    return crud.get_categories(db=db)




@app.delete("/categories/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    category = db.query(models.Category).filter(models.Category.id == category_id).first()

    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    # Optional: delete products in that category
    products = db.query(models.Product).filter(models.Product.category_id == category_id).all()
    for p in products:
        db.delete(p)

    db.delete(category)
    db.commit()

    return {"message": "Category deleted successfully", "id": category_id}






# ----- PRODUCT -----
@app.post("/products/", response_model=schemas.Product)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    db_product = crud.create_product(db=db, product=product)
    # Add product to Elasticsearch index
    product_data = {
        "id": db_product.id,
        "name": db_product.name,
        "description": db_product.description,
        "price": db_product.price,
        "stock": db_product.stock,
        "image": db_product.image,
        "category": db_product.category.name if db_product.category else "unknown"
    }
    index_product(product_data)
    return db_product

@app.get("/products/", response_model=list[schemas.Product])
def get_all_products(db: Session = Depends(get_db)):
    return crud.get_products(db=db)



@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()
    return {"message": "Product deleted successfully", "id": product_id}




# ----- SEARCH -----
@app.get("/search/")
def search(query: str = Query(..., min_length=1)):
    results = search_products(query)
    return {"results": results}




@app.get("/products/filter")
def filter_products(
    min_price: float = Query(0),
    max_price: float = Query(999999),
    category_id: int | None = None,
    sort_by: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Product)

    query = query.filter(models.Product.price >= min_price, models.Product.price <= max_price)

    if category_id:
        query = query.filter(models.Product.category_id == category_id)

    if sort_by == "price_asc":
        query = query.order_by(models.Product.price.asc())
    elif sort_by == "price_desc":
        query = query.order_by(models.Product.price.desc())
    elif sort_by == "newest":
        query = query.order_by(models.Product.id.desc())

    return query.all()



