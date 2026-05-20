import os


def pytest_configure():
    os.environ["AI_PROVIDER"] = "local"
    os.environ["AI_API_KEY"] = ""
