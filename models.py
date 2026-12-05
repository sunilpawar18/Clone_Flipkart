from pydantic import BaseModel




class OtpRequest(BaseModel):
    email: str


class OtpVerify(BaseModel):
    email: str
    otp: str


class Address(BaseModel):
    usid: int
    pincode: str | None = None
    landmark: str | None = None
    state: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    location_name: str | None = None