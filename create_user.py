import sys
import os
from dotenv import load_dotenv

# Add src to Python path
sys.path.insert(0, os.path.join(os.getcwd(), 'src'))

# Load environment variables
load_dotenv()

from landppt.auth.auth_service import auth_service
from landppt.database.database import SessionLocal

def create_neil():
    db = SessionLocal()
    try:
        # First check if user exists
        existing_user = auth_service.get_user_by_username(db, "neil")
        if existing_user:
            print(f"User 'neil' already exists. Updating password...")
            auth_service.update_user_password(db, existing_user, "neil")
            print("Password updated successfully.")
            return

        user = auth_service.create_user(
            db=db,
            username="neil",
            password="neil",
            is_admin=True
        )
        print(f"User {user.username} created successfully with is_admin=True.")
    except Exception as e:
        print(f"Error creating user: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    create_neil()
