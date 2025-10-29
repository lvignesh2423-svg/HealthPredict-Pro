"""Example usage of zerobounce_api.verify_email

This script demonstrates how to call the helper. It does not ship an API key;
set the ZEROBOUNCE_API_KEY environment variable or pass a key directly.
"""
import os
from zerobounce_api import verify_email, is_valid_for_registration

API_KEY = os.environ.get('ZEROBOUNCE_API_KEY', '')  # set this before testing
EMAIL = 'user@example.com'

if __name__ == '__main__':
    if not API_KEY:
        print('No ZeroBounce API key found. Set ZEROBOUNCE_API_KEY env variable to test.')
    else:
        result = verify_email(API_KEY, EMAIL)
        print('API result:')
        print(result)
        ok = is_valid_for_registration(result)
        print('Accept for registration:', ok)
