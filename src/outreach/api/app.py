"""The web app: the API under /api and the built React files for everything else."""
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ..db.session import upgrade
from ..service.actions import Conflict, NotFound
from .routes import (applications, companies, data, documents, help, jobs, messages, people, progress, reminders,
                     replies, search, settings, today)

WEB = Path(os.environ.get('WEB_DIR', '/app/web')).resolve()
HEADERS = {
    'Content-Security-Policy': "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                               "frame-ancestors 'none'",
    'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer',
}

app = FastAPI(title='Outreach', docs_url=None, redoc_url=None, openapi_url='/api/openapi.json')


@app.middleware('http')
async def guard(request: Request, call_next):
    # A web page you visit can send forms to localhost. It cannot add this header without being refused.
    if request.method not in ('GET', 'HEAD') and request.headers.get('x-app') != 'outreach':
        return JSONResponse({'detail': 'Request refused.'}, 403)
    response = await call_next(request)
    response.headers.update(HEADERS)
    return response


# Other host names are refused, so a site cannot reach the app by pointing its own name at 127.0.0.1.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost', '127.0.0.1'])


@app.exception_handler(Conflict)
def conflict(request, exc):
    return JSONResponse({'detail': str(exc)}, 409)


@app.exception_handler(NotFound)
def not_found(request, exc):
    return JSONResponse({'detail': str(exc)}, 404)


@app.exception_handler(ValueError)
def invalid(request, exc):
    return JSONResponse({'detail': str(exc)}, 400)


for module in (today, people, replies, reminders, messages, jobs, applications, companies, documents, progress,
               data, settings, help, search):
    app.include_router(module.router, prefix='/api')


@app.get('/{path:path}', include_in_schema=False)
def web(path: str):
    if path.startswith('api/'):
        raise HTTPException(404)
    file = (WEB / path).resolve()
    if path and file.is_relative_to(WEB) and file.is_file():
        return FileResponse(file)
    return FileResponse(WEB / 'index.html', headers={'Cache-Control': 'no-cache'})


def main():
    upgrade()
    # The container must listen on all its interfaces; compose publishes the port on 127.0.0.1 only.
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level='warning')
