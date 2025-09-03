from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import logging
from typing import Dict, Any, Optional

from app.core.config import settings
from app.services.supabase.users import UserService
from app.utils.jwt_handler import create_jwt_token, JWTError

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models for request/response
class SendOtpRequest(BaseModel):
    phone_number: str

class SendOtpResponse(BaseModel):
    success: bool
    order_id: Optional[str] = None
    message: str

class VerifyOtpRequest(BaseModel):
    phone_number: str
    otp: str
    order_id: str

class VerifyOtpResponse(BaseModel):
    success: bool
    message: str
    user_found: bool
    user_data: Optional[Dict[str, Any]] = None
    access_token: Optional[str] = None  # JWT token for WebSocket authentication
    token_type: Optional[str] = "bearer"  # Standard OAuth2 token type

class CreateUserRequest(BaseModel):
    # Required fields
    phone_number: str
    full_name: str
    gender: str
    date_of_birth: str  # YYYY-MM-DD format
    time_of_birth: str  # HH:MM:SS format
    place_of_birth: str
    birth_timezone: str
    timezone_offset: float
    user_role: str = "user"  # Default to "user"
    
    # Optional fields
    email: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    preferred_language: Optional[str] = None
    account_status: Optional[str] = None
    notification_preferences: Optional[str] = None
    subscriptionType: Optional[str] = None

class CreateUserResponse(BaseModel):
    success: bool
    message: str
    user_data: Optional[Dict[str, Any]] = None
    access_token: Optional[str] = None  # JWT token for WebSocket authentication
    token_type: Optional[str] = "bearer"  # Standard OAuth2 token type

@router.post("/send-otp", response_model=SendOtpResponse)
async def send_otp(request: SendOtpRequest):
    """
    Send OTP to the provided mobile number using OTPless service.
    
    Args:
        request: Contains phone_number
        
    Returns:
        success status, order_id, and message
    """
    try:
        logger.info(f"[OTP] Sending OTP to phone number: {request.phone_number}")
        
        # Prepare OTPless API request
        url = "https://auth.otpless.app/auth/otp/v1/send"
        
        payload = {
            "phoneNumber": request.phone_number,
            "otpLength": 4,
            "channel": "WHATSAPP",
            "expiry": 600,  # 10 minutes
            "template": "Your OTP for Astro is {{otp}}. Valid for 10 mins."
        }
        
        headers = {
            "Content-Type": "application/json",
            "clientId": settings.CLIENT_ID_OTP,
            "clientSecret": settings.CLIENT_SECRET_OTP,
            "appId": settings.APP_ID_OTP
        }
        
        # Make API call to OTPless
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            
        if response.status_code == 200:
            data = response.json()
            order_id = data.get("orderId")
            
            if order_id:
                logger.info(f"[OTP] OTP sent successfully to {request.phone_number}, orderId: {order_id}")
                return SendOtpResponse(
                    success=True,
                    order_id=order_id,
                    message="OTP sent successfully"
                )
            else:
                logger.warning(f"[OTP] No orderId received for phone number {request.phone_number}")
                return SendOtpResponse(
                    success=False,
                    message="Failed to send OTP - no order ID received"
                )
        else:
            logger.error(f"[OTP] Failed to send OTP. Status: {response.status_code}, Response: {response.text}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to send OTP: {response.text}"
            )
            
    except Exception as e:
        logger.error(f"[OTP] Error sending OTP to {request.phone_number}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error while sending OTP: {str(e)}"
        )

@router.post("/verify-otp", response_model=VerifyOtpResponse)
async def verify_otp(request: VerifyOtpRequest):
    """
    Verify OTP and check if user exists in database.
    
    Args:
        request: Contains phone_number, otp, and order_id
        
    Returns:
        success status, user_found flag, and user_data if exists
    """
    try:
        logger.info(f"[OTP] Verifying OTP for phone number: {request.phone_number}, orderId: {request.order_id}")
        
        # Step 1: Verify OTP with OTPless
        url = "https://auth.otpless.app/auth/otp/v1/verify"
        
        payload = {
            "phoneNumber": request.phone_number,
            "otp": request.otp,
            "orderId": request.order_id
        }
        
        headers = {
            "Content-Type": "application/json",
            "clientId": settings.CLIENT_ID_OTP,
            "clientSecret": settings.CLIENT_SECRET_OTP,
            "appId": settings.APP_ID_OTP
        }
        
        # Make API call to OTPless for verification
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            
        logger.info(f"[OTP] Verification API response - Status: {response.status_code}, Response: {response.text}")
            
        if response.status_code != 200:
            logger.error(f"[OTP] OTP verification failed. Status: {response.status_code}, Response: {response.text}")
            return VerifyOtpResponse(
                success=False,
                message=f"OTP verification failed - Status: {response.status_code}",
                user_found=False
            )
            
        data = response.json()
        is_verified = data.get("isOTPVerified", False)
        
        if not is_verified:
            logger.warning(f"[OTP] OTP verification failed for {request.phone_number}, orderId: {request.order_id}")
            return VerifyOtpResponse(
                success=False,
                message="Invalid OTP",
                user_found=False
            )
            
        logger.info(f"[OTP] OTP verification successful for {request.phone_number}, orderId: {request.order_id}")
        
        # Step 2: Check if user exists in database
        try:
            user_service = UserService()
            user = await user_service.get_user_by_phone_number(request.phone_number)
            
            if user:
                logger.info(f"[OTP] User found in database for phone {request.phone_number}: {user.get('user_id')}")
                
                # Generate JWT token for existing user
                try:
                    user_id = str(user.get('user_id'))
                    additional_claims = {
                        "phone_number": request.phone_number,
                        "user_role": user.get('user_role', 'user'),
                        "subscription_type": user.get('subscriptionType', 'free'),
                        "account_status": user.get('account_status', 'active')
                    }
                    
                    access_token = create_jwt_token(user_id, additional_claims)
                    logger.info(f"[JWT] Token generated successfully for existing user: {user_id}")
                    
                    return VerifyOtpResponse(
                        success=True,
                        message="OTP verification successful",
                        user_found=True,
                        user_data=user,
                        access_token=access_token,
                        token_type="bearer"
                    )
                    
                except JWTError as jwt_error:
                    logger.error(f"[JWT] Failed to generate token for user {user_id}: {str(jwt_error)}")
                    # Return success but without token - fallback for graceful degradation
                    return VerifyOtpResponse(
                        success=True,
                        message="OTP verification successful, but token generation failed",
                        user_found=True,
                        user_data=user
                    )
            else:
                logger.info(f"[OTP] No user found in database for phone {request.phone_number}")
                return VerifyOtpResponse(
                    success=True,
                    message="no user found",
                    user_found=False
                )
                
        except Exception as db_error:
            logger.error(f"[OTP] Database error while checking user {request.phone_number}: {str(db_error)}")
            # OTP was verified, but database check failed
            return VerifyOtpResponse(
                success=True,
                message="OTP verified successfully. Error checking user database.",
                user_found=False
            )
            
    except Exception as e:
        logger.error(f"[OTP] Error verifying OTP for {request.phone_number}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error while verifying OTP: {str(e)}"
        )

@router.post("/register", response_model=CreateUserResponse)
async def register_user(request: CreateUserRequest):
    """
    Register/create a new user in the system.
    
    Args:
        request: Contains all user details including required and optional fields
        
    Returns:
        success status, message, and user data if successful
    """
    try:
        logger.info(f"[REGISTER] Creating new user with phone: {request.phone_number}")
        
        # Convert request to dictionary
        user_data = {
            # Required fields
            "phone_number": request.phone_number,
            "full_name": request.full_name,
            "gender": request.gender,
            "date_of_birth": request.date_of_birth,
            "time_of_birth": request.time_of_birth,
            "place_of_birth": request.place_of_birth,
            "birth_timezone": request.birth_timezone,
            "timezone_offset": request.timezone_offset,
            "user_role": request.user_role,
        }
        
        # Add optional fields if provided
        optional_fields = {
            "email": request.email,
            "latitude": request.latitude,
            "longitude": request.longitude,
            "preferred_language": request.preferred_language,
            "account_status": request.account_status,
            "notification_preferences": request.notification_preferences,
            "subscriptionType": request.subscriptionType
        }
        
        # Only include optional fields that are not None
        for key, value in optional_fields.items():
            if value is not None:
                user_data[key] = value
        
        # Check if user already exists
        user_service = UserService()
        existing_user = await user_service.get_user_by_phone_number(request.phone_number)
        
        if existing_user:
            logger.warning(f"[REGISTER] User already exists with phone: {request.phone_number}")
            return CreateUserResponse(
                success=False,
                message="User already exists with this phone number"
            )
        
        # Create new user
        created_user = await user_service.create_user(user_data)
        
        logger.info(f"[REGISTER] User created successfully: {created_user.get('user_id')}")
        
        # Generate JWT token for new user
        try:
            user_id = str(created_user.get('user_id'))
            additional_claims = {
                "phone_number": request.phone_number,
                "user_role": request.user_role,
                "subscription_type": created_user.get('subscriptionType', 'free'),
                "account_status": created_user.get('account_status', 'active')
            }
            
            access_token = create_jwt_token(user_id, additional_claims)
            logger.info(f"[JWT] Token generated successfully for new user: {user_id}")
            
            return CreateUserResponse(
                success=True,
                message="User registered successfully",
                user_data=created_user,
                access_token=access_token,
                token_type="bearer"
            )
            
        except JWTError as jwt_error:
            logger.error(f"[JWT] Failed to generate token for new user {user_id}: {str(jwt_error)}")
            # Return success but without token - fallback for graceful degradation
            return CreateUserResponse(
                success=True,
                message="User registered successfully, but token generation failed",
                user_data=created_user
            )
        
    except ValueError as ve:
        logger.error(f"[REGISTER] Validation error for {request.phone_number}: {str(ve)}")
        raise HTTPException(
            status_code=400,
            detail=f"Validation error: {str(ve)}"
        )
        
    except Exception as e:
        logger.error(f"[REGISTER] Error creating user {request.phone_number}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error while registering user: {str(e)}"
        )
