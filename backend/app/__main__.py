import os

import uvicorn

from app.main import app

uvicorn.run(
    app,
    host="0.0.0.0",
    port=int(os.getenv("PORT", "5000")),
    reload=False,
)
