from hello_world.user import create_user


def main() -> None:
    name: int = input("What's your name? ")
    print(f"Hello, {name}!")


if __name__ == "__main__":
    main()
