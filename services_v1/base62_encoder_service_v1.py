from django.db import IntegrityError, transaction
import secrets
import string

# 62 safe URL characters
BASE62_ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase


def generate_short_code(length: int = 6) -> str:
    """Generates a secure, random, unpredictable short code."""
    return "".join(secrets.choice(BASE62_ALPHABET) for _ in range(length))


# def save_url_with_unique_code(long_url, max_retries=5):
#     for attempt in range(max_retries):
#         short_code = generate_short_code(length=6)

#         try:
#             with transaction.atomic():
#                 # Assuming your model has a unique=True constraint on short_code
#                 link = URLShortener.objects.create(
#                     id=uuid.uuid7(),  # Your Primary Key
#                     long_url=long_url,
#                     short_code=short_code
#                 )
#                 return link
#         except IntegrityError:
#             # Collision occurred! Loop repeats to try a new random code.
#             continue

#     raise Exception(
#         "Failed to generate a unique short code after multiple attempts.")
