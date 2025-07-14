from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework import status
from core.serializers import UserSignupSerializer, LoginSerializer, SetPhoneSerializer, SquirllIDSerializer, PasswordResetRequestSerializer, PasswordResetConfirmSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from rest_framework.permissions import IsAuthenticated
from core.services.phone_auth import send_phone_verification_otp, verify_and_set_phone, OTPGenerationError, InvalidOTPError, OTPExpiredError, PhoneAuthError
from core.services.email_verification import (
    send_verification_email, 
    verify_email_token, 
    resend_verification_email,
    EmailVerificationError,
    TokenExpiredError,
    TokenNotFoundError,
    TokenAlreadyUsedError
)
from core.services.password_reset import (
    send_password_reset_email,
    verify_password_reset_token,
    reset_user_password,
    PasswordResetError,
    TokenExpiredError as PasswordResetTokenExpiredError,
    TokenNotFoundError as PasswordResetTokenNotFoundError,
    TokenAlreadyUsedError as PasswordResetTokenAlreadyUsedError,
    UserNotFoundError
)
from rest_framework import serializers
import io
from django.http import HttpResponse
import qrcode
from django.db import connection
from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.utils.google_utils import verify_google_id_token
from core.utils.apple_utils import verify_apple_id_token
from rest_framework.throttling import AnonRateThrottle

import logging
logger = logging.getLogger(__name__)

User = get_user_model()
# Create your views here.
@api_view(["POST"])
def signup(request):
    signupserializer = UserSignupSerializer(data=request.data)
    if not signupserializer.is_valid():
        return Response(signupserializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    user = signupserializer.save()
    
    # Send verification email
    email_sent = send_verification_email(user, request)
    if not email_sent:
        logger.warning(f"Failed to send verification email to {user.email}")
    
    # Generate JWT tokens for the new user (even if email is not verified)
    refresh = RefreshToken.for_user(user)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    response_data = {
        "status": "success",
        "message": "Account created successfully. Please check your email to verify your account.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "email_verification_sent": email_sent,
        "requires_email_verification": True,
    }
    
    return Response(response_data, status=status.HTTP_201_CREATED)


def verify_email(request, token):
    """
    Verify email using the token sent in verification email.
    GET /core/auth/verify-email/<token>/
    """
    try:
        user = verify_email_token(token)
        logger.info(f"Email verified successfully for user {user.email}")
        
        # Render success page
        return render(request, 'core/emails/email_verification_success.html', {
            'user': user,
        })
        
    except TokenNotFoundError:
        logger.warning(f"Invalid verification token attempted: {token}")
        return render(request, 'core/emails/email_verification_error.html', {
            'error_message': 'Invalid verification link. Please check your email for the correct link or request a new one.',
            'error_type': 'invalid',
        }, status=400)
        
    except TokenExpiredError:
        logger.warning(f"Expired verification token attempted: {token}")
        return render(request, 'core/emails/email_verification_error.html', {
            'error_message': 'This verification link has expired. Please request a new verification email.',
            'error_type': 'expired',
        }, status=400)
        
    except TokenAlreadyUsedError:
        logger.warning(f"Already used verification token attempted: {token}")
        return render(request, 'core/emails/email_verification_error.html', {
            'error_message': 'This verification link has already been used. Your email may already be verified.',
            'error_type': 'used',
        }, status=400)
        
    except Exception as e:
        logger.error(f"Unexpected error during email verification: {str(e)}")
        return render(request, 'core/emails/email_verification_error.html', {
            'error_message': 'An unexpected error occurred while verifying your email. Please try again.',
            'error_type': 'general',
        }, status=500)

