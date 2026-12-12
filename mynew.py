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

otp_store = {}

OTP_TTL = 300
MAX_TRIES = 3


@app.get("/")
def home():
    return {"message": "API Running"}


@app.post("/insert")
def insert_user(user: User):

    conn = creatconn()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO User(mobile)
            VALUES(%s)
            """,
            (user.mobile,)
        )

        conn.commit()

        return {
            "message": "User saved",
            "usid": cursor.lastrowid
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))

    finally:
        cursor.close()
        conn.close()


@app.post("/insertAddress")
def insert_address(addr: Address):

    conn = creatconn()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO Address(
                usid,
                pincode,
                landmark,
                state,
                latitude,
                longitude,
                location_name
            )
            VALUES(%s,%s,%s,%s,%s,%s,%s)
            """,
            (
                addr.usid,
                addr.pincode,
                addr.landmark,
                addr.state,
                addr.latitude,
                addr.longitude,
                addr.location_name
            )
        )

        conn.commit()

        return {
            "message": "Address saved",
            "adsid": cursor.lastrowid
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))

    finally:
        cursor.close()
        conn.close()


@app.get("/display")
def display():

    conn = creatconn()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("SELECT * FROM User")

        return cursor.fetchall()

    except Exception as e:
        raise HTTPException(500, str(e))

    finally:
        cursor.close()
        conn.close()


@app.post("/send-otp")
def send_otp(req: OtpRequest):

    try:
        otp = otpGenerator(req.email)

        otp_store[req.email] = {
            "otp": otp,
            "expiry": time.time() + OTP_TTL,
            "tries": 0
        }

        return {"message": "OTP Sent"}

    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=500,
            detail="Could not send OTP"
        )


@app.post("/verify-otp")
def verify_otp(req: OtpVerify):

    record = otp_store.get(req.email)

    if not record:
        raise HTTPException(
            status_code=400,
            detail="No OTP Requested"
        )

    if time.time() > record["expiry"]:
        del otp_store[req.email]

        raise HTTPException(
            status_code=400,
            detail="OTP Expired"
        )

    if record["tries"] >= MAX_TRIES:
        del otp_store[req.email]

        raise HTTPException(
            status_code=429,
            detail="Too many attempts"
        )

    if req.otp != record["otp"]:

        record["tries"] += 1

        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    del otp_store[req.email]

    return {
        "otp": "ok",
        "verified": True
    }
