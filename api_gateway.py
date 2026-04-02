from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import json
import postgres_db

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.get("/")
def read_root():
    return read_data()

def read_data():
    conn = postgres_db.create_connection('','','')
    if conn:
        data = postgres_db.query_data(conn)
        conn.close()
        return {"data": data}
    return {"data": []}



@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}

'''
# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Models ----------

class Item(BaseModel):
    id: Optional[int] = None
    name: str
    description: Optional[str] = None
    price: float
    created_at: Optional[datetime] = None

class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None

# ---------- In-memory "database" ----------

items_db: dict[int, Item] = {
    1: Item(id=1, name="Widget A", description="A great widget", price=9.99, created_at=datetime.now()),
    2: Item(id=2, name="Widget B", description="An even better widget", price=19.99, created_at=datetime.now()),
}
next_id = 3


# ---------- Routes ----------

@app.get("/")
def root():
    return {"message": "Welcome to My FastAPI Backend", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now()}


# GET all items
@app.get("/items", response_model=List[Item])
def get_items():
    return list(items_db.values())


# GET single item
@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return items_db[item_id]


# POST create item
@app.post("/items", response_model=Item, status_code=201)
def create_item(item: Item):
    global next_id
    item.id = next_id
    item.created_at = datetime.now()
    items_db[next_id] = item
    next_id += 1
    return item


# PUT update item
@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, update: ItemUpdate):
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    stored = items_db[item_id]
    updated_data = update.model_dump(exclude_unset=True)
    items_db[item_id] = stored.model_copy(update=updated_data)
    return items_db[item_id]


# DELETE item
@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    del items_db[item_id]
    return {"message": f"Item {item_id} deleted successfully"}


'''