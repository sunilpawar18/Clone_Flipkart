import secrets


def generate_otp(length: int = 6) -> str:
    if length < 1:
        raise ValueError("OTP length must be at least 1")
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"
