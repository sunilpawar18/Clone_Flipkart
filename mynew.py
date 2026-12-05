import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mydb import creatconn
from models import User, Address, OtpRequest, OtpVerify
from OtpGenerator import otpGenerator

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

otp_store = {}   # {email: {"otp": str, "expiry": float, "tries": int}}
OTP_TTL = 300    # 5 minutes
MAX_TRIES = 3


# registration of mobile number
@app.post("/insert")
def insert(user: User):
    con = creatconn()
    cursor = con.cursor()
    try:
        cursor.execute("INSERT INTO User (mobile) VALUES (%s)", (user.mobile,))
        con.commit()
        return {"message": "User saved", "usid": cursor.lastrowid}
    except Exception as e:
        con.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        con.close()


# insert address
@app.post("/insertAddress")
def Addrinsert(addr: Address):
    conn = creatconn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Address (usid, pincode) VALUES (%s, %s)",
            (addr.usid, addr.pincode),
        )
        conn.commit()
        return {"message": "Address saved", "adsid": cursor.lastrowid}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# display table
@app.get("/display")
def display():
    conn = creatconn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM User")
        return cursor.fetchall()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# step 1: send OTP
@app.post("/send-otp")
def send_otp(req: OtpRequest):
    try:
        otp = otpGenerator(req.email)
    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail="Could not send OTP")
    otp_store[req.email] = {"otp": otp, "expiry": time.time() + OTP_TTL, "tries": 0}
    return {"message": "OTP sent"}


# step 2: verify OTP
@app.post("/verify-otp")
def verify_otp(req: OtpVerify):
    record = otp_store.get(req.email)
    if not record:
        raise HTTPException(status_code=400, detail="No OTP requested")

    if time.time() > record["expiry"]:
        del otp_store[req.email]
        raise HTTPException(status_code=400, detail="OTP expired")

    if record["tries"] >= MAX_TRIES:
        del otp_store[req.email]
        raise HTTPException(status_code=429, detail="Too many attempts, request a new OTP")

    if req.otp != record["otp"]:
        record["tries"] += 1
        raise HTTPException(status_code=400, detail="Invalid OTP")

    del otp_store[req.email]
    return {"otp": "ok"}


@app.get("/")
def read():
    return {"hello": "world"}
