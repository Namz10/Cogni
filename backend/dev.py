"""Local API server: python backend/dev.py

psycopg's async mode cannot use Windows' default Proactor event loop, so pick the selector loop.
"""

import asyncio

import uvicorn

if __name__ == "__main__":
    server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1", port=8000))
    asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
