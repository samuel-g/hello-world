def create_user(first_name: str, last_name: str) -> dict:
    return {"first_name": first_name, "last_name": last_name}


user = create_user("John", "Doe1")
print(user)
