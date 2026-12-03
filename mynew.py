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
class Student(BaseModel):
    name:str
    mobile:str
    addresss:str

#regestration of mobile number
@app.post("/insert")
def insert(user:Student):
    con=creatconn()
    cursor=con.cursor()
    query="insert into User (mobile)(%s)"
    try:
        cursor.execute(query,(user.mobile,))
        con.commit()
    except Exception as e:
        print(e)
    cursor.close()
    con.close()    
def read():
    return{"hello":"world"}