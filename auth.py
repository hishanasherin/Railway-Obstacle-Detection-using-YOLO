"""
Authentication Module for Railway Control Room
Handles user login with hardcoded admin credentials
"""


class AuthManager:
    """Manages authentication for the control room application"""
    
    # Hardcoded admin credentials
    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"
    
    def __init__(self):
        self.is_authenticated = False
        self.current_user = None
    
    def validate_login(self, username: str, password: str) -> bool:
        """
        Validate login credentials
        
        Args:
            username: The username to validate
            password: The password to validate
            
        Returns:
            bool: True if credentials are valid, False otherwise
        """
        if username == self.ADMIN_USERNAME and password == self.ADMIN_PASSWORD:
            self.is_authenticated = True
            self.current_user = username
            return True
        return False
    
    def logout(self):
        """Logout the current user"""
        self.is_authenticated = False
        self.current_user = None
    
    def is_logged_in(self) -> bool:
        """Check if a user is currently logged in"""
        return self.is_authenticated


if __name__ == "__main__":
    # Test the auth manager
    auth = AuthManager()
    
    print("Testing invalid credentials...")
    result = auth.validate_login("wrong", "wrong")
    print(f"Result: {result}")  # Should be False
    
    print("\nTesting valid credentials...")
    result = auth.validate_login("admin", "admin123")
    print(f"Result: {result}")  # Should be True
    print(f"Logged in: {auth.is_logged_in()}")
    print(f"Current user: {auth.current_user}")
