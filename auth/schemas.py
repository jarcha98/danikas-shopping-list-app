from pydantic import BaseModel


class SignupRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    email: str = ""
    email_alerts_enabled: bool = False


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class ResendVerificationRequest(BaseModel):
    email: str


class VerifyEmailRequest(BaseModel):
    token: str


class PasskeyRegisterVerifyRequest(BaseModel):
    challenge_key: str
    credential: dict


class PasskeyLoginVerifyRequest(BaseModel):
    challenge_key: str
    credential: dict


class RoleUpdateRequest(BaseModel):
    role: str
