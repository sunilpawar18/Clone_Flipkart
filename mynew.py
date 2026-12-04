from fastapi import FastAPI
from mydb import creatconn
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
app=FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000","http://127.0.0.1:8000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
class User(BaseModel):
    name:str
    mobile:str
class Address(BaseModel):
   class Address(BaseModel):
    usid: int
    pincode: str | None = None
    landmark: str | None = None
    state: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    location_name: str | None = None


#regestration of mobile number
@app.post("/insert")
def insert(user:User):
    con=creatconn()
    cursor=con.cursor()
    query="insert into User (mobile) values(%s)"
    try:
        cursor.execute(query,(user.mobile,))
        con.commit()
    except Exception as e:
        print(e)
    cursor.close()
    con.close()


#insert Address
@app.post("/insertAddress")
def Addrinsert(addr: Address):
    conn = creatconn()
    cursor = conn.cursor()
    query = "INSERT INTO Address (usid, pincode) VALUES (%s, %s)"
    try:
        cursor.execute(query, (addr.usid, addr.pincode))
        conn.commit()
        return {"message": "Address saved", "adsid": cursor.lastrowid}
    except Exception as e:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

#display table
@app.get("/display")
def display():
    conn=creatconn()
    cursor=conn.cursor()
    query="select *from user"
    try:
        cursor.execute(query)
        row=cursor.fetchall()
    except Exception as e:
        print(e)
    cursor.close()
    conn.close()
    return row    
def read():
    return{"hello":"world"}
