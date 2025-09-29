# ZappyHealth AI Bot - Backend

## Introduction

This is a Python-based web application built using the Flask framework. Flask is a modern, fast (high-performance) web framework for building APIs with Python 3.6+ based on standard Python type hints.

## Features

- High performance, on par with NodeJS and Go (thanks to Starlette and Pydantic).
- Automatic interactive API documentation (thanks to Swagger UI and ReDoc).
- Supports asynchronous programming with `async` and `await`.
- Easy to use and intuitive.

## Requirements

- Python 3.7+
- FastAPI
- Uvicorn (for the ASGI server)

## Installation

1. **Clone the repository:**

    ```bash
    git clone https://github.com/langchain-tech/zappyhealth-backend.git
    cd zappyhealth-backend
    ```

2. **Create a virtual environment:**

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    ```

3. **Install the required dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

## Quick Start

1. **Run the application:**

    ```bash
    uvicorn app.main:app --reload
    ```

    This will start the FastAPI application and auto-reload for code changes. The server will be running at `http://127.0.0.1:8000`.

2. **Open your browser and go to:**

    - Interactive API documentation (Swagger UI): `http://127.0.0.1:8000/docs`
    - Alternative API documentation (ReDoc): `http://127.0.0.1:8000/redoc`

## Example Usage

Here is a simple example of an endpoint in FastAPI:

```python
# run.py
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)

```

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/fooBar`)
3. Commit your changes (`git commit -am 'Add some fooBar'`)
4. Push to the branch (`git push origin feature/fooBar`)
5. Create a new Pull Request

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/)
- [Uvicorn](https://www.uvicorn.org/)
- [Pydantic](https://pydantic-docs.helpmanual.io/)


